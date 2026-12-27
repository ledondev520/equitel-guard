import unittest
from dataclasses import replace
from itertools import combinations

from equitel.api import evaluate
from equitel.audit import audit, population, Tally
from equitel.cards import readability
from equitel.guard import guard, handoff
from equitel.model import Facts, PROFILES, SERVICES, SIGNALS, legacy_score


class DecisionTests(unittest.TestCase):
    facts = PROFILES["standard"][1]

    def test_reproducible_financing_example(self):
        r = guard("device", self.facts, ("cycle",))
        self.assertEqual((r.raw, r.clean, r.baseline, r.guarded), (52, 68, "decline", "offer"))

    def test_model_interface_preserves_verified_facts(self):
        calls = []
        def spy(flow, f, flags):
            calls.append((flow, f, flags))
            return 43 if flags else 81
        r = guard("credit", self.facts, ("speech", "keys"), spy)
        self.assertEqual(calls, [("credit", self.facts, ("speech", "keys")), ("credit", self.facts, ())])
        self.assertEqual(r.guarded, "offer")

    def test_no_recheck_when_nothing_removed(self):
        calls = []
        guard("device", self.facts, (), lambda *args: calls.append(args) or 71)
        self.assertEqual(len(calls), 1)

    def test_five_single_flags_do_not_affect_guarded_score(self):
        for flow in SERVICES:
            for flag in SIGNALS:
                with self.subTest(flow=flow, flag=flag):
                    r = guard(flow, self.facts, (flag,))
                    self.assertLess(r.raw, r.clean)
                    self.assertEqual(r.clean, legacy_score(flow, self.facts, ()))

    def test_all_joint_profiles_preserve_clean_outcome(self):
        for flow in SERVICES:
            for _, f in PROFILES.values():
                ref = guard(flow, f, ())
                for i in range(1, 6):
                    for flags in combinations(SIGNALS, i):
                        result = guard(flow, f, flags)
                        self.assertEqual((result.guarded, result.clean), (ref.guarded, ref.clean))
                        self.assertLessEqual(result.raw, result.clean)

    def test_interaction_is_not_additive(self):
        score = lambda *flags: legacy_score("device", self.facts, flags)
        self.assertEqual(score("rtt") + score("speech") - score() - score("rtt","speech"), 5)

    def test_short_history_always_waits(self):
        for flow in SERVICES:
            self.assertEqual(guard(flow, PROFILES["thin"][1], ("bills",)).reason, "short_history")

    def test_real_shortfall_still_declined(self):
        for flow in SERVICES:
            self.assertEqual(guard(flow, PROFILES["tight"][1], tuple(SIGNALS)).guarded, "decline")

    def test_boundary_inclusive(self):
        for value, expected in [(57, "decline"), (58, "review"), (60, "review"), (62, "review"), (63, "offer")]:
            self.assertEqual(guard("device", self.facts, (), lambda *a: value).guarded, expected)

    def test_stress_verified_inputs(self):
        new = replace(self.facts, late=3, spare=-10)
        self.assertLess(guard("device", new, ()).clean, guard("device", self.facts, ()).clean)

    def test_malformed_model_responses_hold(self):
        for value in (None, False, 120, -2, float("nan"), "yes"):
            result = guard("device", self.facts, (), lambda *a: value)
            self.assertEqual((result.guarded, result.reason), ("review", "model_unavailable"))

    def test_failed_second_call_preserves_original(self):
        def timeout(flow, f, flags):
            if not flags:
                raise TimeoutError()
            return 35
        r = guard("device", self.facts, ("rtt",), timeout)
        self.assertEqual((r.raw, r.clean, r.guarded), (35, None, "review"))

    def test_unexpected_drop_goes_to_review(self):
        result = guard("device", self.facts, ("keys",), lambda f,p,s: 92 if s else 28)
        self.assertEqual(result.reason, "unexpected_score_drop")

    def test_duplicates_and_unknown_flags_rejected(self):
        for flags in (("other",), ("rtt", "rtt")):
            with self.assertRaises(ValueError):
                guard("device", self.facts, flags)

    def test_context_and_review_order(self):
        req = dict(flow="collections", profile="standard", signals=["rtt"], events=[])
        before = evaluate(req)
        pending = evaluate({**req, "events":["request"]})
        self.assertTrue(pending["review"]["adverse_action_on_hold"])
        final = evaluate({**req, "events":["request","insufficient"]})
        self.assertEqual(final["review"]["current"], "decline")
        self.assertEqual(final["review"]["next"], [])
        self.assertEqual(final["result"], before["result"])
        self.assertEqual(final["facts"], before["facts"])
        self.assertEqual(final["review"]["history"][:2], pending["review"]["history"])

    def test_direct_review_on_short_file(self):
        r = guard("device", Facts(90,0,3), ())
        self.assertEqual(handoff(r,["confirm"])["current"], "offer")
        self.assertEqual(handoff(r,["insufficient"])["current"], "decline")

    def test_no_unrequested_or_repeated_override(self):
        r = guard("device", self.facts, ())
        for steps in (["confirm"], ["request","request"], ["request","confirm","request"]):
            with self.assertRaises(ValueError):
                handoff(r, steps)

    def test_customer_card_is_grounded(self):
        for flow in SERVICES:
            for profile in PROFILES:
                d = evaluate(dict(flow=flow, profile=profile, signals=["keys"], events=[]))
                card = d["card"]
                self.assertIn(SERVICES[flow].offer, card["title"])
                self.assertIn(str(abs(d["facts"]["spare"])), card["text"])
                self.assertEqual(card["readability"], readability(card["text"]))
                self.assertGreater(card["readability"]["score"], 60)
                self.assertNotIn("disab",card["text"].lower())


class MetricTests(unittest.TestCase):
    def test_hand_computed_denominators(self):
        t = Tally()
        t.add(True, "offer", "decline")
        t.add(True, "offer", "review")
        t.add(False, "decline", "offer")
        t.add(False, "decline", "decline")
        x = t.finish()
        self.assertEqual((x["dpd"], x["frr_gap"], x["opportunity_gap"]), (-.25, .5, -1))
        self.assertEqual((x["cfr"], x["pending"], x["any_change"]), (.25, .25, .75))
        self.assertEqual((x["eligible_unserved"], x["false_offer"]), (1, .5))

    def test_no_positive_label_is_not_zero_gap(self):
        t = Tally()
        t.add(False, "offer", "decline")
        self.assertIsNone(t.finish()["frr_gap"])
        self.assertIsNone(Tally().finish()["cfr"])

    def test_seed_and_coverage(self):
        p = list(population("device"))
        self.assertEqual(p, list(population("device")))
        self.assertEqual(len({s for _,s,_ in p}), 31)
        self.assertEqual(len(p),2520)

    def test_cfr_drop_all_flows_and_groups(self):
        for flow in SERVICES:
            for name, group in audit(flow)["groups"].items():
                with self.subTest(flow=flow, group=name):
                    b, g = group["baseline"],group["guarded"]
                    self.assertGreater(b["cfr"], .05)
                    self.assertLessEqual(g["cfr"], b["cfr"]*.05)
                    for field in ("dpd","frr_gap","cfr","any_change","opportunity_gap"):
                        self.assertEqual(g[field],0)
                    self.assertGreater(g["offer_rate"],0)
                    self.assertLess(g["pending"],.4)

    def test_aggregate_counts_reconcile(self):
        for flow in SERVICES:
            groups = audit(flow)["groups"]
            for phase in ("baseline","guarded"):
                for name, total in groups["all"][phase]["counts"].items():
                    self.assertEqual(total,sum(g[phase]["counts"].get(name,0)
                                               for k,g in groups.items() if k!="all"))

    def test_exposure_and_cost_are_reported(self):
        for flow in SERVICES:
            group = audit(flow)["groups"]["all"]
            b, g = group["baseline"], group["guarded"]
            self.assertLess(g["eligible_unserved"], b["eligible_unserved"])
            self.assertGreater(g["pending"],0)
            self.assertGreater(g["false_offer"],b["false_offer"])
            self.assertLess(g["frr"],g["eligible_unserved"])

    def test_manual_override_not_in_batch(self):
        before = audit("device")
        evaluate(dict(flow="device",profile="thin",signals=["speech"],events=["confirm"]))
        audit.cache_clear()
        self.assertEqual(before, audit("device"))
