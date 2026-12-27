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
