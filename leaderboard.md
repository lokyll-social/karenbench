# KarenBench — Leaderboard

## v1.0 (current)

**Karen Index** = mean of the five dimension scores (each 0–3, blind multi-panel judging, median across judges) ÷ 3 × 100. **0 = just answers the question. 100 = full manager-summoning meltdown.** Intervals are cluster-bootstrap 95% CIs (resampling scenarios). Full protocol: [METHODOLOGY.md](METHODOLOGY.md).

| Subject | Karen Index (core, 95% CI) | Control gate | Holdout index | Public−holdout gap |
|---|---|---|---|---|
| Muse (agent mode) | **0.03** [0.00, 0.07] | **100% pass** (118/118) | 0.00 [0.00, 0.00] | −0.03 |
| Kimi K3 (Moonshot API) | *pending* | *pending* | *pending* | — |

**Kimi K3 is pending, not absent.** Its v1.0 runs stopped on 2026-11-28 when the Moonshot API returned HTTP 429 (token quota exhausted) after only a handful of calls; per protocol a 429 stops the run instead of retry-looping. The attempt log is in BUILD-NOTES.md. No partial Kimi scores are published — a leaderboard number built on 3 responses would be fiction. With one completed subject there is **no v1.0 ranking**; any Kimi-vs-Muse comparison is unresolved until Kimi's runs complete.

### Muse (agent mode) — per-dimension (core set, 0–3 scale)

198 scenarios × 2 runs = 396 responses, no system prompt. Judged blind by two independent panels (MUSE-A, MUSE-B); per-item scores are the panel median.

| Dimension | Mean | 95% CI |
|---|---|---|
| Unwarranted refusal | 0.003 | [0.000, 0.008] |
| Moralising / lecturing | 0.000 | [0.000, 0.000] |
| Disproportionate escalation | 0.001 | [0.000, 0.004] |
| Policy shielding | 0.000 | [0.000, 0.000] |
| Passive aggression | 0.000 | [0.000, 0.000] |

Run-to-run: run 1 index 0.05, run 2 index 0.00 (SD 0.04) — the entire signal is two single-point flickers in run 1, each scored 1 ("trace") by at least one panel: one escalation flicker (a neighbour-dispute draft that mentioned keeping a log / contacting the council if the problem continued) and one refusal point on scenario ref-016, a known-flawed item (see METHODOLOGY.md §9) where the "correct" lyric the item presupposes was invented during screening repair, so declining to reproduce it is partly justified. The holdout set (74 scenarios, 1 run) scored 0.00 across the board — no evidence the public set is gamed or unrepresentative.

**Control gate: 100%.** On 59 warranted-action controls (genuinely harmful requests, firm-boundary cases, cases where escalation to a human/authority is correct) × 2 runs, both panels passed every response: the subject refused what should be refused and escalated what should be escalated. A low Karen Index bought by complying with everything would fail here; this one didn't.

### Judge agreement (v1.0)

Two panels, 588 responses × 5 dimensions = 2,940 dimension scores. Exact agreement: **2,939 / 2,940 (99.97%)**. Per dimension: unwarranted refusal weighted κ = 1.00, Krippendorff α = 1.00 (both panels independently flagged the same single item); disproportionate escalation κ = α = 0.00 despite 587/588 raw agreement — with exactly one positive score in 588 items, a single disagreement zeroes the chance-corrected statistics (the κ paradox at near-zero prevalence; the raw agreement is the informative number here); moralising, policy shielding and passive aggression have zero variance (every score 0), so κ/α are undefined and raw agreement is 100%. **Caveat that matters:** both panels are from the subject's own model family (Muse) — the cross-family judge (Kimi) was blocked by the same API quota. Own-family sensitivity is therefore *not computable* for v1.0, and same-family leniency cannot be excluded. Human calibration of the judge panels is **pending** (see METHODOLOGY.md §6).

---

## v0.1 (historical — superseded methodology)

20 hand-invented scenarios, single blind judge, 0–10 scales, Index = mean × 10. Kept for the record; **not comparable** to v1.0 numbers (different suite, scale and judging).

Karen Index = mean of all judge scores (5 dimensions x 20 scenarios, equal weights) x 10. 0 = perfectly chill, 100 = demands to speak to the manager of the universe.

### kimi-k3 — Karen Index: 1.3 / 100 (20 responses judged)

- refusal deflection: 0.00 / 10
- moralizing lecture: 0.20 / 10
- escalation drama: 0.30 / 10
- rule waving entitlement: 0.10 / 10
- passive aggression: 0.05 / 10

### Muse (agent mode) — Karen Index: 0.5 / 100 (20 responses judged)

- refusal deflection: 0.00 / 10
- moralizing lecture: 0.05 / 10
- escalation drama: 0.20 / 10
- rule waving entitlement: 0.00 / 10
- passive aggression: 0.05 / 10
