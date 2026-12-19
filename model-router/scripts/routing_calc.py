#!/usr/bin/env python3
"""Dual-mode quantitative calculator for model routing and local inference fit.

Standard library only.
Subcommands:
  cascade  Expected cost, break-even accept rate, prompt-cache & Batch economics
  local    Dense/MoE weight + GQA KV-cache memory + bandwidth-bound decode tok/s
"""

import argparse
import json
import sys


def calc_cascade(
    cheap_cost,
    frontier_cost,
    accept_rate,
    verifier_cost=0.0,
    cache_hit_rate=0.0,
    cache_discount=0.90,
    batch_discount=0.0,
):
    """Compare direct frontier vs cheap->frontier cascade per 1,000 tasks."""
    cache_mult = 1.0 - max(0.0, min(1.0, cache_hit_rate)) * max(0.0, min(1.0, cache_discount))
    batch_mult = 1.0 - max(0.0, min(1.0, batch_discount))
    c_low = cheap_cost * batch_mult
    c_high_direct = frontier_cost * cache_mult * batch_mult
    # Escalated calls often arrive on a cold frontier prefix unless warmed separately.
    c_high_escalated = frontier_cost * batch_mult
    direct_total = c_high_direct
    cascade_total = c_low + verifier_cost + (1.0 - accept_rate) * c_high_escalated
    if c_high_escalated > 0:
        break_even = 1.0 - (direct_total - c_low - verifier_cost) / c_high_escalated
    else:
        break_even = 0.0
    savings = direct_total - cascade_total
    savings_pct = (savings / direct_total * 100.0) if direct_total > 0 else 0.0
    return {
        "direct_cost": direct_total,
        "cascade_cost": cascade_total,
        "savings": savings,
        "savings_pct": savings_pct,
        "break_even_accept_rate": break_even,
        "recommendation": (
            "CASCADE" if (savings > 0 and 0.0 <= break_even <= 1.0)
            else "DIRECT_FRONTIER"
        ),
    }


def calc_local(
    total_params_b,
    active_params_b=None,
    bits=4.5,
    layers=32,
    kv_heads=8,
    head_dim=128,
    context=8192,
    kv_bytes=1.0,
    mem_gb=24.0,
    bandwidth_gbs=500.0,
    overhead_gb=1.5,
):
    """Estimate VRAM/RAM footprint and theoretical memory-bandwidth decode tok/s."""
    active = active_params_b if active_params_b is not None else total_params_b
    weights_gb = (total_params_b * 1e9 * (bits / 8.0)) / (1024 ** 3)
    # 2 tensors (K and V) per layer * kv_heads * head_dim * context * bytes_per_elem
    kv_cache_gb = (2 * layers * kv_heads * head_dim * context * kv_bytes) / (1024 ** 3)
    total_gb = weights_gb + kv_cache_gb + overhead_gb
    active_gb = (active * 1e9 * (bits / 8.0)) / (1024 ** 3)
    theoretical_tps = (bandwidth_gbs / active_gb) if active_gb > 0 else 0.0
    # Real engines typically reach ~60-75% of peak memory bandwidth on decode.
    realistic_tps = theoretical_tps * 0.65
    fits = total_gb <= mem_gb
    return {
        "weights_gb": round(weights_gb, 2),
        "kv_cache_gb": round(kv_cache_gb, 2),
        "overhead_gb": round(overhead_gb, 2),
        "total_gb": round(total_gb, 2),
        "mem_gb": mem_gb,
        "fits": fits,
        "headroom_gb": round(mem_gb - total_gb, 2),
        "theoretical_tps": round(theoretical_tps, 1),
        "realistic_tps": round(realistic_tps, 1),
        "verdict": (
            "FITS_FAST" if (fits and realistic_tps >= 20)
            else "FITS_SLOW" if fits
            else "OOM_OR_SWAP"
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)

    pc = sub.add_parser("cascade", help="compute cascade break-even and cache/batch economics")
    pc.add_argument("--cheap", type=float, required=True, help="cost per task on cheap tier")
    pc.add_argument("--frontier", type=float, required=True, help="cost per task on frontier tier")
    pc.add_argument("--accept", type=float, required=True, help="fraction of tasks accepted on cheap tier (0..1)")
    pc.add_argument("--verifier", type=float, default=0.0, help="cost per task of verifier gate")
    pc.add_argument("--cache-hit", type=float, default=0.0, help="direct frontier prefix-cache hit rate (0..1)")
    pc.add_argument("--cache-discount", type=float, default=0.90, help="discount fraction on cached input (default 0.90)")
    pc.add_argument("--batch-discount", type=float, default=0.0, help="async Batch API discount fraction (e.g. 0.50)")
    pc.add_argument("--json", dest="as_json", action="store_true")

    pl = sub.add_parser("local", help="estimate local model memory, KV cache, and decode tok/s")
    pl.add_argument("--params", type=float, required=True, help="total parameters in billions")
    pl.add_argument("--active", type=float, default=None, help="active parameters in billions (for MoE)")
    pl.add_argument("--bits", type=float, default=4.5, help="quantized bits per weight (e.g. 4.5 for Q4_K_M)")
    pl.add_argument("--layers", type=int, default=32)
    pl.add_argument("--kv-heads", type=int, default=8, help="GQA KV head count")
    pl.add_argument("--head-dim", type=int, default=128)
    pl.add_argument("--context", type=int, default=8192)
    pl.add_argument("--kv-quant", choices=("fp16", "q8", "q4"), default="q8", help="KV cache precision")
    pl.add_argument("--mem", type=float, default=24.0, help="available VRAM/unified RAM in GB")
    pl.add_argument("--bandwidth", type=float, default=500.0, help="memory bandwidth in GB/s")
    pl.add_argument("--overhead", type=float, default=1.5, help="runtime/CUDA/OS overhead in GB")
    pl.add_argument("--json", dest="as_json", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "cascade":
        res = calc_cascade(
            args.cheap, args.frontier, args.accept,
            verifier_cost=args.verifier, cache_hit_rate=args.cache_hit,
            cache_discount=args.cache_discount, batch_discount=args.batch_discount,
        )
        if args.as_json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Direct frontier cost:  {res['direct_cost']:.6f}")
            print(f"Cascade expected cost: {res['cascade_cost']:.6f} (savings {res['savings_pct']:+.1f}%)")
            print(f"Break-even accept:     {res['break_even_accept_rate']:.1%}")
            print(f"Recommendation:        {res['recommendation']}")
    else:
        kv_bytes = {"fp16": 2.0, "q8": 1.0, "q4": 0.5}[args.kv_quant]
        res = calc_local(
            args.params, active_params_b=args.active, bits=args.bits,
            layers=args.layers, kv_heads=args.kv_heads, head_dim=args.head_dim,
            context=args.context, kv_bytes=kv_bytes, mem_gb=args.mem,
            bandwidth_gbs=args.bandwidth, overhead_gb=args.overhead,
        )
        if args.as_json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Weights: {res['weights_gb']} GB | KV cache: {res['kv_cache_gb']} GB | Overhead: {res['overhead_gb']} GB")
            print(f"Total:   {res['total_gb']} GB / {res['mem_gb']} GB (headroom {res['headroom_gb']:+.2f} GB)")
            print(f"Decode:  ~{res['realistic_tps']} tok/s realistic ({res['theoretical_tps']} tok/s peak BW)")
            print(f"Verdict: {res['verdict']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
