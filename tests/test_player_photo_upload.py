import io
import tempfile

from django.contrib.auth.models import User
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from overslot.models import PlayerPhotoUpload


def _image_file(name="player.jpg", fmt="JPEG", content_type="image/jpeg", size=(12, 12)):
    buffer = io.BytesIO()
    Image.new("RGB", size, color=(20, 80, 140)).save(buffer, format=fmt)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=content_type)


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    },
    MEDIA_URL="/media/",
)
class PlayerPhotoUploadTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        self.override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.override.enable()
        self.addCleanup(self.override.disable)

        self.staff = User.objects.create_user(
            "staff", email="staff@example.com", password="pw", is_staff=True
        )
        self.user = User.objects.create_user(
            "reader", email="reader@example.com", password="pw", is_staff=False
        )
        self.url = reverse("player_photo_upload")

    def test_anonymous_user_is_redirected(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response["Location"])

    def test_non_staff_user_is_redirected(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response["Location"])

    def test_staff_can_open_upload_page(self):
        self.client.force_login(self.staff)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Upload a photo")
        self.assertContains(response, "Recent uploads")

    def test_staff_can_upload_image_and_see_url(self):
        self.client.force_login(self.staff)
        response = self.client.post(
            self.url,
            {"photo": _image_file(), "label": "Jane Doe"},
            follow=False,
        )
        self.assertEqual(response.status_code, 200)
        upload = PlayerPhotoUpload.objects.get()
        self.assertEqual(upload.label, "Jane Doe")
        self.assertEqual(upload.original_filename, "player.jpg")
        self.assertEqual(upload.uploaded_by, self.staff)
        self.assertTrue(upload.image.name.startswith("player-photos/"))
        self.assertTrue(default_storage.exists(upload.image.name))
        self.assertContains(response, upload.public_url)
        self.assertContains(response, "Copy URL")
        self.assertContains(response, "Jane Doe")

    def test_non_image_is_rejected(self):
        self.client.force_login(self.staff)
        bogus = SimpleUploadedFile("notes.txt", b"not an image", content_type="text/plain")
        response = self.client.post(self.url, {"photo": bogus})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(PlayerPhotoUpload.objects.exists())
        self.assertContains(response, "Upload a valid image")

    def test_recent_uploads_are_listed(self):
        self.client.force_login(self.staff)
        self.client.post(self.url, {"photo": _image_file("first.jpg"), "label": "First"})
        self.client.post(self.url, {"photo": _image_file("second.png", fmt="PNG", content_type="image/png"), "label": "Second"})
        response = self.client.get(self.url)
        self.assertContains(response, "first.jpg")
        self.assertContains(response, "second.png")
        self.assertContains(response, "First")
        self.assertContains(response, "Second")


class PlayerPhotoStorageUrlTests(TestCase):
    def test_default_storage_builds_cdn_media_url(self):
        url = default_storage.url("player-photos/example.jpg")
        self.assertEqual(
            url,
            "https://the-over-slot.nyc3.cdn.digitaloceanspaces.com/media/player-photos/example.jpg",
        )
