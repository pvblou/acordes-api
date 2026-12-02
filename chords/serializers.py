from django.contrib.auth import get_user_model
from django.db import transaction
from django.urls import reverse
from rest_framework import serializers

from .diagram import chord_tab
from .models import Chord, Song, SongChord
from .permissions import visible_to

User = get_user_model()


class ChordSerializer(serializers.ModelSerializer):
    owner = serializers.SerializerMethodField()
    tab = serializers.SerializerMethodField()
    diagram_url = serializers.SerializerMethodField()
    frets = serializers.ListField(
        child=serializers.IntegerField(min_value=-1, max_value=24),
        min_length=6,
        max_length=6,
        help_text="6 valores (cuerda E grave -> e aguda). -1 = muda, 0 = al aire.",
    )
    fingers = serializers.ListField(
        child=serializers.IntegerField(min_value=0, max_value=4),
        min_length=6,
        max_length=6,
        required=False,
        help_text="6 valores: 0 = ninguno, 1-4 = índice, medio, anular, meñique.",
    )

    class Meta:
        model = Chord
        fields = [
            "id", "name", "root", "quality", "frets", "fingers",
            "is_public", "owner", "tab", "diagram_url", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "owner", "tab", "diagram_url", "created_at", "updated_at"]

    def get_owner(self, obj) -> str | None:
        return obj.owner.username if obj.owner else None

    def get_tab(self, obj) -> str:
        return chord_tab(obj.frets)

    def get_diagram_url(self, obj) -> str:
        return reverse("chord-diagram", args=[obj.pk])

    def validate(self, attrs):
        user = self.context["request"].user
        name = attrs.get("name", getattr(self.instance, "name", None))
        qs = Chord.objects.filter(owner=user, name=name)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if self.instance is None and qs.exists():
            raise serializers.ValidationError({"name": "Ya tienes un acorde con ese nombre."})
        return attrs


class SongSerializer(serializers.ModelSerializer):
    owner = serializers.SerializerMethodField()
    chord_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        help_text="IDs de acordes en el orden de la progresión.",
    )
    chords = serializers.SerializerMethodField()

    class Meta:
        model = Song
        fields = [
            "id", "title", "artist", "lyrics", "is_public", "owner",
            "chord_ids", "chords", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "owner", "chords", "created_at", "updated_at"]

    def get_owner(self, obj) -> str:
        return obj.owner.username

    def get_chords(self, obj) -> list:
        chords = [item.chord for item in obj.items.all()]
        return ChordSerializer(chords, many=True, context=self.context).data

    def validate_chord_ids(self, ids):
        allowed = set(
            visible_to(Chord, self.context["request"].user)
            .filter(pk__in=ids)
            .values_list("pk", flat=True)
        )
        missing = [i for i in ids if i not in allowed]
        if missing:
            raise serializers.ValidationError(f"Acordes inexistentes o sin acceso: {missing}")
        return ids

    def _set_chords(self, song, chord_ids):
        song.items.all().delete()
        SongChord.objects.bulk_create(
            [SongChord(song=song, chord_id=cid, position=pos) for pos, cid in enumerate(chord_ids)]
        )

    @transaction.atomic
    def create(self, validated_data):
        chord_ids = validated_data.pop("chord_ids", [])
        song = Song.objects.create(**validated_data)
        self._set_chords(song, chord_ids)
        return song

    @transaction.atomic
    def update(self, instance, validated_data):
        chord_ids = validated_data.pop("chord_ids", None)
        instance = super().update(instance, validated_data)
        if chord_ids is not None:
            self._set_chords(instance, chord_ids)
        return instance


class ShareSerializer(serializers.Serializer):
    username = serializers.CharField()
    can_edit = serializers.BooleanField(default=False)
