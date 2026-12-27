import base64
import gzip
import json
import re
import unittest
from pathlib import Path
from equitel.api import catalogue
from equitel.audit import all_audits
from portable import cases


class PortableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        cls.html = (cls.root / "EquiTel Guard.html").read_text(encoding="utf-8")
        blob = re.search(r'id="offline" type="application/octet-stream">([^<]+)',cls.html)[1]
        cls.bundle = json.loads(gzip.decompress(base64.b64decode(blob)))

    def test_all_valid_review_paths_match_python(self):
        expected = cases()
        self.assertEqual(len(expected),2336)
        self.assertEqual(self.bundle["cases"],json.loads(json.dumps(expected)))

    def test_reports_and_catalogue_match_python(self):
        self.assertEqual(self.bundle["catalogue"],json.loads(json.dumps(catalogue())))
        self.assertEqual(self.bundle["audit"],all_audits())

    def test_same_code_without_external_assets(self):
        for name in ("app.js","style.css"):
            self.assertIn((self.root/"web"/name).read_text(encoding="utf-8"),self.html)
        self.assertNotIn('<script src=',self.html)
        self.assertNotIn('rel="stylesheet"',self.html)
