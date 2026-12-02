from django.contrib import admin
from guardian.admin import GuardedModelAdmin

from .models import Chord, Song, SongChord


class SongChordInline(admin.TabularInline):
    model = SongChord
    extra = 1


@admin.register(Chord)
class ChordAdmin(GuardedModelAdmin):
    list_display = ("name", "root", "quality", "owner", "is_public")
    search_fields = ("name", "root")
    list_filter = ("quality", "is_public")


@admin.register(Song)
class SongAdmin(GuardedModelAdmin):
    list_display = ("title", "artist", "owner", "is_public")
    search_fields = ("title", "artist")
    inlines = [SongChordInline]
