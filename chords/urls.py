from rest_framework.routers import DefaultRouter

from .views import ChordViewSet, SongViewSet

router = DefaultRouter()
router.register("chords", ChordViewSet, basename="chord")
router.register("songs", SongViewSet, basename="song")

urlpatterns = router.urls
