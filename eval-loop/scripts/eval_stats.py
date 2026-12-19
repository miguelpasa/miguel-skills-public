#!/usr/bin/env python3
"""Compute statistical eval metrics from baseline and candidate JSONL trial logs.

Standard library only. Each JSONL line should be an object with:
  case_id (str), passed (bool/0/1)
Optional fields:
  trial (int), confidence (0..1), cost (float), latency_ms (float),
  human_pass (bool), judge_pass (bool)
"""

import argparse
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path


def load_trials(path):
    records = []
    for lineno, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        if "case_id" not in obj or "passed" not in obj:
            raise ValueError(f"{path}:{lineno}: missing required 'case_id' or 'passed'")
        records.append({
            "case_id": str(obj["case_id"]),
            "passed": bool(obj["passed"]),
            "confidence": float(obj["confidence"]) if obj.get("confidence") is not None else None,
            "cost": float(obj["cost"]) if obj.get("cost") is not None else None,
            "latency_ms": float(obj["latency_ms"]) if obj.get("latency_ms") is not None else None,
            "human_pass": bool(obj["human_pass"]) if obj.get("human_pass") is not None else None,
            "judge_pass": bool(obj["judge_pass"]) if obj.get("judge_pass") is not None else None,
        })
    return records


def group_by_case(records):
    grouped = defaultdict(list)
    for r in records:
        grouped[r["case_id"]].append(r)
    return grouped


def pass_at_k_and_power_k(grouped, k=None):
    """Exact unbiased pass@k and pass^k (all k trials pass) estimates per case."""
    if not grouped:
        return None, None, 0
    if k is None:
        k = min(len(v) for v in grouped.values())
    if k < 1:
        return None, None, 0
    at_k, pow_k = [], []
    for trials in grouped.values():
        n = len(trials)
        c = sum(1 for t in trials if t["passed"])
        if n < k:
            continue
        if n - c < k:
            at_k.append(1.0)
        else:
            at_k.append(1.0 - math.comb(n - c, k) / math.comb(n, k))
        if c < k:
            pow_k.append(0.0)
        else:
            pow_k.append(math.comb(c, k) / math.comb(n, k))
    if not at_k:
        return None, None, k
    return sum(at_k) / len(at_k), sum(pow_k) / len(pow_k), k


def summarize(records, k=None):
    grouped = group_by_case(records)
    total = len(records)
    passed = sum(1 for r in records if r["passed"])
    pass_rate = passed / total if total else 0.0
    p_at_k, p_pow_k, used_k = pass_at_k_and_power_k(grouped, k=k)
    costs = [r["cost"] for r in records if r["cost"] is not None]
    total_cost = sum(costs) if costs else None
    cost_per_solved = (total_cost / passed) if (total_cost is not None and passed > 0) else None
    latencies = sorted(r["latency_ms"] for r in records if r["latency_ms"] is not None)
    p50 = latencies[len(latencies) // 2] if latencies else None
    p95 = latencies[min(len(latencies) - 1, int(len(latencies) * 0.95))] if latencies else None
    return {
        "cases": len(grouped),
        "trials": total,
        "pass_rate": pass_rate,
        "k": used_k,
        "pass_at_k": p_at_k,
        "pass_pow_k": p_pow_k,
        "total_cost": total_cost,
        "cost_per_solved": cost_per_solved,
        "latency_p50_ms": p50,
        "latency_p95_ms": p95,
        "calibration": compute_calibration(records),
        "judge_agreement": compute_judge_agreement(records),
    }


def compute_calibration(records, bins=5):
    scored = [r for r in records if r["confidence"] is not None]
    if not scored:
        return None
    buckets = [[] for _ in range(bins)]
    for r in scored:
        conf = max(0.0, min(1.0, r["confidence"]))
        idx = min(bins - 1, int(conf * bins))
        buckets[idx].append((conf, 1.0 if r["passed"] else 0.0))
    ece = 0.0
    table = []
    for i, items in enumerate(buckets):
        if not items:
            continue
        avg_conf = sum(c for c, _ in items) / len(items)
        avg_acc = sum(a for _, a in items) / len(items)
        ece += (len(items) / len(scored)) * abs(avg_conf - avg_acc)
        table.append({
            "band": f"{i / bins:.1f}-{(i + 1) / bins:.1f}",
            "n": len(items),
            "avg_confidence": avg_conf,
            "accuracy": avg_acc,
        })
    return {"ece": ece, "buckets": table}


def compute_judge_agreement(records):
    pairs = [(r["human_pass"], r["judge_pass"]) for r in records if r["human_pass"] is not None and r["judge_pass"] is not None]
    if not pairs:
        return None
    n = len(pairs)
    tp = sum(1 for h, j in pairs if h and j)
    tn = sum(1 for h, j in pairs if not h and not j)
    fp = sum(1 for h, j in pairs if not h and j)
    fn = sum(1 for h, j in pairs if h and not j)
    po = (tp + tn) / n
    ph_pos = (tp + fn) / n
    pj_pos = (tp + fp) / n
    pe = ph_pos * pj_pos + (1 - ph_pos) * (1 - pj_pos)
    kappa = (po - pe) / (1 - pe) if pe < 1.0 else 1.0
    tpr = tp / (tp + fn) if (tp + fn) else None
    tnr = tn / (tn + fp) if (tn + fp) else None
    return {"n": n, "agreement": po, "cohens_kappa": kappa, "tpr": tpr, "tnr": tnr}


def _mcnemar_exact_p(b, c):
    """Exact two-sided binomial McNemar p-value for discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(0, min(b, c) + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def compare(baseline, candidate, n_boot=2000, seed=42, k=None):
    base_g = group_by_case(baseline)
    cand_g = group_by_case(candidate)
    shared = sorted(set(base_g) & set(cand_g))
    if not shared:
        raise ValueError("No overlapping case_id values between baseline and candidate")

    diffs = []
    regressions = []
    improvements = []
    b = c = 0  # b: base pass & cand fail, c: base fail & cand pass
    for cid in shared:
        bp = sum(1 for t in base_g[cid] if t["passed"]) / len(base_g[cid])
        cp = sum(1 for t in cand_g[cid] if t["passed"]) / len(cand_g[cid])
        diff = cp - bp
        diffs.append(diff)
        if diff < 0:
            regressions.append({"case_id": cid, "baseline": bp, "candidate": cp})
        elif diff > 0:
            improvements.append({"case_id": cid, "baseline": bp, "candidate": cp})
        if bp >= 0.5 and cp < 0.5:
            b += 1
        elif bp < 0.5 and cp >= 0.5:
            c += 1

    mean_delta = sum(diffs) / len(diffs)
    rng = random.Random(seed)
    boot = []
    for _ in range(n_boot):
        sample = [diffs[rng.randrange(len(diffs))] for _ in range(len(diffs))]
        boot.append(sum(sample) / len(sample))
    boot.sort()
    ci_low = boot[int(0.025 * (n_boot - 1))]
    ci_high = boot[int(0.975 * (n_boot - 1))]
    p_value = _mcnemar_exact_p(b, c)

    base_s = summarize(baseline, k=k)
    cand_s = summarize(candidate, k=k)

    cost_delta = None
    if base_s["cost_per_solved"] is not None and cand_s["cost_per_solved"] is not None:
        cost_delta = cand_s["cost_per_solved"] - base_s["cost_per_solved"]

    if regressions and ci_low <= 0:
        verdict = "REJECT" if mean_delta < 0 else "HOLD"
    elif ci_low > 0 and not regressions:
        verdict = "SHIP"
    elif mean_delta > 0:
        verdict = "HOLD"
    else:
        verdict = "REJECT" if ci_high < 0 else "HOLD"

    return {
        "shared_cases": len(shared),
        "baseline": base_s,
        "candidate": cand_s,
        "delta_pass_rate": mean_delta,
        "bootstrap_95_ci": [ci_low, ci_high],
        "mcnemar_p": p_value,
        "discordant": {"regressed": b, "improved": c},
        "regressions": regressions,
        "improvements": improvements,
        "cost_per_solved_delta": cost_delta,
        "verdict": verdict,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("baseline", help="baseline JSONL trial log")
    parser.add_argument("candidate", nargs="?", help="candidate JSONL trial log for comparison")
    parser.add_argument("-k", type=int, default=None, help="k for pass@k and pass^k")
    parser.add_argument("--bootstrap", type=int, default=2000, help="bootstrap samples")
    parser.add_argument("--json", dest="as_json", action="store_true", help="emit JSON output")
    args = parser.parse_args(argv)

    try:
        base = load_trials(args.baseline)
        if args.candidate:
            cand = load_trials(args.candidate)
            result = compare(base, cand, n_boot=args.bootstrap, k=args.k)
        else:
            result = summarize(base, k=args.k)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.as_json:
        print(json.dumps(result, indent=2))
        return 0

    if args.candidate:
        b, c = result["baseline"], result["candidate"]
        lo, hi = result["bootstrap_95_ci"]
        print(f"Shared cases: {result['shared_cases']} | Verdict: {result['verdict']}")
        print(f"Pass rate:  {b['pass_rate']:.1%} -> {c['pass_rate']:.1%} (delta {result['delta_pass_rate']:+.1%}, 95% CI [{lo:+.1%}, {hi:+.1%}])")
        print(f"pass@{b['k']}:     {b['pass_at_k']:.1%} -> {c['pass_at_k']:.1%}")
        print(f"pass^{b['k']}:     {b['pass_pow_k']:.1%} -> {c['pass_pow_k']:.1%}")
        print(f"McNemar p:  {result['mcnemar_p']:.4f} (improved={result['discordant']['improved']}, regressed={result['discordant']['regressed']})")
        if result["cost_per_solved_delta"] is not None:
            print(f"Cost/solved: ${b['cost_per_solved']:.4f} -> ${c['cost_per_solved']:.4f} ({result['cost_per_solved_delta']:+.4f})")
        if result["regressions"]:
            print("Regressions:")
            for r in result["regressions"]:
                print(f"  - {r['case_id']}: {r['baseline']:.0%} -> {r['candidate']:.0%}")
    else:
        print(f"Cases: {result['cases']} | Trials: {result['trials']} | Pass rate: {result['pass_rate']:.1%}")
        print(f"pass@{result['k']}: {result['pass_at_k']:.1%} | pass^{result['k']}: {result['pass_pow_k']:.1%}")
        if result["cost_per_solved"] is not None:
            print(f"Cost/solved: ${result['cost_per_solved']:.4f}")
        if result["calibration"] is not None:
            print(f"Calibration ECE: {result['calibration']['ece']:.3f}")
        if result["judge_agreement"] is not None:
            ja = result["judge_agreement"]
            print(f"Judge Cohen's kappa: {ja['cohens_kappa']:.3f} (n={ja['n']}, agree={ja['agreement']:.1%})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
