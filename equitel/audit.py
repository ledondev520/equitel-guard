"""Twin metrics. Every pair has one reference and one exposed observation."""
from collections import Counter
from functools import lru_cache
from itertools import combinations
from random import Random

from .guard import guard
from .model import Facts, SERVICES, SIGNALS

SEED = 1729
SINGLE = 400
JOINT = 20
METHOD = {
    "dpd": "Exposed offer rate minus reference offer rate, all pairs.",
    "frr_gap": "Exposed decline rate minus reference decline rate, eligible pairs only.",
    "cfr": "Reference offer to exposed decline, divided by all pairs.",
    "any_change": "Any change in the three-state outcome, divided by all pairs.",
    "pending": "Exposed pending reviews divided by all pairs. Pending is neither offer nor refusal.",
    "opportunity_gap": "Exposed minus reference offer rates among eligible pairs.",
    "eligible_unserved": "Exposed decline or pending among eligible pairs.",
    "false_offer": "Offer to an ineligible exposed applicant, divided by ineligible pairs.",
    "units": "Rates are fractions. Signed gaps are differences of fractions. Null means an empty denominator.",
}
# Independent stress rule for synthetic eligibility. Never an input to either model.
CRITERIA = {"device": (40, 1), "credit": (60, 1), "collections": (10, 2), "retention": (25, 2)}


def population(flow):
    rng = Random(SEED)
    for length in range(1, 6):
        for flags in combinations(SIGNALS, length):
            for _ in range(SINGLE if length == 1 else JOINT):
                facts = Facts(rng.randrange(-80, 201), rng.choice((0, 0, 1, 1, 2, 3)),
                              rng.choice((3, 6, 12, 18, 24, 36, 48)))
                floor, max_late = CRITERIA[flow]
                yield facts, flags, facts.spare >= floor and facts.late <= max_late


def ratio(n, d):
    return round(n / d, 9) if d else None  # Counts remain exact in every export.


class Tally:
    def __init__(self):
        self.counts = Counter()

    def add(self, eligible, ref, exposed):
        c = self.counts
        c["pairs"] += 1
        c["eligible"] += int(eligible)
        c["any_change"] += int(ref != exposed)
        c["harmful_flip"] += int(ref == "offer" and exposed == "decline")
        c["reverse_flip"] += int(ref == "decline" and exposed == "offer")
        for label, value in (("ref", ref), ("exp", exposed)):
            c[label + "_" + value] += 1
            if eligible:
                c[label + "_eligible_" + value] += 1
            elif value == "offer":
                c[label + "_false_offer"] += 1

    def finish(self):
        c = self.counts
        n, e = c["pairs"], c["eligible"]
        def gap(metric, total):
            return ratio(c["exp_" + metric] - c["ref_" + metric], total)
        values = dict(dpd=gap("offer", n), frr_gap=gap("eligible_decline", e),
                      opportunity_gap=gap("eligible_offer", e),
                      cfr=ratio(c["harmful_flip"], n), any_change=ratio(c["any_change"], n),
                      pending=ratio(c["exp_review"], n),
                      eligible_unserved=ratio(e - c["exp_eligible_offer"], e),
                      frr=ratio(c["exp_eligible_decline"], e),
                      ref_frr=ratio(c["ref_eligible_decline"], e),
                      false_offer=ratio(c["exp_false_offer"], n - e),
                      offer_rate=ratio(c["exp_offer"], n), ref_offer_rate=ratio(c["ref_offer"], n))
        return {**values, "counts": dict(c)}


@lru_cache(maxsize=4)
def audit(flow):
    groups = {k: {"baseline": Tally(), "guarded": Tally()} for k in ("all", *SIGNALS, "combined")}
    for facts, signals, eligible in population(flow):
        ref, exp = guard(flow, facts, ()), guard(flow, facts, signals)
        for group in ("all", signals[0] if len(signals) == 1 else "combined"):
            for phase, tally in groups[group].items():
                tally.add(eligible, getattr(ref, phase), getattr(exp, phase))
    return {"flow": flow, "seed": SEED, "source": "Synthetic matched pairs. No customer data.",
            "eligibility": dict(min_spare_eur=CRITERIA[flow][0], max_late=CRITERIA[flow][1]),
            "method": METHOD, "groups": {name: {p: obj.finish() for p, obj in pair.items()}
                                          for name, pair in groups.items()}}


def all_audits():
    return {flow: audit(flow) for flow in SERVICES}
