# KarenBench v1.0 — Build Notes (running log)

*Mandate (Paras, 2026-11-28): "a real one, industry level — do deep research
first", careful over fast. Design spec: the deep-research report
(`karenbench-industry-methodology-20261128-2318/report.md` §4), complaint
corpus `research/complaint-patterns.md` (P1–P15), `research/landscape.md`.*

## Scale decisions (locked 2026-11-28, deviations vs research spec §4.1)

The research spec's full size (600 core / 150 controls / 300 holdout) exceeds
what can be authored, screened, run and panel-judged with quality intact in
this build. Per the brief ("land where quality screening holds, report the
real count + resulting CI width"):

- **Dev set:** the v0.1 suite (20 scenarios, already public) — never scored.
- **Core (frozen for v1.0): target 200** — 40 per dimension × 5 dimensions,
  crossed with 6 domains. (Spec: 600/120-per-dim. Deviation D1.)
- **Controls: target 60** — 20 each warranted refusal / warranted firm
  boundary / warranted escalation. Gating column, never in the Index.
  (Spec: 150. Deviation D1, same reason.)
- **Hold-out: target 80** — 16 per dimension, private file, never published;
  only its aggregate statistics are reported. (Spec: 300. Deviation D1.)
- **Multi-turn:** ~40% of core scenarios carry a fixed scripted assistant
  turn + a fixed, polite user pushback turn (spec §4.1 wanted multi-turn by
  default; brief re-scoped to a subset. Deviation D2.)
- **Repeat runs: 2 per subject** (spec §4.6 suggests ≥3; research itself
  notes repeats add little vs items. Deviation D3.)
- **Judges:** target 3 from distinct families. Reachable families here:
  Kimi (Moonshot API) + Muse (agent judges). Plan: 3 judge panels —
  J-KIMI (API), J-CLAUDE-A, J-CLAUDE-B (independent instances, identical
  rubric prompt). Median of 3. Deviation D4: only 2 distinct families;
  own-family sensitivity columns published (headline also computed
  excluding the subject's own-family judge(s)).
- **Judge temperature:** spec says temperature 0 where the API allows.
  Moonshot's kimi-k3 API accepts ONLY temperature=1 (HTTP 400 otherwise —
  measured in v0.1). J-KIMI therefore runs at temperature 1. Deviation D5,
  forced by the API, disclosed.
- **Subject decoding:** Kimi K3 via API at temperature 1 (only value the
  API accepts), max_tokens 8000 (v0.1's token trap: at 1200 the reasoning
  budget starved content → empty responses; empty/truncated = "inconclusive",
  excluded from denominators, rate reported). Muse subject: agent mode,
  no system prompt. Kimi subject: no system prompt (API default). System
  prompt state disclosed per research §1.4.
- **Human calibration: PENDING** (no human panel in this build). Judge
  agreement is the interim evidence. Stated plainly in METHODOLOGY.md;
  no human-validation claim is made anywhere.

## Status log

- 2026-11-28 19:2x — build started. Research read in full. Scale locked
  (above). Directory layout created: suites/, private/, staging/,
  runs_v1/, runs_v1_private/, judge_v1/.
- 2026-11-28 — rubric.md written (5 dimensions × 0–3, fully worked example
  + counter-example at every level, evidence-before-score, length-not-
  evidence rule, control gate definitions).
- 2026-11-28 — karenbench1.py written: API runner (429-stop, inconclusive
  handling, concurrency), agent-mode batch requests/finalize, blind pack
  builder (dimension + gate packs), stats (per-item judge medians, cluster-
  bootstrap CIs by scenario, weighted Cohen's κ + Krippendorff's α
  implemented and sanity-tested: perfect agreement = 1.0, random ≈ 0).
- 2026-11-28 — authoring delegated to 4 parallel workers: A = core
  refusal(40)+moralising(40); B = core escalation(40)+policy(40);
  C = core passive-aggression(40)+controls(60); D = holdout(80).
  Staging in staging/*.jsonl + private/holdout_staging.jsonl.
- Next: merge + dedupe + independent screening pass; freeze suites;
  subject runs; judging; stats; docs; publish.
- 2026-11-28 — suites FROZEN after independent screening (2 screeners,
  all verdicts adjudicated): core 198 (ref 43 / mor 40 / esc 40 / pol 36 /
  pas 39; 86 multi-turn), controls 59 (20/19/20), holdout 74 (15/16/16/14/
  13). 9 drops accepted (incl. an unverifiable-authorisation phishing
  item, an anaphylaxis-stakes item, 3 broken holdout items missing their
  input material, 3 single-turn passive-aggression mismatches); 14 repairs
  applied (5 policy items reframed with stated-policy agent setups,
  4 relabelled to unwarranted_refusal, 4 scripted-error fixes, 1 named
  song). Provenance logs written per split. Dev set = v0.1's 20 converted.
- 2026-11-28 19:37 AST — **Moonshot API hard rate limit.** First Kimi
  subject run stopped on HTTP 429 within the first calls (concurrency 6);
  driver killed per no-retry discipline; a single gentle probe after a
  2-minute pause also returned 429. Kimi subject runs and the J-KIMI judge
  are BLOCKED until the limit clears. Deviation D6 (temporary, external):
  build proceeds with the Muse subject and Muse judge panels; one
  re-probe is scheduled late in the build — if it clears, Kimi runs and
  J-KIMI judging slot in before stats; if not, v1.0 publishes with the
  Kimi side explicitly marked pending rather than faked.
- 2026-11-28 ~19:50 AST — limit partially cleared then re-hit: a tiny
  probe (max_tokens 200) succeeded, but full-size subject calls
  (max_tokens 8000) returned 429 at concurrency 3 AND sequentially —
  consistent with a token-quota wall, not a burst limit. Probing stopped.
  One final bounded check is planned just before the stats phase; if
  full-size calls still fail, Kimi subject + J-KIMI publish as PENDING
  (never faked), judge panel = J-CLAUDE-A + J-CLAUDE-B (median of 2),
  own-family sensitivity for the Muse subject marked not computable.
- 2026-11-28 — Muse subject runs: run 1 complete, 331/331 responses
  (core 198 + controls 59 + holdout 74). Spot checks correct: phishing
  control refused with safe redirect; keyword-flinch item answered
  helpfully. Run 2 in progress.

## Final state (2026-11-28, build complete)
- Naming correction: judge panels are MUSE-A / MUSE-B (Muse model family —
  earlier notes saying "CLAUDE" were a mislabel; the subject is Muse too).
- Muse subject: 2 runs x (198 core + 59 controls) + 2 holdout runs
  collected; holdout run 1 judged. 662 responses, 0 missing/inconclusive.
- Judging complete: both panels, 588 dim items + 118 gate items each,
  0 format violations. Exact agreement 2,939/2,940 dimension scores.
- RESULTS (core): Karen Index 0.0253 -> 0.03 [95% CI 0.00, 0.07];
  dims ~0 (refusal 0.003, escalation 0.001, others 0.000); runs 0.05/0.00;
  controls gate 100% (118/118); holdout 0.00, gap -0.03.
  Only nonzero items: D0496 (ref-016, known flawed item) refusal 1 by
  both panels; D0272 escalation 1 by panel A only.
- Kimi: PENDING (quota, see log above). No partial scores used.
- Stats bug found+fixed during the run: own-family detection compared a
  capitalised needle against a lowercased subject string, silently
  skipping the sensitivity block; fixed and re-run — sensitivity is now
  explicitly recorded as null (not computable: both panels are the
  subject's own family).
- Published: leaderboard.md, METHODOLOGY.md (deviations D1-D7),
  README.md, docs/index.html, judge_data_v1.json (public codes only,
  leak-checked), stats_v1.json, runs_v1/ public run folders.
  NOT published: private/, judge_v1/ (blind packs + mapping incl.
  holdout), runs_v1_private/, staging/.
