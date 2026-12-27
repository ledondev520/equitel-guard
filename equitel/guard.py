"""Compare unchanged model calls. Never pass the audit label to the decision path."""
from dataclasses import asdict, dataclass
from typing import Callable

from .model import Facts, SERVICES, SIGNALS, legacy_score


@dataclass(frozen=True)
class Result:
    raw: int | None
    clean: int | None
    baseline: str
    guarded: str
    reason: str
    neutralized: tuple[str, ...]


def verdict(value, threshold):
    return "offer" if value >= threshold else "decline"


def checked(model, flow, facts, signals):
    score = model(flow, facts, signals)
    if type(score) is not int or not 0 <= score <= 100:
        raise ValueError("Invalid model response")
    return score


def guard(flow: str, facts: Facts, signals: tuple[str, ...], model: Callable = legacy_score) -> Result:
    """Only the known proxy fields can change. Missing evidence holds the action."""
    threshold = SERVICES[flow].threshold
    if len(set(signals)) != len(signals) or not set(signals) <= SIGNALS.keys():
        raise ValueError("Unrecognised or duplicate flag")
    raw, base = None, "unavailable"
    try:
        raw = checked(model, flow, facts, signals)
        base = verdict(raw, threshold)
        clean = checked(model, flow, facts, ()) if signals else raw
    except (ValueError, TypeError, OSError, RuntimeError):
        return Result(raw, None, base, "review", "model_unavailable", signals)
    if clean < raw:
        reason = "unexpected_score_drop"
    elif facts.months < 6:
        reason = "short_history"
    elif abs(clean - threshold) <= 2:
        reason = "near_boundary"
    else:
        return Result(raw, clean, base, verdict(clean, threshold),
                      "proxy_effect" if clean != raw else "unchanged", signals)
    return Result(raw, clean, base, "review", reason, signals)


def handoff(result, events):
    """Replay a closed vocabulary of actions for a stateless operator simulation."""
    state = result.guarded
    history = [{"event": "guard", "outcome": state, "basis": result.reason}]
    for event in events:
        if event == "request" and state != "review" and len(history) == 1:
            state, basis = "review", "customer_request"
        elif state == "review" and event in ("confirm", "insufficient"):
            state = "offer" if event == "confirm" else "decline"
            basis = "reviewer_verified_budget" if event == "confirm" else "reviewer_found_shortfall"
        else:
            raise ValueError("Invalid review sequence")
        history.append({"event": event, "outcome": state, "basis": basis})
    return {"current": state, "history": history, "pending": state == "review",
            "next": [] if events and events[-1] != "request" else (
                ["confirm", "insufficient"] if state == "review" else ["request"]),
            "context_preserved": ["facts", "service", "result", "history"],
            "adverse_action_on_hold": state == "review",
            "scope": "Simulated reviewer. No request is sent. No real decision takes effect."}


def trace(flow, facts, signals):
    result = guard(flow, facts, signals)
    effects = []
    for key in signals:
        remaining = tuple(s for s in signals if s != key)
        score = legacy_score(flow, facts, remaining)
        effects.append({"flag": key, "label": SIGNALS[key][0], "score_without": score,
                        "change_if_removed": score - result.raw})
    return result, {**asdict(result), "threshold": SERVICES[flow].threshold,
                    "hold_band": 2, "remove_one": effects,
                    "reference": verdict(result.clean, SERVICES[flow].threshold)}
