from django.contrib.auth import get_user_model
from django.db.models import Prefetch
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from guardian.shortcuts import assign_perm, remove_perm
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from .diagram import chord_tab, render_svg
from .models import Chord, Song, SongChord
from .permissions import ObjectLevelPermission, visible_to
from .serializers import ChordSerializer, ShareSerializer, SongSerializer

User = get_user_model()


class OwnedModelViewSet(viewsets.ModelViewSet):
    """CRUD con permisos por objeto (Django Guardian) y acción `share`."""

    model = None
    permission_classes = [IsAuthenticatedOrReadOnly, ObjectLevelPermission]

    def perform_create(self, serializer):
        obj = serializer.save(owner=self.request.user)
        name = obj._meta.model_name
        for prefix in ("view", "change", "delete"):
            assign_perm(f"{prefix}_{name}", self.request.user, obj)

    @extend_schema(request=ShareSerializer, responses={200: ShareSerializer})
    @action(detail=True, methods=["post"])
    def share(self, request, pk=None):
        """Da acceso a otro usuario (solo lectura o lectura + edición). Solo el dueño."""
        obj = self.get_object()
        if not (request.user.is_superuser or obj.owner_id == request.user.id):
            raise PermissionDenied("Solo el dueño puede compartir este objeto.")
        data = ShareSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            target = User.objects.get(username=data.validated_data["username"])
        except User.DoesNotExist:
            raise NotFound("Usuario no encontrado.")

        name = obj._meta.model_name
        assign_perm(f"view_{name}", target, obj)
        if data.validated_data["can_edit"]:
            assign_perm(f"change_{name}", target, obj)
        else:
            remove_perm(f"change_{name}", target, obj)
        return Response({"username": target.username, "can_edit": data.validated_data["can_edit"]})


class ChordViewSet(OwnedModelViewSet):
    model = Chord
    serializer_class = ChordSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "root", "quality"]
    ordering_fields = ["name", "root", "created_at"]

    def get_queryset(self):
        return visible_to(Chord, self.request.user).select_related("owner")

    @extend_schema(responses={(200, "image/svg+xml"): OpenApiTypes.BINARY})
    @action(detail=True, methods=["get"])
    def diagram(self, request, pk=None):
        """Diagrama del acorde en el mástil, como imagen SVG."""
        chord = self.get_object()
        return HttpResponse(
            render_svg(chord.name, chord.frets, chord.fingers),
            content_type="image/svg+xml",
        )


class SongViewSet(OwnedModelViewSet):
    model = Song
    serializer_class = SongSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["title", "artist"]
    ordering_fields = ["title", "artist", "created_at"]

    def get_queryset(self):
        items = Prefetch("items", queryset=SongChord.objects.select_related("chord__owner"))
        return visible_to(Song, self.request.user).select_related("owner").prefetch_related(items)

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    @action(detail=True, methods=["get"])
    def diagrams(self, request, pk=None):
        """La progresión de la canción en JSON, con tablatura y SVG de cada acorde."""
        song = self.get_object()
        progression = [
            {
                "position": i + 1,
                "name": item.chord.name,
                "tab": chord_tab(item.chord.frets),
                "svg": render_svg(item.chord.name, item.chord.frets, item.chord.fingers),
            }
            for i, item in enumerate(song.items.all())
        ]
        return Response({"song": song.title, "artist": song.artist, "progression": progression})
