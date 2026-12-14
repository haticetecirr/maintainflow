"""Birim testleri: form doğrulamaları (fotoğraf türü/boyutu, ekipman alanları)."""
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image

from maintenance.forms import EquipmentForm, FaultReportForm, PartForm

from .base import BaseTestCase


def image_file(fmt, name, size=(4, 4)):
    buf = BytesIO()
    Image.new("RGB", size, "red").save(buf, fmt)
    return SimpleUploadedFile(name, buf.getvalue())


class FaultReportPhotoTests(BaseTestCase):
    def form(self, photo):
        data = {"equipment": self.eq.pk, "title": "Ses", "description": "Rulman", "production_impact": "none"}
        return FaultReportForm(data, {"photo": photo} if photo else {})

    def test_jpeg_and_png_are_accepted(self):
        for fmt, name in [("JPEG", "a.jpg"), ("JPEG", "a.JPEG"), ("PNG", "a.png")]:
            self.assertTrue(self.form(image_file(fmt, name)).is_valid(), name)

    def test_photo_is_optional(self):
        self.assertTrue(self.form(None).is_valid())

    def test_other_image_formats_are_rejected(self):
        for fmt, name in [("GIF", "a.gif"), ("BMP", "a.bmp")]:
            form = self.form(image_file(fmt, name))
            self.assertFalse(form.is_valid(), name)
            self.assertIn("photo", form.errors)

    def test_extension_must_match_content(self):
        self.assertFalse(self.form(image_file("PNG", "a.gif")).is_valid())
        self.assertFalse(self.form(image_file("GIF", "a.png")).is_valid())

    def test_non_image_content_is_rejected(self):
        self.assertFalse(self.form(SimpleUploadedFile("a.png", b"<script>alert(1)</script>")).is_valid())

    @override_settings(MAX_PHOTO_MB=0.001)  # ~1 KB
    def test_too_large_photo_is_rejected(self):
        form = self.form(image_file("PNG", "big.png", size=(400, 400)))
        self.assertFalse(form.is_valid())
        self.assertIn("en fazla", form.errors["photo"][0])

    def test_required_fields(self):
        form = FaultReportForm({"production_impact": "none"})
        self.assertFalse(form.is_valid())
        self.assertEqual(set(form.errors), {"equipment", "title", "description"})


class EquipmentFormTests(BaseTestCase):
    def data(self, **kw):
        d = {"code": "KMP-09", "name": "Kompresör", "category": self.category.pk,
             "location": "Oda", "service_interval_days": 60}
        d.update(kw)
        return d

    def test_interval_must_be_at_least_one_day(self):
        form = EquipmentForm(self.data(service_interval_days=0))
        self.assertFalse(form.is_valid())
        self.assertIn("service_interval_days", form.errors)

    def test_duplicate_code_is_rejected(self):
        self.assertFalse(EquipmentForm(self.data(code=self.eq.code)).is_valid())

    def test_next_service_date_is_calculated(self):
        eq = EquipmentForm(self.data(last_service_date="2026-01-01")).save()
        self.assertEqual(str(eq.next_service_date), "2026-03-02")


class PartFormTests(BaseTestCase):
    def test_quantity_must_be_positive(self):
        self.assertFalse(PartForm({"name": "Rulman", "quantity": 0}).is_valid())
        self.assertTrue(PartForm({"name": "Rulman", "quantity": 2}).is_valid())
