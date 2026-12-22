from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase


class ArranqueTests(SimpleTestCase):
    def test_archivos_de_configuracion_existen(self):
        settings_dir = Path(settings.BASE_DIR) / "config" / "settings"
        for nombre in ("__init__.py", "base.py", "dev.py", "prod.py"):
            assert (settings_dir / nombre).is_file()

    def test_ruta_de_salud_responde_ok_sin_bd(self):
        respuesta = self.client.get("/api/salud/")
        assert respuesta.status_code == 200
        assert respuesta.json() == {"estado": "ok"}
