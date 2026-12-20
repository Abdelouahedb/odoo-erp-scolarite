"""Contrôles sur des fichiers temporaires, sans accès au service Windows."""

import hashlib
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows" / "Fix_Odoo"))
import install


class TestInstallation(unittest.TestCase):
    def test_configuration_repetable(self):
        raw = b"[options]\r\naddons_path = base,extra\r\nhttp_port = 8069\r\n"
        result = install.config(raw, Path("projet"))
        self.assertEqual(result, raw.replace(b"base,extra", b"projet,base,extra"))
        self.assertEqual(install.config(result, Path("projet")), result)

    def test_configuration_ambigue(self):
        for value in (b"", b"addons_path = a\naddons_path = b"):
            with self.assertRaises(RuntimeError):
                install.config(value, Path("projet"))

    def test_controle_des_modules(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            module = root / "models.py"
            expected = {"models.py": hashlib.sha256(b"original").hexdigest()}
            with self.assertRaises(RuntimeError):
                install.verify_source(root, expected)
            module.write_bytes(b"original")
            (root / "README.md").write_text("Document local")
            (root / "notes.txt").write_text("Ignore")
            install.verify_source(root, expected)
            module.write_bytes(b"change")
            with self.assertRaises(RuntimeError):
                install.verify_source(root, expected)


if __name__ == "__main__":
    unittest.main()
