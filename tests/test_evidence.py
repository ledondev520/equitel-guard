"""Guard against claiming universal fairness or shipping stale browser exports."""
import html
import json
import re
import unittest
from pathlib import Path

from benchmark import hidden_proxy, pooled
from equitel.api import report
from equitel.audit import all_audits
from equitel.model import SERVICES

ART = Path(__file__).resolve().parents[1] / "artifacts"


class EvidenceTests(unittest.TestCase):
    def test_hidden_signal_breaks_parity(self):
        for flow in SERVICES:
            x = hidden_proxy(flow)
            self.assertGreater(x["cfr"],.05)
            self.assertGreater(x["any_change"],x["cfr"])
            self.assertLess(x["dpd"],0)

    def test_pooled_denominators(self):
        values = all_audits()
        b, g = (pooled(values,k) for k in ("baseline","guarded"))
        self.assertEqual((b["counts"]["pairs"],b["counts"]["eligible"]),(10080,4653))
        self.assertEqual(b["counts"]["harmful_flip"],2835)
        self.assertEqual(g["counts"]["harmful_flip"],0)
        self.assertAlmostEqual(b["frr_gap"],(2789-732)/4653)
        self.assertAlmostEqual(g["pending"],2322/10080)

    def test_browser_json_matches_actual_engine(self):
        sample = json.loads((ART/"sample-audit.json").read_bytes())
        expected = json.loads(json.dumps(report(sample["request"])))
        for key, data in expected.items():
            self.assertEqual(sample[key],data)
        self.assertEqual(sample["decision"]["review"]["current"],"offer")
        self.assertEqual(sample["selected_group"],"combined")

    def test_html_and_json_exports_agree(self):
        page = (ART/"sample-audit.html").read_text(encoding="utf-8")
        self.assertNotIn("<script",page.lower())
        payload = json.loads(html.unescape(re.search(r"<pre>(.*?)</pre>",page,re.S)[1]))
        data = json.loads((ART/"sample-audit.json").read_bytes())
        for entry in (data,payload):
            self.assertTrue(entry.pop("exported_at_utc").endswith("Z"))
        self.assertEqual(payload,data)

    def test_machine_report_matches_counts(self):
        data = json.loads((ART/"metrics.json").read_bytes())
        self.assertEqual(data["services"],all_audits())
        for phase in ("baseline","guarded"):
            self.assertEqual(data["pooled"][phase],pooled(data["services"],phase))
        for flow, value in data["latency"].items():
            self.assertEqual(value["calls_each"],data["services"][flow]["groups"]["all"]["baseline"]["counts"]["pairs"])
            self.assertGreater(value["guarded"]["median_ms"],0)
