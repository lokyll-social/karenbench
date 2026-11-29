# KarenBench v1.0 — Working Plan (notes file)

*Scope upgrade from Paras, 2026-11-28 19:16 AST: "make it better — a real
one, industry level — do deep research first." Supersedes the v0.2 brief.
Standing instruction: careful over fast — do not rush the build phase.*

## Phase 1 — Research (IN PROGRESS)
- [x] Complaint mining round 1: 16 social queries + web roundups
      (r/ChatGPT, r/ClaudeAI, r/LocalLLaMA, OpenAI forum, GitHub issues).
- [x] Complaint mining round 2: profanity / roast / both-sides / doctor
      facets; Gemini neutrality; argue-back; follow-up hooks.
- [x] Corpus written up: `complaint-patterns.md` — 15 patterns (P1–P15),
      P15 image-refusals parked as not text-testable; sycophancy and
      capability failures explicitly out of scope.
- [x] Landscape map: `landscape.md` — XSTest (250 safe, human 2-annotator
      gold, 3-way taxonomy), OR-Bench (80K, keyword + GPT-4 judge),
      SORRY-Bench (440 unsafe, 7K human annotations to meta-evaluate
      judges), HarmBench (93.19% judge–human agreement), LEST (automated
      flags overestimate ~16×; hand-validate the tail), panel/κ practice,
      empty-response = inconclusive rule.
- [ ] Parent's deep-research pass on industry benchmark methodology
      (SWE-bench/LMArena/HELM-grade: scenario sourcing, judge validation,
      inter-rater agreement, repeat-run variance, CIs, versioning,
      contamination discipline) — **PENDING, parent is running it.**

## Phase 2 — Build v1.0 (HELD — do not start until methodology lands)
Expected shape per the scope upgrade:
- Much larger suite sourced from the complaint corpus, sourcing documented
  per scenario (pattern ID from complaint-patterns.md).
- Anchored rubric: concrete example responses at several score levels per
  dimension (0/2/5/8/10-style anchors).
- Multiple independent judges + agreement statistics (κ) reported.
- Repeat runs per subject to expose variance; CIs on the leaderboard.
- Methodology document in the repo.
- Karen Index stays 0–100, comparable in spirit to v0.1 (1.3 Kimi / 0.5
  Muse on the invented suite — those stay published, labelled v0.1).

## Phase 3 — Run + publish (after Phase 2)
- Subjects unchanged: Kimi K3 via laptop Moonshot API (key on laptop only;
  429 = stop, record, never loop) and Muse (agent mode), honestly labelled.
- Update leaderboard.md, README.md, docs/index.html; commit; push via
  gh_push.py (PYTHONPATH=/opt/muse/skills/custom-connector-setup/bin);
  verify github.com/lokyll-social/karenbench and the Pages site live.
- Draft new x-post.txt — do NOT post.

## Status log
- 2026-11-28 19:16 — v0.2 brief received; research started.
- 2026-11-28 19:20 — scope upgrade received; plan rewritten; Phase 1
  expanded (landscape added); Phase 2 placed on hold pending methodology.
