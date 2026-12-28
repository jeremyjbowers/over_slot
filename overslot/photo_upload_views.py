"""
Staff-only player photo uploads.

Files go to the site's default storage (DigitalOcean Spaces / media/) and the
resulting public URL is shown so it can be copied into a sheet or player record.
"""
import os

from django import forms
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from PIL import Image, UnidentifiedImageError

from overslot.models import PlayerPhotoUpload

MAX_PHOTO_BYTES = 10 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "GIF", "WEBP"}
ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp",
}


class PlayerPhotoUploadForm(forms.Form):
    photo = forms.ImageField(
        label="Photo",
        help_text="JPEG, PNG, GIF, or WebP. 10 MB maximum.",
    )
    label = forms.CharField(
        label="Label",
        required=False,
        max_length=255,
        help_text="Optional. A player name makes the upload easier to find later.",
    )

    def clean_photo(self):
        photo = self.cleaned_data["photo"]
        if photo.size > MAX_PHOTO_BYTES:
            raise ValidationError("That file is larger than 10 MB.")

        content_type = (getattr(photo, "content_type", "") or "").lower()
        if content_type and content_type not in ALLOWED_CONTENT_TYPES:
            raise ValidationError("Upload a JPEG, PNG, GIF, or WebP image.")

        photo.seek(0)
        try:
            with Image.open(photo) as image:
                image.verify()
                image_format = (image.format or "").upper()
        except (UnidentifiedImageError, OSError, ValueError):
            raise ValidationError("That file is not a valid image.")
        finally:
            photo.seek(0)

        if image_format not in ALLOWED_IMAGE_FORMATS:
            raise ValidationError("Upload a JPEG, PNG, GIF, or WebP image.")
        return photo


def _absolute_public_url(request, url):
    if not url:
        return ""
    if url.startswith("http://") or url.startswith("https://"):
        return url
    return request.build_absolute_uri(url)


@staff_member_required
def player_photo_upload(request):
    latest_upload = None
    form = PlayerPhotoUploadForm()

    if request.method == "POST":
        form = PlayerPhotoUploadForm(request.POST, request.FILES)
        if form.is_valid():
            photo = form.cleaned_data["photo"]
            original_filename = os.path.basename(getattr(photo, "name", "") or "photo")
            upload = PlayerPhotoUpload(
                original_filename=original_filename[:255],
                label=(form.cleaned_data.get("label") or "").strip(),
                uploaded_by=request.user,
            )
            try:
                upload.image.save(original_filename, photo, save=True)
            except Exception:
                messages.error(request, "The photo could not be stored. Try again.")
            else:
                latest_upload = upload
                form = PlayerPhotoUploadForm()
                messages.success(request, "Photo uploaded. Copy the URL below.")
        else:
            messages.error(request, "The photo could not be uploaded. Fix the errors below and try again.")

    uploads = PlayerPhotoUpload.objects.select_related("uploaded_by")
    paginator = Paginator(uploads, 50)
    page = paginator.get_page(request.GET.get("page"))
    for item in page.object_list:
        item.display_url = _absolute_public_url(request, item.public_url)

    latest_url = ""
    if latest_upload:
        latest_url = _absolute_public_url(request, latest_upload.public_url)

    return render(
        request,
        "admin/player_photo_upload.html",
        {
            "form": form,
            "page": page,
            "latest_upload": latest_upload,
            "latest_url": latest_url,
        },
    )
