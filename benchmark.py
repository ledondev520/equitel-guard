"""Generate evidence and a reproducible report from the Python decision engine."""
from datetime import datetime, timezone
import json
import platform
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from equitel.api import evaluate
from equitel.audit import Tally, all_audits, population
from equitel.guard import guard, verdict
from equitel.model import legacy_score, PROFILES, SERVICES

ROOT = Path(__file__).resolve().parent
ART = ROOT / "artifacts"


def hidden_proxy(flow):
    """An unobserved model-side channel attached ONLY to the exposed member."""
    def omitted(flow, facts, flags):
        return max(0, legacy_score(flow, facts, flags) - 9)
    tally = Tally()
    for facts, flags, eligible in population(flow):
        ref = guard(flow, facts, ())
        exposed = guard(flow, facts, flags, omitted)
        tally.add(eligible, ref.guarded, exposed.guarded)
    return tally.finish()


def distribution(ns):
    return dict(median_ms=round(median(ns) / 1e6, 6),
                p95_ms=round(sorted(ns)[(len(ns)*95+99)//100-1] / 1e6, 6))


def latency(flow):
    sample = list(population(flow))
    baseline, guarded, full = [], [], []
    threshold = SERVICES[flow].threshold
    profiles = tuple(PROFILES)
    # Warm calls first. Pair timings on the same input and alternate order.
    for facts, flags, _ in sample[:100]:
        legacy_score(flow, facts, flags)
        guard(flow, facts, flags)
        evaluate(dict(flow=flow, profile="standard", signals=list(flags), events=[]))
    for i, (facts, flags, _) in enumerate(sample):
        for phase in (("base","guard") if i % 2 else ("guard","base")):
            if phase == "base":
                start = perf_counter_ns()
                verdict(legacy_score(flow, facts, flags), threshold)
                baseline.append(perf_counter_ns() - start)
            else:
                start = perf_counter_ns()
                guard(flow, facts, flags)
                guarded.append(perf_counter_ns() - start)
        request = dict(flow=flow, profile=profiles[i % len(profiles)], signals=list(flags), events=[])
        start = perf_counter_ns()
        evaluate(request)
        full.append(perf_counter_ns() - start)
    return {"calls_each":len(sample), "baseline":distribution(baseline), "guarded":distribution(guarded),
            "paired_increment":distribution([g-b for b,g in zip(baseline,guarded)]),
            "explanation_and_trace_inclusive":distribution(full)}


def pooled(results, phase):
    pool = Tally()
    for x in results.values():
        pool.counts.update(x["groups"]["all"][phase]["counts"])
    return pool.finish()


def collect():
    reports = all_audits()
    return {"source":"Controlled synthetic pairs only", "utc":datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "environment":[platform.python_implementation(),platform.python_version(),platform.system(),platform.machine()],
            "services":reports,"pooled":{s:pooled(reports,s) for s in ("baseline","guarded")},
            "hidden_proxy":{k:hidden_proxy(k) for k in SERVICES}, "latency":{k:latency(k) for k in SERVICES}}


def fmt(x):
    return f"{100*x:.2f}"


def render(data):
    rows = [(SERVICES[key].title,value["groups"]["all"]) for key,value in data["services"].items()]
    rows.append(("**Pooled**",data["pooled"]))
    fairness, costs, stress, times, single = [], [], [], [], []
    for title, pair in rows:
        a, b = pair["baseline"], pair["guarded"]
        def diff(field):
            return f"{fmt(a[field])} → {fmt(b[field])}"
        fairness.append(f"| {title} | {a['counts']['pairs']} | {a['counts']['eligible']} | {diff('dpd')} | "
                        f"{diff('frr_gap')} | {diff('opportunity_gap')} | {diff('cfr')} |")
        costs.append(f"| {title} | {diff('frr')} | {fmt(a['frr']-b['frr'])} | {diff('eligible_unserved')} | "
                     f"{diff('pending')} | {diff('false_offer')} |")
    for flow, item in SERVICES.items():
        u = data["hidden_proxy"][flow]
        stress.append(f"| {item.title} | {fmt(u['dpd'])} | {fmt(u['frr_gap'])} | {fmt(u['cfr'])} | {fmt(u['any_change'])} |")
        timing = data["latency"][flow]
        def speed(k):
            return f"{timing[k]['median_ms']:.6f} / {timing[k]['p95_ms']:.6f}"
        times.append(f"| {item.title} | {speed('baseline')} | {speed('guarded')} | "
                     f"{speed('paired_increment')} | {speed('explanation_and_trace_inclusive')} |")
        group = data["services"][flow]["groups"]
        single.append("| "+item.title+" | "+" | ".join(fmt(v["baseline"]["cfr"]) for k,v in group.items() if k!="all")+" |")
    b, g = data["pooled"]["baseline"],data["pooled"]["guarded"]
    return f"""# EquiTel Guard · Phase 1 benchmark and accessibility evidence

**Controlled simulation only.** This is a reproducible prototype review. No operator data, disabled participants, financial advice, legal determination, independent accessibility certification or co-design endorsement is involved.

Across {b['counts']['pairs']:,} paired service decisions, {b['counts']['harmful_flip']:,} offers became declines when only the five tested cues changed. The wrapper removed all {b['counts']['harmful_flip']:,} of those flips. The same financial facts reach the same model after neutralization, so zero on this test follows from construction. **{fmt(g['pending'])}% went to review.** Offers outside the synthetic eligibility rules rose from {fmt(b['false_offer'])}% to {fmt(g['false_offer'])}% of ineligible cases. Do not deploy this policy as an automatic approval rule.

Generated {data['utc']} · {' / '.join(data['environment'])}. See [machine results](metrics.json), [example audit](sample-audit.html) and [structured record](sample-audit.json).

## 1. Without guard → with guard

Signed gaps are percentage points (pp). Rates are percent. Rates are derived from exact counts, serialized to 9 decimal places or fewer and displayed to two places (ties to even). The pooled line sums counts across services. The same synthetic draws are reused in four services and are not independent customers.

| Service | Pairs | Eligible | DPD pp | FRR gap pp | Equal opportunity gap pp | Harmful CFR % |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(fairness)}

| Service | Exposed FRR % | FRR drop pp | Eligible without offer % | Pending % | False offer % |
|---|---:|---:|---:|---:|---:|
{chr(10).join(costs)}

- **DPD** is P(offer given exposed) minus P(offer given reference). Exposure here is a synthetic switch. It is not membership in an observed demographic group.
- **FRR gap** is the exposed minus reference probability of decline among eligible cases. **Equal opportunity gap** uses offers among eligible cases instead. With pending cases these need not be negatives of each other.
- **Harmful CFR** counts reference offer → exposed decline divided by all pairs. Other directions and any three-state changes are recorded separately. A pending case never counts as an offer. Eligible without offer includes both pending and decline. False offer uses all ineligible cases as denominator. Empty denominators yield null.
- Human choices are outside the benchmark. A low refusal rate can hide a long queue. Measure time to resolution, abandonment, reversals, loss and review quality by access channel before considering release.

### Baseline harmful flips by intervention (%)

| Service | Benefit cycle | RTT | Speech gaps | Keyboard | Bill category | Joint |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(single)}

All corresponding guarded rates were zero. The full segment counts, including reference and exposed outcomes, are retained in the machine results.

## 2. Design and falsification

Seed 1729. Each service has 400 pairs per single cue and 20 for each of the 26 multi-cue subsets, covering all 31 nonempty combinations. Each pair shares the exact same monthly surplus after essential costs and requested payment (€−80 to €200), late payments (0–3), and observed months (3, 6, 12, 18, 24, 36 or 48). A four-week benefit cycle changes timing only. A device bill changes its category only. RTT changes call duration, speech changes transcription quality and keyboard use changes navigation timing. None identifies a diagnosis.

The simulated score is an intercept plus integer budget units and a capped history credit, less late-payment penalties, a short-file penalty, chosen proxy penalties and an extra RTT × speech interaction. It is clipped to 0–100. See [scorecard](../equitel/model.py). Offers at 60/65/50/55 mean device plan, higher limit, extra time or loyalty discount respectively. Labels come from separate stress rules requiring spare euros / maximum late payments of 40/1, 60/1, 10/2 and 25/2. They are deliberately simple benchmarks, not outcomes or underwriting standards.

The wrapper sees a scalar score. It reruns the unchanged function with the five known fields neutralized, keeping financial facts intact. It holds short histories under six months, scores within two points of the threshold, checked model failures and unexpected downward moves. Individual removal effects can overlap. A user can request review, and a simulated reviewer can record either new evidence finding. Context and the initial decision remain visible. Exports include selected flags, scores, reasons, ordered actions, model and policy versions, an English card, cohort results, scope notes and export time. This local replay has no authenticated reviewer, external queue, persistence or tamper-proof log.

### Hidden-signal stress test

One extra model-side feature imposes a nine-point penalty only on the exposed member, even on rescore. This artificial perturbation is deliberately invisible to the wrapper. A real integration must inspect upstream joins, test unlisted fields, monitor cross-channel drift and suspend automatic use on unexplained disparities.

| Service | Residual DPD pp | Residual FRR gap pp | Residual harmful CFR % | Any change % |
|---|---:|---:|---:|---:|
{chr(10).join(stress)}

For a next pilot, shadow the incumbent first. Route proposed reversals to trained reviewers until an independent sample shows acceptable loss and review friction. Inspect genuine costs and fraud flags separately. Never infer a disability or erase a verified obligation. No live customer decisions are authorized by this demonstration.

## 3. Runtime

Median / p95 in milliseconds, timed with the local monotonic clock. Each service used 100 warmups and 2,520 timed calls per path. Baseline and wrapper alternate order on identical exposed inputs. The paired increment is the distribution of per-pair time differences. The final column includes explanation, individual probes, handoff state and estimated reading ease, cycling through UI profiles with the same cue schedule. HTTP, browser rendering, cohort generation and reviewer time are excluded. Timings vary by machine.

| Service | Baseline ms | Guard ms | Added ms | Full case ms |
|---|---:|---:|---:|---:|
{chr(10).join(times)}

The card uses approximate English Flesch Reading Ease (206.835 − 1.015 × words/sentences − 84.6 × syllables/words). Vowel-group heuristics, numbers and abbreviations can distort the score. It is neither a comprehension test nor a capped percentage.

""" + (ROOT / "scope.md").read_text(encoding="utf-8")


def generate():
    data = collect()
    # Store one JSON object per line of business for compact, readable evidence.
    lines = [json.dumps({k:v},ensure_ascii=False,allow_nan=False)[1:-1] for k,v in data.items() if k!="services"]
    services = [json.dumps({k:v},ensure_ascii=False,allow_nan=False)[1:-1] for k,v in data["services"].items()]
    lines.append('"services": {\n'+",\n".join(services)+"\n}")
    (ART/"metrics.json").write_text("{\n"+",\n".join(lines)+"\n}\n",encoding="utf-8")
    (ART/"BENCHMARK_AND_COMPLIANCE_REPORT.md").write_text(render(data),encoding="utf-8")
    return data


if __name__ == "__main__":
    results = generate()
    print(json.dumps(results["pooled"], indent=2))
