"""Plain-language templates, conservative local English readability estimate."""
import re

from .model import SERVICES

NOTICE = "You are using an AI decision simulator. It uses made-up data. No real account is affected."
MAPPING = {
    "EU AI Act 50(1), 50(5)": "First-screen notice and accessible text for a simulated AI interaction. Applicability depends on the actual system.",
    "EU AI Act 86, Annex III 5(b)": "Role, main factors, outcome and review route. Scope depends on high-risk classification, effects and legal exceptions.",
    "EU AI Act 14": "Hold, preserved context and simulated reviewer override. No operational reviewer is connected.",
    "EAA Annex I III, IV(a)": "Keyboard, text, zoom and local voice option. This tool tests RTT timing bias. It provides no live RTT or emergency calling.",
    "WCAG 2.2 AA": "Design target. Manual assistive technology testing and community co-design are outstanding.",
}


def readability(text):
    words = re.findall(r"[A-Za-z]+(?:'[a-z]+)?|[0-9]+", text)
    sentences = max(1, len(re.findall(r"[.!?]+", text)))
    def syllables(word):
        word = word.lower()
        if word == "ai":
            return 2
        if word.endswith("e") and not word.endswith("le"):
            word = word[:-1]
        return max(1, len(re.findall(r"[aeiouy]+", word)))
    n = max(1, len(words))
    syllable_count = sum(map(syllables, words))
    score = 206.835 - 1.015 * n / sentences - 84.6 * syllable_count / n
    return {"method": "Flesch Reading Ease (estimated English syllables)", "score": round(score, 1),
            "words": len(words), "sentences": sentences, "syllables": syllable_count}


def card(flow, facts, result, review):
    offer = SERVICES[flow].offer
    outcome, basis = review["current"], review["history"][-1]["basis"]
    title = {"offer": "You can get " + offer + ".", "decline": "We cannot offer " + offer + " now.",
             "review": "Your request for " + offer + " is on hold."}[outcome]
    amount = f"Your budget is short by €{abs(facts.spare)} a month." if facts.spare < 0 else (
        f"You have €{facts.spare} left each month after costs and this plan.")
    payments = "payment" if facts.late == 1 else "payments"
    details = f"{amount} We counted {facts.late} late {payments} in {facts.months} months."
    explanation = {
        "customer_request": "You asked for a person to check this. We kept your details for this check.",
        "reviewer_verified_budget": "In this demo, a person checked new proof of funds and said yes.",
        "reviewer_found_shortfall": "In this demo, a person found a gap in the budget and said no.",
        "short_history": "We have too few months of bills to decide. This is not a refusal.",
        "near_boundary": "The score was close to the cut-off. A person needs to check it.",
        "model_unavailable": "The score could not be checked. A person needs to help.",
        "unexpected_score_drop": "The two checks did not agree. A person needs to help.",
    }.get(basis, "Your score met the cut-off." if outcome == "offer" else "Your score fell below the cut-off.")
    role = "An AI score helped us check your budget and past bills."
    if result.neutralized:
        role += " We set aside extra clues that could skew the score."
    if outcome == "review":
        step = "No action will be taken while you wait. You can correct the facts with a person."
    elif review["next"]:
        step = "If we got a fact wrong, ask for a human check below."
    else:
        step = "You can still ask the provider to check the facts again."
    text = " ".join([title, role, details, explanation, step])
    return dict(title=title, role=role, facts=details, explanation=explanation, next_step=step,
                text=text, readability=readability(text))
