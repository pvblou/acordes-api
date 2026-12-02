from django.core.management.base import BaseCommand

from chords.models import Chord

# (nombre, raíz, calidad, trastes E-A-D-G-B-e, dedos)
CHORDS = [
    ("C", "C", "major", [-1, 3, 2, 0, 1, 0], [0, 3, 2, 0, 1, 0]),
    ("D", "D", "major", [-1, -1, 0, 2, 3, 2], [0, 0, 0, 1, 3, 2]),
    ("E", "E", "major", [0, 2, 2, 1, 0, 0], [0, 2, 3, 1, 0, 0]),
    ("F", "F", "major", [1, 3, 3, 2, 1, 1], [1, 3, 4, 2, 1, 1]),
    ("G", "G", "major", [3, 2, 0, 0, 0, 3], [2, 1, 0, 0, 0, 3]),
    ("A", "A", "major", [-1, 0, 2, 2, 2, 0], [0, 0, 1, 2, 3, 0]),
    ("Am", "A", "minor", [-1, 0, 2, 2, 1, 0], [0, 0, 2, 3, 1, 0]),
    ("Dm", "D", "minor", [-1, -1, 0, 2, 3, 1], [0, 0, 0, 2, 3, 1]),
    ("Em", "E", "minor", [0, 2, 2, 0, 0, 0], [0, 2, 3, 0, 0, 0]),
    ("Bm", "B", "minor", [-1, 2, 4, 4, 3, 2], [0, 1, 3, 4, 2, 1]),
    ("C7", "C", "7", [-1, 3, 2, 3, 1, 0], [0, 3, 2, 4, 1, 0]),
    ("D7", "D", "7", [-1, -1, 0, 2, 1, 2], [0, 0, 0, 2, 1, 3]),
    ("E7", "E", "7", [0, 2, 0, 1, 0, 0], [0, 2, 0, 1, 0, 0]),
    ("G7", "G", "7", [3, 2, 0, 0, 0, 1], [3, 2, 0, 0, 0, 1]),
    ("A7", "A", "7", [-1, 0, 2, 0, 2, 0], [0, 0, 2, 0, 3, 0]),
    ("Cmaj7", "C", "maj7", [-1, 3, 2, 0, 0, 0], [0, 3, 2, 0, 0, 0]),
    ("Fmaj7", "F", "maj7", [-1, -1, 3, 2, 1, 0], [0, 0, 3, 2, 1, 0]),
    ("Dsus2", "D", "sus2", [-1, -1, 0, 2, 3, 0], [0, 0, 0, 1, 2, 0]),
    ("Asus2", "A", "sus2", [-1, 0, 2, 2, 0, 0], [0, 0, 1, 2, 0, 0]),
    ("Dsus4", "D", "sus4", [-1, -1, 0, 2, 3, 3], [0, 0, 0, 1, 2, 3]),
]


class Command(BaseCommand):
    help = "Carga los acordes básicos del sistema (idempotente)."

    def handle(self, *args, **options):
        created = 0
        for name, root, quality, frets, fingers in CHORDS:
            _, was_created = Chord.objects.update_or_create(
                owner=None,
                name=name,
                defaults={
                    "root": root,
                    "quality": quality,
                    "frets": frets,
                    "fingers": fingers,
                    "is_public": True,
                },
            )
            created += was_created
        self.stdout.write(self.style.SUCCESS(f"Acordes del sistema: {len(CHORDS)} ({created} nuevos)."))
