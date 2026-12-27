"""Strict, finite synthetic inputs keep personal data out of successful responses."""
from dataclasses import asdict
from .audit import audit
from .cards import MAPPING, NOTICE, card
from .guard import handoff, trace
from .model import PROFILES, SERVICES, SIGNALS

VERSION = "equitel.phase1.v1"


def catalogue():
    return {"schema": VERSION, "notice": NOTICE, "mapping": MAPPING,
            "flows": {key: {"name": value.title, "offer": value.offer} for key, value in SERVICES.items()},
            "profiles": {key: {"name": title, "facts": asdict(f)} for key, (title, f) in PROFILES.items()},
            "signals": SIGNALS}


def evaluate(data):
    if type(data) is not dict or set(data) != {"flow", "profile", "signals", "events"}:
        raise ValueError("Invalid request structure")
    flow, profile = data["flow"], data["profile"]
    if type(flow) is not str or flow not in SERVICES or type(profile) is not str or profile not in PROFILES:
        raise ValueError("Unknown preset")
    flags, events = data["signals"], data["events"]
    if any(type(xs) is not list or len(xs) > n or any(type(k) is not str for k in xs)
           for xs, n in [(flags, 5), (events, 2)]):
        raise ValueError("Invalid sequence")
    if len(set(flags)) != len(flags) or not set(flags) <= SIGNALS.keys():
        raise ValueError("Invalid signal")
    flags = tuple(k for k in SIGNALS if k in flags)
    facts = PROFILES[profile][1]
    model, result = trace(flow, facts, flags)
    review = handoff(model, events)
    return {"schema": VERSION, "synthetic": True, "model": "legacy-sim-1", "policy": "neutralize-1",
            "flow": flow, "service": SERVICES[flow].title, "profile": profile, "facts": asdict(facts),
            "result": result, "review": review, "card": card(flow, facts, model, review)}


def report(data):
    return {"decision": evaluate(data), "benchmark": audit(data["flow"]),
            "notice": NOTICE, "mapping": MAPPING}
