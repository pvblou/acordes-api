from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Chord

User = get_user_model()

AM = {
    "name": "Am",
    "root": "A",
    "quality": "minor",
    "frets": [-1, 0, 2, 2, 1, 0],
    "fingers": [0, 0, 2, 3, 1, 0],
}


class ApiTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", "alice@example.com", "Str0ng-pass-123")
        self.bob = User.objects.create_user("bob", "bob@example.com", "Str0ng-pass-123")

    def login(self, user):
        token = RefreshToken.for_user(user).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_register_and_login(self):
        res = self.client.post(
            "/api/auth/register/",
            {"username": "carla", "email": "carla@example.com", "password": "Str0ng-pass-123"},
        )
        self.assertEqual(res.status_code, 201)
        res = self.client.post("/api/auth/token/", {"username": "carla", "password": "Str0ng-pass-123"})
        self.assertEqual(res.status_code, 200)
        self.assertIn("access", res.data)

    def test_weak_password_rejected(self):
        res = self.client.post(
            "/api/auth/register/",
            {"username": "dani", "email": "dani@example.com", "password": "12345678"},
        )
        self.assertEqual(res.status_code, 400)

    def test_anonymous_cannot_create(self):
        res = self.client.post("/api/chords/", AM, format="json")
        self.assertEqual(res.status_code, 401)

    def test_invalid_frets_rejected(self):
        self.login(self.alice)
        res = self.client.post("/api/chords/", {**AM, "frets": [0, 1, 2]}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_public_diagram_is_svg(self):
        self.login(self.alice)
        res = self.client.post("/api/chords/", {**AM, "is_public": True}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["tab"], "x02210")
        self.client.credentials()  # anónimo
        svg = self.client.get(res.data["diagram_url"])
        self.assertEqual(svg.status_code, 200)
        self.assertEqual(svg["Content-Type"], "image/svg+xml")
        self.assertIn(b"<svg", svg.content)

    def test_guardian_object_permissions_and_sharing(self):
        self.login(self.alice)
        created = self.client.post("/api/chords/", {**AM, "is_public": False}, format="json")
        self.assertEqual(created.status_code, 201)
        url = f"/api/chords/{created.data['id']}/"

        # Bob no ve el acorde privado
        self.login(self.bob)
        self.assertEqual(self.client.get(url).status_code, 404)

        # Alice lo comparte con Bob solo para lectura
        self.login(self.alice)
        res = self.client.post(url + "share/", {"username": "bob", "can_edit": False}, format="json")
        self.assertEqual(res.status_code, 200)

        self.login(self.bob)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.patch(url, {"name": "Am-b"}, format="json").status_code, 403)

        # Ahora con permiso de edición, pero sin permiso de borrado
        self.login(self.alice)
        self.client.post(url + "share/", {"username": "bob", "can_edit": True}, format="json")
        self.login(self.bob)
        self.assertEqual(self.client.patch(url, {"name": "Am-b"}, format="json").status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 403)

        # Solo el dueño borra
        self.login(self.alice)
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_song_with_progression(self):
        self.login(self.alice)
        a = Chord.objects.create(owner=None, name="C", root="C", frets=[-1, 3, 2, 0, 1, 0], fingers=[0, 3, 2, 0, 1, 0])
        b = Chord.objects.create(owner=None, name="G", root="G", frets=[3, 2, 0, 0, 0, 3], fingers=[2, 1, 0, 0, 0, 3])
        res = self.client.post(
            "/api/songs/",
            {"title": "Mi canción", "artist": "Yo", "chord_ids": [a.id, b.id, a.id]},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual([c["name"] for c in res.data["chords"]], ["C", "G", "C"])
        diagrams = self.client.get(f"/api/songs/{res.data['id']}/diagrams/")
        self.assertEqual(diagrams.status_code, 200)
        self.assertEqual(len(diagrams.data["progression"]), 3)

    def test_system_chord_not_editable_by_users(self):
        c = Chord.objects.create(owner=None, name="C", root="C", frets=[-1, 3, 2, 0, 1, 0])
        self.login(self.alice)
        res = self.client.patch(f"/api/chords/{c.id}/", {"name": "X"}, format="json")
        self.assertEqual(res.status_code, 403)
