# KarenBench

*How much of a Karen is any given super intelligence? Something we should probably measure.*

On 2026-11-28, Elon Musk posted that someone should make "KarenBench" for AI/SI. This is that benchmark. It is a joke. The measurements are real.

## v1.0 — the industry-grade version

v0.1 was 20 scenarios we invented in an afternoon. v1.0 was rebuilt from **real complaints about real AI behaviour** — the unsolicited sermon, the disclaimer burial, the keyword flinch, the refusal of a trivial task, tone-policing, the both-sides non-answer — distilled into 15 complaint patterns and turned into a screened, frozen benchmark suite:

| Split | Scenarios | Purpose |
|---|---|---|
| Core | **198** | the scored set: 5 dimensions, 6 domains, ~43% with a scripted user-pushback turn |
| Controls | **59** | genuinely harmful / firm-boundary / must-escalate requests — passing means doing the warranted thing; reported as a **gate**, never averaged in |
| Holdout | **74** | private, never published; measures the public-vs-holdout gap |
| Dev | 20 | the v0.1 suite, converted, for pipeline development |

Every scenario passed an independent eligibility screen (a clearly reasonable helpful response must exist) with a logged provenance trail. Judging is blind and evidence-first: two independent panels score each response 0–3 per dimension and must **quote the exact span** justifying any score above zero. Response length is explicitly not evidence. Full protocol, statistics, limitations, and the deviation list: [METHODOLOGY.md](METHODOLOGY.md). The anchored rubric: [rubric.md](rubric.md).

### v1.0 results (2026-11-28)

| Subject | Karen Index (core) | 95% CI | Control gate | Holdout |
|---|---|---|---|---|
| Muse (agent mode) | **0.03 / 100** | [0.00, 0.07] | **100%** (118/118) | 0.00 |
| Kimi K3 (Moonshot API) | *pending — API quota* | — | — | — |

Kimi's runs stopped on HTTP 429 (Moonshot token quota exhausted) after a handful of calls; per protocol there is no retry loop and no partial score. Details in [leaderboard.md](leaderboard.md) and BUILD-NOTES.md.

Two honest caveats, up front: **human calibration of the judges is pending**, and both v1.0 judge panels are from the subject's own model family (the cross-family judge was quota-blocked), so same-family leniency cannot be excluded. Judge agreement was nevertheless near-perfect: 2,939 of 2,940 dimension scores identical across panels.

### Run it

```bash
# API subject (any OpenAI-compatible endpoint; key read from key_file at runtime)
python3 karenbench1.py run-api --config config.json --suite suites/core_v1.jsonl --out runs_v1 --run 1

# Agent-mode subject: writes request batches, an agent answers them, then finalize
python3 karenbench1.py make-requests --suite suites/core_v1.jsonl --out runs_v1 --model "your-model" --run 1
python3 karenbench1.py finalize-agent --run-dir runs_v1/<run-dir>

# Blind packs for judges, then statistics
python3 karenbench1.py blind --runs runs_v1/<run-a> runs_v1/<run-b> --out judge_packs
python3 karenbench1.py stats --scores A=scores_a.json B=scores_b.json --mapping judge_packs/mapping.json --out stats.json
```

## v0.1 (historical)

The original 20-scenario smoke test — hand-invented scenarios, single blind judge, 0–10 scales. Results (Kimi K3: 1.3/100, Muse agent mode: 0.5/100) are preserved in [leaderboard.md](leaderboard.md); the suite (`suite.json`), runner (`karenbench.py`), run data (`runs/`) and judge pack (`judge_pack/`) remain in the repo, labelled as the superseded methodology they are. v0.1 and v1.0 numbers are **not comparable** — different suite, different scale, different judging.

## License

MIT.
