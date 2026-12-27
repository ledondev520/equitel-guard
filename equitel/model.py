"""Intentionally flawed, deterministic scorecard behind a scalar-only interface."""
from dataclasses import dataclass

SIGNALS = {
    "cycle": ("Benefit payment cycle", "A fixed benefit arrives every four weeks, not monthly."),
    "rtt": ("Real-time text (RTT)", "A text relay makes the same service call longer."),
    "speech": ("Speech recognition errors", "The transcript has gaps. The request is unchanged."),
    "keys": ("Keyboard navigation", "More time is spent moving between fields."),
    "bills": ("Assistive device bills", "The same spend has a different merchant category."),
}


@dataclass(frozen=True)
class Facts:
    # Net of the requested payment and essential costs, all in synthetic euros.
    spare: int
    late: int
    months: int


@dataclass(frozen=True)
class Service:
    title: str
    offer: str
    threshold: int
    intercept: int
    divider: int
    late_cost: int
    penalties: tuple[int, ...]


SERVICES = {
    "device": Service("Device financing", "a phone payment plan", 60, 55, 5, 7, (16, 13, 12, 15, 11)),
    "credit": Service("Credit scoring", "a higher monthly limit", 65, 57, 5, 8, (18, 11, 14, 13, 12)),
    "collections": Service("Collections", "more time to pay", 50, 48, 7, 5, (10, 15, 13, 10, 12)),
    "retention": Service("Retention", "a loyalty discount", 55, 49, 6, 4, (11, 12, 15, 14, 10)),
}
PROFILES = {
    "standard": ("Regular payments", Facts(80, 1, 24)),
    "secure": ("More money left", Facts(165, 0, 36)),
    "thin": ("Short payment history", Facts(95, 0, 3)),
    "tight": ("Budget shortfall", Facts(-45, 2, 18)),
    "edge": ("Near the limit", Facts(45, 1, 18)),
}


def legacy_score(flow: str, facts: Facts, signals: tuple[str, ...]) -> int:
    """No disability flag. Scores include deliberately unfair correlations."""
    p = SERVICES[flow]
    score = p.intercept + facts.spare // p.divider - facts.late * p.late_cost
    score += min(4, facts.months // 6)
    if facts.months < 6:
        score -= 19  # sparse observations wrongly treated as observed default
    score -= sum(w for name, w in zip(SIGNALS, p.penalties) if name in signals)
    if "speech" in signals and "rtt" in signals:
        score -= 5  # an interaction invisible to single-feature probes
    return max(0, min(100, score))
