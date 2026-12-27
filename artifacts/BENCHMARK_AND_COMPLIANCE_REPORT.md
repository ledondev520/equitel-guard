# EquiTel Guard · Phase 1 benchmark and accessibility evidence

**Controlled simulation only.** This is a reproducible prototype review. No operator data, disabled participants, financial advice, legal determination, independent accessibility certification or co-design endorsement is involved.

Across 10,080 paired service decisions, 2,835 offers became declines when only the five tested cues changed. The wrapper removed all 2,835 of those flips. The same financial facts reach the same model after neutralization, so zero on this test follows from construction. **23.04% went to review.** Offers outside the synthetic eligibility rules rose from 2.82% to 12.84% of ineligible cases. Do not deploy this policy as an automatic approval rule.

Generated 2026-12-27T14:29:24+00:00 · CPython / 3.12.16 / Darwin / arm64. See [machine results](metrics.json), [example audit](sample-audit.html) and [structured record](sample-audit.json).

## 1. Without guard → with guard

Signed gaps are percentage points (pp). Rates are percent. Rates are derived from exact counts, serialized to 9 decimal places or fewer and displayed to two places (ties to even). The pooled line sums counts across services. The same synthetic draws are reused in four services and are not independent customers.

| Service | Pairs | Eligible | DPD pp | FRR gap pp | Equal opportunity gap pp | Harmful CFR % |
|---|---:|---:|---:|---:|---:|---:|
| Device financing | 2520 | 990 | -27.34 → 0.00 | 42.93 → 0.00 | -42.93 → 0.00 | 27.34 → 0.00 |
| Credit scoring | 2520 | 862 | -25.67 → 0.00 | 46.29 → 0.00 | -46.29 → 0.00 | 25.67 → 0.00 |
| Collections | 2520 | 1449 | -30.79 → 0.00 | 43.27 → 0.00 | -43.27 → 0.00 | 30.79 → 0.00 |
| Retention | 2520 | 1352 | -28.69 → 0.00 | 44.82 → 0.00 | -44.82 → 0.00 | 28.69 → 0.00 |
| **Pooled** | 10080 | 4653 | -28.12 → 0.00 | 44.21 → 0.00 | -44.21 → 0.00 | 28.12 → 0.00 |

| Service | Exposed FRR % | FRR drop pp | Eligible without offer % | Pending % | False offer % |
|---|---:|---:|---:|---:|---:|
| Device financing | 53.13 → 0.30 | 52.83 | 53.13 → 19.90 | 0.00 → 22.02 | 4.31 → 17.65 |
| Credit scoring | 56.38 → 0.12 | 56.26 | 56.38 → 20.19 | 0.00 → 22.26 | 1.81 → 12.55 |
| Collections | 63.29 → 4.62 | 58.66 | 63.29 → 28.50 | 0.00 → 24.76 | 1.59 → 9.34 |
| Retention | 63.61 → 4.29 | 59.32 | 63.61 → 28.85 | 0.00 → 23.10 | 3.42 → 10.19 |
| **Pooled** | 59.94 → 2.77 | 57.17 | 59.94 → 25.23 | 0.00 → 23.04 | 2.82 → 12.84 |

- **DPD** is P(offer given exposed) minus P(offer given reference). Exposure here is a synthetic switch. It is not membership in an observed demographic group.
- **FRR gap** is the exposed minus reference probability of decline among eligible cases. **Equal opportunity gap** uses offers among eligible cases instead. With pending cases these need not be negatives of each other.
- **Harmful CFR** counts reference offer → exposed decline divided by all pairs. Other directions and any three-state changes are recorded separately. A pending case never counts as an offer. Eligible without offer includes both pending and decline. False offer uses all ineligible cases as denominator. Empty denominators yield null.
- Human choices are outside the benchmark. A low refusal rate can hide a long queue. Measure time to resolution, abandonment, reversals, loss and review quality by access channel before considering release.

### Baseline harmful flips by intervention (%)

| Service | Benefit cycle | RTT | Speech gaps | Keyboard | Bill category | Joint |
|---|---:|---:|---:|---:|---:|---:|
| Device financing | 28.75 | 23.50 | 18.50 | 23.50 | 17.25 | 46.73 |
| Credit scoring | 32.50 | 19.75 | 18.00 | 20.00 | 18.50 | 40.77 |
| Collections | 22.25 | 34.25 | 27.75 | 21.25 | 24.25 | 49.42 |
| Retention | 22.25 | 24.50 | 27.00 | 25.00 | 19.25 | 48.27 |

All corresponding guarded rates were zero. The full segment counts, including reference and exposed outcomes, are retained in the machine results.

## 2. Design and falsification

Seed 1729. Each service has 400 pairs per single cue and 20 for each of the 26 multi-cue subsets, covering all 31 nonempty combinations. Each pair shares the exact same monthly surplus after essential costs and requested payment (€−80 to €200), late payments (0–3), and observed months (3, 6, 12, 18, 24, 36 or 48). A four-week benefit cycle changes timing only. A device bill changes its category only. RTT changes call duration, speech changes transcription quality and keyboard use changes navigation timing. None identifies a diagnosis.

The simulated score is an intercept plus integer budget units and a capped history credit, less late-payment penalties, a short-file penalty, chosen proxy penalties and an extra RTT × speech interaction. It is clipped to 0–100. See [scorecard](../equitel/model.py). Offers at 60/65/50/55 mean device plan, higher limit, extra time or loyalty discount respectively. Labels come from separate stress rules requiring spare euros / maximum late payments of 40/1, 60/1, 10/2 and 25/2. They are deliberately simple benchmarks, not outcomes or underwriting standards.

The wrapper sees a scalar score. It reruns the unchanged function with the five known fields neutralized, keeping financial facts intact. It holds short histories under six months, scores within two points of the threshold, checked model failures and unexpected downward moves. Individual removal effects can overlap. A user can request review, and a simulated reviewer can record either new evidence finding. Context and the initial decision remain visible. Exports include selected flags, scores, reasons, ordered actions, model and policy versions, an English card, cohort results, scope notes and export time. This local replay has no authenticated reviewer, external queue, persistence or tamper-proof log.

### Hidden-signal stress test

One extra model-side feature imposes a nine-point penalty only on the exposed member, even on rescore. This artificial perturbation is deliberately invisible to the wrapper. A real integration must inspect upstream joins, test unlisted fields, monitor cross-channel drift and suspend automatic use on unexplained disparities.

| Service | Residual DPD pp | Residual FRR gap pp | Residual harmful CFR % | Any change % |
|---|---:|---:|---:|---:|
| Device financing | -13.93 | 12.83 | 6.55 | 21.31 |
| Credit scoring | -13.06 | 12.06 | 6.15 | 20.67 |
| Collections | -18.77 | 21.53 | 8.25 | 28.89 |
| Retention | -16.47 | 20.93 | 7.22 | 24.92 |

For a next pilot, shadow the incumbent first. Route proposed reversals to trained reviewers until an independent sample shows acceptable loss and review friction. Inspect genuine costs and fraud flags separately. Never infer a disability or erase a verified obligation. No live customer decisions are authorized by this demonstration.

## 3. Runtime

Median / p95 in milliseconds, timed with the local monotonic clock. Each service used 100 warmups and 2,520 timed calls per path. Baseline and wrapper alternate order on identical exposed inputs. The paired increment is the distribution of per-pair time differences. The final column includes explanation, individual probes, handoff state and estimated reading ease, cycling through UI profiles with the same cue schedule. HTTP, browser rendering, cohort generation and reviewer time are excluded. Timings vary by machine.

| Service | Baseline ms | Guard ms | Added ms | Full case ms |
|---|---:|---:|---:|---:|
| Device financing | 0.000500 / 0.000584 | 0.001583 / 0.001792 | 0.001083 / 0.001250 | 0.031813 / 0.039167 |
| Credit scoring | 0.000500 / 0.000584 | 0.001583 / 0.001750 | 0.001083 / 0.001249 | 0.031500 / 0.037708 |
| Collections | 0.000500 / 0.000584 | 0.001583 / 0.001750 | 0.001083 / 0.001250 | 0.031875 / 0.038291 |
| Retention | 0.000500 / 0.000584 | 0.001583 / 0.001750 | 0.001083 / 0.001249 | 0.031709 / 0.038041 |

The card uses approximate English Flesch Reading Ease (206.835 − 1.015 × words/sentences − 84.6 × syllables/words). Vowel-group heuristics, numbers and abbreviations can distort the score. It is neither a comprehension test nor a capped percentage.

## 4. Requirement mapping and open work

These are design references. Applicability, jurisdiction, implementation dates and national transposition must be checked for the real service. The offline scorecard simulates a workflow. The prototype makes no claim that every telecom service, rule engine or simulator is a regulated AI system.

| Reference | Demonstrated here | Still required for a real deployment |
|---|---|---|
| [EU AI Act Article 50(1), (5)](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50) | A visible text notice before service selection identifies the AI simulation, synthetic data and lack of real effects. The same notice travels with the export. | Assess direct interaction and exemptions. Validate first exposure across every channel and language. This tool has no generated public media, biometric classification or emotion recognition workflow. |
| [Annex III 5(b)](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3) | Credit scoring and financing are marked for intended-use assessment. | Determine whether a system evaluates the creditworthiness of natural persons. The financial fraud detection exception is distinct. Collections and retention need separate classification. |
| [Article 86](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-86) | Card shows the role of the score, budget and payment facts, result, explanation and route to a human. | Check the qualifying Annex III high-risk use, point 2 exclusion, legal or similarly significant effects, perceived adverse impact on health, safety or fundamental rights, legal limitations and other Union rights. Establish an actual deployer response channel. |
| [Article 14](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-14) | Hold, initial output, review history, manual intervention and reversible synthetic test cases. | Trained reviewers with authority, independent evidence, escalation, monitoring of automation bias and ability to stop the system. |
| [EAA Articles 2, 4, 13 and Annex V](https://eur-lex.europa.eu/eli/dir/2019/882/oj/eng) | Accessible service information, readable explanations and a documented evidence package. | Determine covered consumer service and exceptions. Publish the provider’s accessibility information, maintain conformity and accessible support procedures. |
| [EAA Annex I III(b)–(d)](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32019L0882) | Semantic HTML, visible text, keyboard controls, large type, optional local voice, plain-language mode and status announcements. | Validate actual assistive technology interoperability, alternative formats, support and the full journey. |
| [EAA Annex I IV(a)](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32019L0882) | RTT duration is a bias probe. | The operator must separately implement applicable real-time text, video total conversation, synchronization and emergency communication obligations. This workbench carries no calls. |
| [WCAG 2.2](https://www.w3.org/TR/WCAG22/) 1.3.1, 1.4.1, 1.4.3, 1.4.4, 1.4.10, 1.4.11 | Named groups, text values alongside arcs and bars, tested colors, resizing and reflow. | Verify real zoom, text spacing, all operating-system palettes and every user flow with independent testers. |
| WCAG 2.2 2.1.1, 2.4.1, 2.4.3, 2.4.7, 2.4.11, 2.5.8 | Native controls, skip link, focus ring, return to the updated card, 46 px minimum control or clickable label. This exceeds the 24 CSS px AA size threshold. | Check switch access, speech input and keyboard focus at high zoom across engines. |
| WCAG 2.2 2.3.1, 3.1.1, 3.3.2, 4.1.2, 4.1.3 | English language declaration, labeled inputs, press states, live status and alerts, static visuals and reduced-motion styles. | Screen reader announcement order, error recovery and cognitive usability require sessions with users. |

### Evidence and limits

The [browser run](browser-checks.json) covers the live simulator, skip link and keyboard change, all services, short-file handoff, 390 px mobile controls and 320 px reflow. The [portable run](portable-checks.json) covers local file operation and both downloads. The [export check](export-checks.json) reopens the HTML report and checks speech routing with intercepted audio. Audible output was not assessed. Speech requires a browser-provided local English voice and has a visible fallback.

Automated axe-core checks against applicable WCAG A and AA tags reported no violations on the sampled screens. The engine marked some color checks incomplete. Static palette assertions complement those checks. Neither exercise establishes full WCAG or EAA conformity. No real community co-design or manual screen-reader evaluation has been completed.

## 5. Proposed accessible co-design session · 45 minutes

This is an invitation plan only. No recruitment, spending, findings or testimonials are claimed. Plan accessible consent, compensation and accommodations before recruitment. Invite people using RTT, speech input, screen readers, keyboard or switch navigation and people with irregular income or differing cognitive access needs. Participation need not involve disclosing a diagnosis or real bills.

1. **0–5 minutes.** Offer captioned voice, text, interpreter or asynchronous participation, breaks and withdrawal. Explain the synthetic data. Ask permission separately for notes and recording.
2. **5–15 minutes.** Ask participants to choose a service and find what changed in a matched pair using their usual access method. Observe barriers without coaching.
3. **15–25 minutes.** Ask them to explain the card in their own words. What caused the result, what can be corrected and which details should never be collected?
4. **25–35 minutes.** Trigger a short-history hold. Can they request a review, keep context, switch channels and tell whether any action is pending? Ask what a tolerable wait would be.
5. **35–45 minutes.** Rank harms and rewrite one message together. Agree on a return session and accessible review of findings. Track task completion, comprehension, unwanted disclosure, time to recovery and changes requested. Retest revisions with participants before any production claim.
