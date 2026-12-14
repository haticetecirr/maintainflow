"""Yapılandırma testi: DEBUG kapalıyken gizli anahtar zorunludur.
Ayarlar ayrı bir Python sürecinde yüklenir; böylece test ortamının ayarları etkilenmez."""
import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase


class ProductionSettingsTests(SimpleTestCase):
    def load_settings(self, **env):
        clean = {k: v for k, v in os.environ.items() if not k.startswith("DJANGO_")}
        clean.update(env)
        return subprocess.run(
            [sys.executable, "-c", "import config.settings as s; print(s.DEBUG, s.SESSION_COOKIE_SECURE)"],
            cwd=settings.BASE_DIR, env=clean, capture_output=True, text=True,
        )

    def test_secret_key_required_when_debug_off(self):
        result = self.load_settings(DJANGO_DEBUG="0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)

    def test_production_settings_load_with_secret_key(self):
        result = self.load_settings(DJANGO_DEBUG="0", DJANGO_SECRET_KEY="x" * 50, DJANGO_SECURE_COOKIES="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "False True")
