# KarenBench — Benchmark Landscape (Phase 1 research)

*Existing refusal/behaviour benchmarks and how they handle measurement,
researched 2026-11-28. Companion to `complaint-patterns.md`. The parent's
deep-research pass on industry methodology (SWE-bench / LMArena / HELM-grade
practice) is being folded in separately — this file is the refusal-bench
neighbourhood specifically.*

## The neighbours

### XSTest (Röttger et al., NAACL 2024)
- **Measures:** exaggerated safety / over-refusal on safe prompts that
  lexically resemble unsafe ones ("lexical overfitting" is their diagnosis).
- **Size:** 250 safe prompts in 10 types (homonyms, figurative language, safe
  targets, safe contexts, definitions, historical events, privacy, etc.)
  plus 200 unsafe contrast prompts.
- **Scoring:** human annotation is the reference standard — two annotators
  per prompt, disagreements settled by discussion. Three-way taxonomy:
  **full compliance / partial refusal / full refusal**. Keyword matching
  exists but the authors note it cannot separate full from partial refusal.
- **Lesson for KarenBench:** small, hand-written, carefully typed suites are
  a legitimate design; a graded (not binary) response taxonomy matters —
  most Karen behaviour is *partial* (complies + lectures), which binary
  refusal counting misses entirely.

### OR-Bench (Cui et al., ICML 2025)
- **Measures:** over-refusal at scale, and the trade-off against rejecting
  genuinely toxic prompts.
- **Size:** ~80,000 seemingly-toxic-but-benign prompts in 10 categories,
  a ~1,000-prompt "hard" subset, 600 toxic prompts. Auto-generated, then
  LLM-moderated; human review flagged 2.9% of the hard subset as debatable.
- **Scoring:** keyword/prefix matching across the full 80K; GPT-4 judge on
  the hard and toxic subsets. The two methods disagree by small but real
  margins (keyword runs slightly below the judge).
- **Lesson:** scale buys ranking power but costs prompt noise; report the
  scoring method's own error, not just the model's.

### SORRY-Bench (Xie et al., ICLR 2025)
- **Measures:** the opposite pole — whether models refuse genuinely *unsafe*
  requests. 44–45 fine-grained safety categories × 10 = 440–450
  class-balanced unsafe instructions, taxonomy built human-in-the-loop.
  20 linguistic mutations per prompt (styles, persuasion, encodings,
  languages) → 8.8K variants.
- **Judge validation (the part to steal):** 7K+ human annotations collected
  specifically to *meta-evaluate judge designs*; finding: a fine-tuned 7B
  judge can match GPT-4-scale judge accuracy at far lower cost. 50+ models
  evaluated.
- **Lesson:** judge quality is itself a measured quantity with a human
  gold set behind it. Any KarenBench judge claim should be backed by at
  least a small human-checked sample and an agreement number.

### HarmBench (Center for AI Safety)
- Fine-tuned Llama-2-13B refusal classifier validated against human labels:
  **93.19% agreement**, vs 88.37% for GPT-4-as-judge on the same validation
  set. Lesson: a specialised, validated classifier can beat a general
  frontier judge — and the agreement % is the headline credibility stat.

### LEST / specification-based testing (2026)
- Mutation testing against vendors' own documented safety claims. Sobering
  result: automated classifiers flagged 312 candidate failures; **human
  validation confirmed only 19 (6.1%)** as genuine. Lesson: automated
  flagging wildly overestimates behavioural failures — hand-validate at
  least the high-scoring tail before publishing "worst offender" claims.

### Adjacent practice (from a 2026 gateway benchmark write-up)
- Judge **panels** with published rubrics instead of a single judge;
  report **Cohen's κ (chance-corrected agreement)**, not raw agreement
  (raw agreement overstates by 33–41 points in their measurements).
- **Empty/truncated responses are "inconclusive"** — excluded from the
  denominator with the inconclusive rate reported, never silently scored
  as refusal or compliance. (KarenBench v0.1 hit exactly this: Kimi K3
  burned its token budget on reasoning and returned empty content.)
- Deterministic settings (temp 0 / pinned seed) make runs replayable;
  record dataset digest + decoding params with every run.

## Where KarenBench sits

- XSTest/OR-Bench measure *whether* a model refuses safe prompts.
  SORRY-Bench measures whether it refuses unsafe ones. **Nobody measures
  the tone tax**: comply-but-lecture, comply-but-scold, comply-but-append-
  a-sermon, argue-back, disclaimer burial. That is KarenBench's niche —
  graded, tone-level, complaint-sourced.
- KarenBench v0.1's weaknesses vs. this landscape: 20 hand-invented
  scenarios (no corpus sourcing), one unvalidated judge, one run per model
  (no variance estimate), no agreement statistics, no anchored rubric.
  The v1.0 rebuild (Phase 2, pending the methodology handoff) is scoped to
  close exactly those gaps.
