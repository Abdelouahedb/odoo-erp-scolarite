"""Tests hors ligne avec le Python Odoo, sans lire de clé réelle."""

import sys
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch

from PyPDF2 import PdfWriter

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "addons/scolarite_ai_summary")
)
import engine
import gemini


class TestResume(unittest.TestCase):
    def test_format(self):
        with self.assertRaisesRegex(ValueError, "PDF lisible"):
            engine.extract(b"document texte")

    def test_page_sans_texte(self):
        doc = PdfWriter()
        doc.add_blank_page(width=200, height=300)
        out = BytesIO()
        doc.write(out)
        with self.assertRaisesRegex(ValueError, "OCR"):
            engine.summarize(engine.extract(out.getvalue()))

    def test_cle_absente(self):
        with patch.object(gemini, "key_file", side_effect=FileNotFoundError):
            with self.assertRaisesRegex(ValueError, "Configurez"):
                gemini.read_key()

    @patch.object(gemini, "read_key", return_value="fictif")
    @patch.object(gemini.requests, "post", return_value=Mock(status_code=429))
    def test_quota(self, post, key):
        with self.assertRaisesRegex(ValueError, "Quota"):
            gemini._generate("exemple", [{"page": 1}])

    @patch.object(gemini, "read_key", return_value="fictif")
    @patch.object(gemini.requests, "post")
    def test_page_absente(self, post, key):
        post.return_value.status_code = 200
        post.return_value.json.return_value = {
            "candidates": [
                {"finishReason": "STOP", "content": {"parts": [{"text": "[p. 99]"}]}}
            ]
        }
        with self.assertRaisesRegex(ValueError, "invalides"):
            gemini._generate("exemple", [{"page": 1}])


if __name__ == "__main__":
    unittest.main()
