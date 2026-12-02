from django.conf import settings
from django.db import models


class Chord(models.Model):
    """
    Acorde de guitarra. `frets` tiene 6 valores, de la cuerda grave (E) a la aguda (e):
    -1 = cuerda muda (x), 0 = al aire, 1..24 = traste.
    `fingers` tiene 6 valores: 0 = ninguno, 1..4 = índice, medio, anular, meñique.
    """

    QUALITY_CHOICES = [
        ("major", "Mayor"),
        ("minor", "Menor"),
        ("7", "Séptima"),
        ("maj7", "Mayor séptima"),
        ("m7", "Menor séptima"),
        ("sus2", "Sus2"),
        ("sus4", "Sus4"),
        ("dim", "Disminuido"),
        ("aug", "Aumentado"),
        ("other", "Otro"),
    ]

    # owner nulo = acorde del sistema (solo lo edita un superusuario)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="chords",
    )
    name = models.CharField(max_length=20)
    root = models.CharField(max_length=3)
    quality = models.CharField(max_length=10, choices=QUALITY_CHOICES, default="major")
    frets = models.JSONField()
    fingers = models.JSONField(default=list, blank=True)
    is_public = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["root", "name"]
        constraints = [
            models.UniqueConstraint(fields=["owner", "name"], name="unique_chord_name_per_owner"),
        ]

    def __str__(self):
        return self.name


class Song(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="songs"
    )
    title = models.CharField(max_length=120)
    artist = models.CharField(max_length=120, blank=True)
    lyrics = models.TextField(blank=True)
    is_public = models.BooleanField(default=True)
    chords = models.ManyToManyField(Chord, through="SongChord", related_name="songs")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class SongChord(models.Model):
    """Posición de un acorde dentro de la progresión de una canción."""

    song = models.ForeignKey(Song, on_delete=models.CASCADE, related_name="items")
    chord = models.ForeignKey(Chord, on_delete=models.CASCADE)
    position = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["position"]
