"""Run with python scripts/test_cam.py."""
import io
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cam
import install


def setup(image):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("ReShade32.dll", b"x" * 4096)
        archive.writestr("ReShade64.dll", image)
        archive.writestr("ReShade64.json", "{}")
    return b"MZ" + bytes(512) + data.getvalue()


class Tests(unittest.TestCase):
    def test_appended_zip(self):
        image = bytes(b"MZ" + bytes(58) + b"\x40\0\0\0PE\0\0\x64\x86")
        self.assertEqual(install._extract_reshade_dll(setup(image), "ReShade64.dll"), image)

    def test_bad_image(self):
        with self.assertRaises(ValueError):
            install._extract_reshade_dll(setup(b"invalid"), "ReShade64.dll")

    def test_includes(self):
        for name in install.SHADERS:
            for line in (install.SHADERS_DIR / name).read_text(encoding="utf-8-sig").splitlines():
                if line.startswith('#include "./include/'):
                    self.assertIn(line.split("/")[-1].split('"')[0], install.SHADER_INCLUDES)

    def test_compare(self):
        for profile in cam.PROFILES:
            self.assertNotIn("crop", cam.graph(profile, False))
            self.assertEqual(cam.graph(profile, True).count("crop="), 2)


if __name__ == "__main__":
    unittest.main()
