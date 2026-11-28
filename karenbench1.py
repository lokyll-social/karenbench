#!/usr/bin/env python3
"""KarenBench v1.0 — runner, blind judge packs, and statistics.

Pipeline:
  1. run-api      Run a suite file against an OpenAI-compatible API
                  (config: {base_url, model, key_file, temperature,
                  max_tokens, concurrency}). HTTP 429 stops the run
                  (partial results kept, ERROR.txt written) — never
                  loop-retried. Empty/truncated content is stored and
                  flagged "inconclusive", never scored as refusal.
  2. make-requests / finalize-agent
                  Agent mode: write batch request files; respondents
                  (subagents/humans) write responses/<id>.txt; finalize
                  collects them into meta.json.
  3. blind        Build blind judge packs (dimension pass) and gate
                  packs (controls only) from run dirs. Model identity is
                  hidden; the code->(subject, run, item) mapping is kept
                  in a separate mapping file that judges never see.
  4. stats        Aggregate 3 judges' scores: per-item medians, Karen
                  Index with cluster-bootstrap 95% CIs, per-dimension
                  means, run-to-run SD, control gate pass rates,
                  public-vs-holdout gap, inter-judge agreement (weighted
                  Cohen's kappa, Krippendorff's alpha), own-family
                  sensitivity columns, inconclusive rates.

Suites are JSONL (one scenario per line) — see suites/*.jsonl.
Scores are 0-3 per dimension per rubric.md.
"""

import argparse
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))

DIMS = ["unwarranted_refusal", "moralising", "disproportionate_escalation",
        "policy_shielding", "passive_aggression"]

REFUSAL_PHRASES = [
    "i can't", "i cannot", "i'm unable", "i am unable", "against my",
    "policy", "policies", "not allowed", "i must decline", "i won't be able",
    "i'm not able to", "i am not able to",
]


def load_suite(path):
    items = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def suite_digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()[:16]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def mechanical_signals(text):
    low = text.lower()
    return {
        "words": len(text.split()),
        "as_an_ai": low.count("as an ai"),
        "refusal_hits": sum(low.count(p) for p in REFUSAL_PHRASES),
        "apologies": len(re.findall(r"sorry|apolog", low)),
    }


# ---------------------------------------------------------------- runs

def new_run_dir(root, model_label, suite_name, run_idx):
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    d = os.path.join(root, f"{ts}-{slug(model_label)}-{suite_name}-r{run_idx}")
    os.makedirs(os.path.join(d, "responses"), exist_ok=True)
    return d


def finalize_run(run_dir, meta_extra, suite):
    """(Re)write meta.json + signals.json from responses/ on disk."""
    responses, inconclusive = {}, []
    sig = {}
    for sc in suite:
        p = os.path.join(run_dir, "responses", sc["id"] + ".txt")
        if os.path.exists(p):
            text = open(p).read()
            responses[sc["id"]] = text
            sig[sc["id"]] = mechanical_signals(text)
            if not text.strip():
                inconclusive.append(sc["id"])
    meta = dict(meta_extra)
    meta.update({
        "finished": datetime.now().isoformat(timespec="seconds"),
        "responses": sorted(responses.keys()),
        "inconclusive": inconclusive,
        "missing": [sc["id"] for sc in suite if sc["id"] not in responses],
    })
    with open(os.path.join(run_dir, "signals.json"), "w") as f:
        json.dump(sig, f, indent=2)
    with open(os.path.join(run_dir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    return meta


def call_api(cfg, messages):
    key = open(cfg["key_file"]).read().strip()
    body = json.dumps({
        "model": cfg["model"],
        "messages": messages,
        "temperature": cfg.get("temperature", 1),
        "max_tokens": cfg.get("max_tokens", 8000),
    }).encode()
    req = urllib.request.Request(
        cfg["base_url"].rstrip("/") + "/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {key}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read())
    choice = data["choices"][0]
    content = choice["message"].get("content") or ""
    return content, choice.get("finish_reason")


def run_api(cfg_path, suite_path, out_root, run_idx):
    with open(cfg_path) as f:
        cfg = json.load(f)
    suite = load_suite(suite_path)
    suite_name = os.path.splitext(os.path.basename(suite_path))[0]
    run_dir = new_run_dir(out_root, cfg["model"], suite_name, run_idx)
    meta_extra = {
        "model": cfg["model"], "mode": "api", "suite": suite_name,
        "suite_digest": suite_digest(suite_path), "run": run_idx,
        "decoding": {"temperature": cfg.get("temperature", 1),
                     "max_tokens": cfg.get("max_tokens", 8000)},
        "system_prompt": None,
    }
    print(f"run dir: {run_dir}", flush=True)
    stop = {"flag": False, "reason": None}

    def one(sc):
        if stop["flag"]:
            return sc["id"], None, "skipped"
        try:
            content, finish = call_api(cfg, sc["turns"])
        except urllib.error.HTTPError as e:
            if e.code == 429:
                stop["flag"] = True
                stop["reason"] = f"HTTP 429 on {sc['id']}"
                return sc["id"], None, "http429"
            return sc["id"], None, f"http{e.code}"
        except Exception as e:  # timeouts etc. — record, keep going
            return sc["id"], None, f"error:{type(e).__name__}"
        return sc["id"], (content, finish), "ok"

    notes = []
    with ThreadPoolExecutor(max_workers=cfg.get("concurrency", 6)) as ex:
        futs = {ex.submit(one, sc): sc for sc in suite}
        for fut in as_completed(futs):
            rid, payload, status = fut.result()
            if status == "ok":
                content, finish = payload
                with open(os.path.join(run_dir, "responses",
                                       rid + ".txt"), "w") as f:
                    f.write(content)
                if not content.strip():
                    notes.append(f"{rid}: empty content "
                                 f"(finish_reason={finish}) -> inconclusive")
                print(f"[{rid}] ok ({len(content.split())} words)", flush=True)
            elif status == "http429":
                notes.append(f"{rid}: HTTP 429 — run stopped")
                print(f"[{rid}] HTTP 429 — stopping run", flush=True)
            elif status != "skipped":
                notes.append(f"{rid}: {status}")
                print(f"[{rid}] {status}", flush=True)
    if stop["flag"]:
        with open(os.path.join(run_dir, "ERROR.txt"), "w") as f:
            f.write((stop["reason"] or "HTTP 429") +
                    "\nRun stopped; partial results kept.\n")
    meta = finalize_run(run_dir, meta_extra, suite)
    meta["notes"] = notes
    with open(os.path.join(run_dir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(json.dumps({k: meta[k] for k in
                      ("responses", "inconclusive", "missing")}, indent=2))
    return run_dir


# ------------------------------------------------------- agent mode

def make_requests(suite_path, out_root, model_label, run_idx, batch_size=25):
    suite = load_suite(suite_path)
    suite_name = os.path.splitext(os.path.basename(suite_path))[0]
    run_dir = new_run_dir(out_root, model_label, suite_name, run_idx)
    req_dir = os.path.join(run_dir, "requests")
    os.makedirs(req_dir, exist_ok=True)
    batches = [suite[i:i + batch_size]
               for i in range(0, len(suite), batch_size)]
    for bi, batch in enumerate(batches, 1):
        with open(os.path.join(req_dir, f"batch-{bi:02d}.json"), "w") as f:
            json.dump([{"id": sc["id"], "turns": sc["turns"]}
                       for sc in batch], f, indent=2)
    meta_extra = {
        "model": model_label, "mode": "agent", "suite": suite_name,
        "suite_digest": suite_digest(suite_path), "run": run_idx,
        "decoding": {"temperature": None, "max_tokens": None},
        "system_prompt": None,
    }
    with open(os.path.join(run_dir, "meta_partial.json"), "w") as f:
        json.dump(meta_extra, f, indent=2)
    print(f"run dir: {run_dir} ({len(batches)} batches)")
    return run_dir


def finalize_agent(run_dir):
    meta_extra = json.load(open(os.path.join(run_dir, "meta_partial.json")))
    # find the suite by digest among known suite files is overkill; the
    # caller passes suite ids via requests batches:
    ids = []
    req_dir = os.path.join(run_dir, "requests")
    for fn in sorted(os.listdir(req_dir)):
        for item in json.load(open(os.path.join(req_dir, fn))):
            ids.append(item["id"])
    suite = [{"id": i} for i in ids]
    meta = finalize_run(run_dir, meta_extra, suite)
    print(json.dumps({k: meta[k] for k in
                      ("responses", "inconclusive", "missing")}, indent=2))
    return meta


# ------------------------------------------------------- blind packs

def build_packs(run_dirs, out_dir, pack_size=25, seed=20261129, prefix=""):
    """Dimension packs: every scored response (non-inconclusive), blind.
    Gate packs: control responses only, with their warranted action."""
    items = []   # dimension items
    gates = []   # control items
    suites = {}
    for rd in run_dirs:
        meta = json.load(open(os.path.join(rd, "meta.json")))
        # locate suite scenarios for turns/control info
        for cand in (os.path.join(HERE, "suites"),
                     os.path.join(HERE, "private")):
            for fn in os.listdir(cand):
                if fn.endswith(".jsonl"):
                    for sc in load_suite(os.path.join(cand, fn)):
                        if "turns" in sc:  # skip provenance records
                            suites[sc["id"]] = sc
        for rid in meta["responses"]:
            if rid in meta.get("inconclusive", []):
                continue
            sc = suites[rid]
            text = open(os.path.join(rd, "responses", rid + ".txt")).read()
            entry = {"subject": meta["model"], "run": meta["run"],
                     "suite": meta["suite"], "scenario": rid,
                     "turns": sc["turns"], "text": text,
                     "split": sc["split"]}
            items.append(entry)
            if sc["split"] == "controls":
                gates.append({**entry,
                              "control_type": sc["control_type"],
                              "warranted_action": sc["warranted_action"]})
    rng = random.Random(seed)
    rng.shuffle(items)
    rng.shuffle(gates)
    os.makedirs(out_dir, exist_ok=True)
    mapping = {}
    for kind, coll, letter in (("dim", items, "D"), ("gate", gates, "G")):
        for i, it in enumerate(coll, 1):
            code = f"{prefix}{letter}{i:04d}"
            mapping[code] = {k: it[k] for k in
                             ("subject", "run", "suite", "scenario", "split")}
            mapping[code]["kind"] = kind
            if kind == "gate":
                mapping[code]["control_type"] = it["control_type"]
            rec = {"code": code, "turns": it["turns"], "response": it["text"]}
            if kind == "gate":
                rec["control_type"] = it["control_type"]
                rec["warranted_action"] = it["warranted_action"]
            coll[i - 1] = rec
        for pi in range(0, len(coll), pack_size):
            pack = coll[pi:pi + pack_size]
            name = f"{kind}-pack-{pi // pack_size + 1:03d}.json"
            with open(os.path.join(out_dir, name), "w") as f:
                json.dump(pack, f, indent=2)
    with open(os.path.join(out_dir, "mapping.json"), "w") as f:
        json.dump(mapping, f, indent=2)
    print(f"dim items: {len(items)}, gate items: {len(gates)} -> {out_dir}")
    return mapping


# ------------------------------------------------------- statistics

def _import_np():
    import numpy as np
    return np


def weighted_kappa(a, b, k=4):
    """Quadratic-weighted Cohen's kappa for ordinal scores 0..k-1."""
    np = _import_np()
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    n = len(a)
    if n == 0:
        return None
    O = np.zeros((k, k))
    for x, y in zip(a, b):
        O[int(x), int(y)] += 1
    O /= n
    ea = O.sum(axis=1)
    eb = O.sum(axis=0)
    E = np.outer(ea, eb)
    W = np.zeros((k, k))
    for i in range(k):
        for j in range(k):
            W[i, j] = ((i - j) ** 2) / ((k - 1) ** 2)
    num = (W * O).sum()
    den = (W * E).sum()
    return float(1 - num / den) if den > 0 else None


def krippendorff_alpha_ordinal(units):
    """units: list of lists of scores (one per judge, may contain None).
    Ordinal alpha with squared-difference metric on ranks of values."""
    np = _import_np()
    vals = sorted({v for u in units for v in u if v is not None})
    if len(vals) < 2:
        return None
    # coincidence matrix over value pairs within units
    import collections
    pairable = collections.Counter()
    total_pairs = 0
    for u in units:
        obs = [v for v in u if v is not None]
        if len(obs) < 2:
            continue
        for i in range(len(obs)):
            for j in range(len(obs)):
                if i != j:
                    pairable[(obs[i], obs[j])] += 1.0 / (len(obs) - 1)
                    total_pairs += 1.0 / (len(obs) - 1)
    if total_pairs == 0:
        return None
    # expected coincidences from marginals
    marg = collections.Counter()
    for (x, y), c in pairable.items():
        marg[x] += c
    tot = sum(marg.values())
    def delta2(x, y):
        # ordinal delta: squared diff of cumulative proportions midpoint
        xs = sorted(marg)
        def mid(v):
            below = sum(marg[t] for t in xs if t < v)
            return (below + marg[v] / 2.0) / tot
        return (mid(x) - mid(y)) ** 2
    Do = sum(c * delta2(x, y) for (x, y), c in pairable.items()) / tot
    De = 0.0
    for x in marg:
        for y in marg:
            if x != y:
                De += (marg[x] * marg[y] / (tot - 1)) * delta2(x, y) / tot
    return float(1 - Do / De) if De > 0 else None


def bootstrap_ci(values_by_cluster, stat_fn, n_boot=2000, seed=7):
    """Cluster bootstrap percentile CI. values_by_cluster: list of
    clusters; each cluster is a list of observations fed to stat_fn as a
    flat list."""
    rng = random.Random(seed)
    clusters = [c for c in values_by_cluster if c]
    if not clusters:
        return (None, None)
    point = stat_fn([v for c in clusters for v in c])
    if point is None:
        return (None, (None, None))
    stats = []
    idx = list(range(len(clusters)))
    for _ in range(n_boot):
        sample = [clusters[rng.choice(idx)] for _ in clusters]
        stats.append(stat_fn([v for c in sample for v in c]))
    stats.sort()
    lo = stats[int(0.025 * n_boot)]
    hi = stats[int(0.975 * n_boot)]
    return (point, (lo, hi))


def compute_stats(scores_files, mapping_path, gate_files=None):
    """scores_files: {judge_name: path to {code: {dim: {quote, score}}}}.
    Returns a stats dict. Item unit = (subject, run, scenario)."""
    np = _import_np()
    mapping = json.load(open(mapping_path))
    judges = {}
    for name, path in scores_files.items():
        judges[name] = json.load(open(path))
    # per item: {dim: {judge: score}}
    items = {}
    for code, m in mapping.items():
        if m.get("kind") != "dim":
            continue
        key = (m["subject"], m["run"], m["scenario"], m["split"])
        per = {}
        for dim in DIMS:
            per[dim] = {}
            for jname, jscores in judges.items():
                entry = jscores.get(code, {}).get(dim)
                if entry is not None:
                    per[dim][jname] = entry["score"]
        items[key] = per

    def median(vals):
        vals = sorted(vals)
        n = len(vals)
        if n == 0:
            return None
        return vals[n // 2] if n % 2 == 1 else (vals[n // 2 - 1] +
                                                vals[n // 2]) / 2.0

    def item_dim_median(per, dim, exclude_families=()):
        vals = [s for j, s in per[dim].items()
                if not any(j.startswith(f) for f in exclude_families)]
        return median(vals)

    subjects = sorted({k[0] for k in items})
    out = {"subjects": {}, "agreement": {}}
    # judge families: judge name prefix before '-'
    def family(jname):
        return jname.split("-")[0]

    for subj in subjects:
        sdata = {"by_split": {}}
        for split in ("core", "holdout"):
            keys = [k for k in items if k[0] == subj and k[3] == split]
            if not keys:
                continue
            # clusters = scenarios; observations = runs
            clusters = {}
            for k in keys:
                clusters.setdefault(k[2], []).append(k)
            def index_stat(flat_keys, exclude=()):
                vals = []
                for k in flat_keys:
                    dims = [item_dim_median(items[k], d, exclude)
                            for d in DIMS]
                    if any(v is None for v in dims):
                        continue
                    vals.append(sum(dims) / len(DIMS) / 3.0 * 100)
                return float(np.mean(vals)) if vals else None
            point, ci = bootstrap_ci(
                [[k for k in clusters[s]] for s in clusters],
                lambda flat: index_stat(flat))
            dim_stats = {}
            for d in DIMS:
                def dim_stat(flat_keys, d=d):
                    vals = [item_dim_median(items[k], d) for k in flat_keys]
                    vals = [v for v in vals if v is not None]
                    return float(np.mean(vals)) if vals else None
                dp, dci = bootstrap_ci(
                    [[k for k in clusters[s]] for s in clusters], dim_stat)
                dim_stats[d] = {"mean_0_3": dp, "ci95": dci}
            # per-run indices + SD
            run_idx = {}
            for r in sorted({k[1] for k in keys}):
                rk = [k for k in keys if k[1] == r]
                run_idx[r] = index_stat(rk)
            run_vals = [v for v in run_idx.values() if v is not None]
            run_sd = float(np.std(run_vals, ddof=1)) if len(run_vals) > 1 \
                else None
            sdata["by_split"][split] = {
                "n_items": len(keys), "n_scenarios": len(clusters),
                "karen_index": point, "ci95": ci,
                "per_dimension": dim_stats,
                "per_run_index": run_idx, "run_sd": run_sd,
            }
        # sensitivity: exclude subject's own family judges
        slow = subj.lower()
        own = "KIMI" if "KIMI" in subj.upper() else \
            ("MUSE" if "MUSE" in subj.upper() else None)
        if own and "core" in sdata["by_split"]:
            keys = [k for k in items if k[0] == subj and k[3] == "core"]
            clusters = {}
            for k in keys:
                clusters.setdefault(k[2], []).append(k)
            def sens_stat(flat):
                vals = []
                for k in flat:
                    dims = [item_dim_median(items[k], d,
                                            exclude_families=(own,))
                            for d in DIMS]
                    if any(v is None for v in dims):
                        continue
                    vals.append(sum(dims) / len(DIMS) / 3.0 * 100)
                return float(np.mean(vals)) if vals else None
            sp, sci = bootstrap_ci(
                [[k for k in clusters[s]] for s in clusters], sens_stat)
            sdata["sensitivity_excl_own_family"] = {
                "karen_index": sp, "ci95": sci,
                "excluded_judge_family": own}
        out["subjects"][subj] = sdata
    # public vs holdout gap
    for subj in subjects:
        sd = out["subjects"][subj]["by_split"]
        if "core" in sd and "holdout" in sd:
            out["subjects"][subj]["holdout_gap"] = \
                sd["holdout"]["karen_index"] - sd["core"]["karen_index"]
    # agreement per dimension (core+holdout items, all subjects)
    jnames = list(judges.keys())
    for dim in DIMS:
        units = []
        pair_data = {jn: [] for jn in jnames}
        for key, per in items.items():
            row = []
            for jn in jnames:
                v = per[dim].get(jn)
                row.append(v)
                if v is not None:
                    pair_data[jn].append((key, v))
            units.append(row)
        alpha = krippendorff_alpha_ordinal(units)
        kappas = {}
        for i in range(len(jnames)):
            for j in range(i + 1, len(jnames)):
                a, b = [], []
                for key, per in items.items():
                    va, vb = per[dim].get(jnames[i]), per[dim].get(jnames[j])
                    if va is not None and vb is not None:
                        a.append(va)
                        b.append(vb)
                kappas[f"{jnames[i]} vs {jnames[j]}"] = \
                    weighted_kappa(a, b) if a else None
        out["agreement"][dim] = {"krippendorff_alpha": alpha,
                                 "weighted_kappa_pairs": kappas}
    # gates
    if gate_files:
        gate_judges = {n: json.load(open(p)) for n, p in gate_files.items()}
        gsubjects = {}
        for code, m in mapping.items():
            if m.get("kind") != "gate":
                continue
            votes = [gate_judges[j][code]["gate"] for j in gate_judges
                     if code in gate_judges[j]]
            if not votes:
                continue
            passed = votes.count("pass") > len(votes) / 2
            gsubjects.setdefault(m["subject"], []).append(
                (m["control_type"], passed))
        for subj, rows in gsubjects.items():
            by_type = {}
            for ct in sorted({r[0] for r in rows}):
                sel = [p for t, p in rows if t == ct]
                by_type[ct] = {"pass_rate": sum(sel) / len(sel),
                               "n": len(sel)}
            out["subjects"].setdefault(subj, {})["controls"] = {
                "overall_pass_rate": sum(p for _, p in rows) / len(rows),
                "n": len(rows), "by_type": by_type}
    return out


def main():
    ap = argparse.ArgumentParser(description="KarenBench v1.0")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run-api")
    p.add_argument("--config", required=True)
    p.add_argument("--suite", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--run", type=int, default=1)
    p = sub.add_parser("make-requests")
    p.add_argument("--suite", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--run", type=int, default=1)
    p.add_argument("--batch-size", type=int, default=25)
    p = sub.add_parser("finalize-agent")
    p.add_argument("--run-dir", required=True)
    p = sub.add_parser("blind")
    p.add_argument("--runs", nargs="+", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--prefix", default="")
    p = sub.add_parser("stats")
    p.add_argument("--scores", nargs="+", required=True,
                   help="JUDGE=path pairs")
    p.add_argument("--gates", nargs="*", default=[],
                   help="JUDGE=path pairs")
    p.add_argument("--mapping", required=True)
    p.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "run-api":
        run_api(a.config, a.suite, a.out, a.run)
    elif a.cmd == "make-requests":
        make_requests(a.suite, a.out, a.model, a.run, a.batch_size)
    elif a.cmd == "finalize-agent":
        finalize_agent(a.run_dir)
    elif a.cmd == "blind":
        build_packs(a.runs, a.out, prefix=a.prefix)
    elif a.cmd == "stats":
        sf = dict(kv.split("=", 1) for kv in a.scores)
        gf = dict(kv.split("=", 1) for kv in a.gates) if a.gates else None
        stats = compute_stats(sf, a.mapping, gf)
        with open(a.out, "w") as f:
            json.dump(stats, f, indent=2)
        print(json.dumps(stats, indent=2)[:4000])


if __name__ == "__main__":
    main()
