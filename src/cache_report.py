import array
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cache_sim import BLOCKS, MISS_PENALTY, SIZES, sweep


def load(prefix):
    prefix = Path(prefix)
    summary = json.loads(prefix.with_suffix(".json").read_text())
    raw = array.array("H")
    raw.frombytes(prefix.with_suffix(".trace").read_bytes())
    return summary, raw


def write_plots(name, rows, out_dir):
    out_dir = Path(out_dir)
    plt.figure(figsize=(7, 4))
    for ways, label in ((1, "direct-mapped"), (2, "2-way"), (4, "4-way")):
        xs, ys = [], []
        for size in SIZES:
            match = [r for r in rows if r["size"] == size and r["block"] == 4 and r["ways"] == ways]
            if match:
                xs.append(size)
                ys.append(match[0]["miss_rate"] * 100)
        plt.plot(xs, ys, marker="o", label=label)
    plt.xscale("log", base=2)
    plt.xticks(SIZES, [str(s) for s in SIZES])
    plt.xlabel("Cache size (bytes)")
    plt.ylabel("Miss rate (%)")
    plt.title(f"{name}: miss rate vs size (block = 4)")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_dir / f"{name}_miss_vs_size.png", dpi=140)
    plt.close()

    plt.figure(figsize=(7, 4))
    for ways, label in ((1, "direct-mapped"), (2, "2-way"), (4, "4-way")):
        xs, ys = [], []
        for block in BLOCKS:
            match = [r for r in rows if r["size"] == 128 and r["block"] == block and r["ways"] == ways]
            if match:
                xs.append(block)
                ys.append(match[0]["miss_rate"] * 100)
        plt.plot(xs, ys, marker="o", label=label)
    plt.xscale("log", base=2)
    plt.xticks(BLOCKS, [str(b) for b in BLOCKS])
    plt.xlabel("Block size (bytes)")
    plt.ylabel("Miss rate (%)")
    plt.title(f"{name}: miss rate vs block size (cache = 128 B)")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_dir / f"{name}_miss_vs_block.png", dpi=140)
    plt.close()


def locality_note(rows):
    direct = [r for r in rows if r["ways"] == 1 and r["block"] == 4]
    direct.sort(key=lambda r: r["size"])
    lines = []
    if len(direct) >= 2:
        drop = direct[0]["miss_rate"] - direct[-1]["miss_rate"]
        lines.append(
            f"Direct-mapped, 4-byte blocks: miss rate falls from "
            f"{direct[0]['miss_rate']*100:.1f}% at {direct[0]['size']} B to "
            f"{direct[-1]['miss_rate']*100:.1f}% at {direct[-1]['size']} B "
            f"(drop of {drop*100:.1f} points). The same instructions and sprite "
            f"bytes are used again and again, so a larger cache keeps them (temporal locality)."
        )
    b2 = next(r for r in rows if r["size"] == 64 and r["block"] == 2 and r["ways"] == 1)
    b16 = next(r for r in rows if r["size"] == 64 and r["block"] == 16 and r["ways"] == 1)
    lines.append(
        f"At 64 B, direct-mapped, block 2 misses {b2['miss_rate']*100:.1f}% of the time and "
        f"block 16 misses {b16['miss_rate']*100:.1f}%. "
        + (
            "Bigger blocks help: CHIP-8 instructions are 2 bytes and the PC stays even, "
            "so the next bytes of the loop sit in the same block (spatial locality)."
            if b16["miss_rate"] <= b2["miss_rate"]
            else "Bigger blocks do not help here: a 16-byte block pulls in bytes this game "
            "does not use before they are evicted."
        )
    )
    a1 = next(r for r in rows if r["size"] == 32 and r["block"] == 4 and r["ways"] == 1)
    a4 = next((r for r in rows if r["size"] == 32 and r["block"] == 4 and r["ways"] == 4), None)
    if a4:
        diff = a1["miss_rate"] - a4["miss_rate"]
        if diff > 0.005:
            why = "The extra ways remove conflict misses: different addresses that land in the same set no longer kick each other out."
        elif diff < -0.005:
            why = "4-way is worse here because that cache is split into fewer sets, so more addresses compete for the same set."
        else:
            why = "Associativity barely changes the result, so conflicts are not the main misses at this size."
        lines.append(
            f"At 32 B and 4-byte blocks, direct-mapped miss rate is {a1['miss_rate']*100:.1f}% "
            f"and 4-way is {a4['miss_rate']*100:.1f}%. " + why
        )
    return " ".join(lines)


def game_section(name, summary, rows):
    ic = summary["ic"] or 1
    lines = [
        f"## {name}",
        "",
        f"Frames recorded: {summary['frames']} (7200 frames is 2 minutes at 60 Hz).",
        "",
        "Instruction mix",
        f"- arithmetic/logic: {summary['arithmetic']} ({100*summary['arithmetic']/ic:.1f}%)",
        f"- data transfer (memory and sprite reads): {summary['data']} ({100*summary['data']/ic:.1f}%)",
        f"- control (jumps, calls, skips): {summary['control']} ({100*summary['control']/ic:.1f}%)",
        f"- IC = {summary['ic']}",
        "",
        "Multi-cycle CPU (assignment costs, 1 MHz)",
        "- arithmetic/logic = 1 cycle",
        "- jumps and skips = 2",
        "- call and return = 3",
        "- FX33/FX55/FX65 = 1 + 1 per byte",
        "- DXYN = 1 + 2 per row",
        f"- total cycles = {summary['cycles']}",
        f"- CPI = total cycles / IC = {summary['cpi']:.3f}",
        f"- CPU time = IC x CPI x 1 us = {summary['cpu_time_s']*1000:.3f} ms",
        "",
        "5-stage pipeline with forwarding",
        "- ideal throughput is 1 instruction per cycle",
        "- 2 extra cycles for every taken jump or taken skip",
        "- calls and returns are NOT included in that penalty (the sheet names jumps and skips)",
        "- 1 stall when this instruction reads a V register or I written by the instruction just before it",
        f"- taken jumps = {summary['taken_jumps']}, taken skips = {summary['taken_skips']}",
        f"- calls = {summary['calls']}, returns = {summary['returns']}",
        f"- load-use stalls = {summary['stalls']}",
        f"- pipeline cycles = IC + 2*(taken jumps + taken skips) + stalls = {summary['pipeline_cycles']}",
        f"- pipeline CPI = {summary['pipeline_cpi']:.3f}",
        f"- pipeline CPU time = {summary['pipeline_cpu_time_s']*1000:.3f} ms",
        "",
        f"Cache (hit time 1, miss penalty {MISS_PENALTY}). AMAT = 1 + miss rate x {MISS_PENALTY}.",
        "size  block  ways  miss%   AMAT",
    ]
    for row in rows:
        if row["block"] != 4:
            continue
        lines.append(
            f"{row['size']:4d}  {row['block']:5d}  {row['ways']:4d}  "
            f"{row['miss_rate']*100:6.2f}  {row['amat']:6.2f}"
        )
    lines.append("")
    lines.append(locality_note(rows))
    lines.append("")
    return "\n".join(lines)


def main():
    prefixes = sys.argv[1:]
    if not prefixes:
        print("usage: python src/cache_report.py results/pong results/brix results/breakout")
        return
    chunks = []
    out_dir = Path("results")
    for prefix in prefixes:
        summary, addrs = load(prefix)
        name = Path(prefix).name
        rows = sweep(addrs)
        out_dir = Path(prefix).parent
        write_plots(name, rows, out_dir)
        chunks.append(game_section(name, summary, rows))
        print(f"{name}: {len(addrs)} addresses, wrote plots")
    report = out_dir / "week3_numbers.txt"
    report.write_text("\n".join(chunks))
    print("wrote", report)


if __name__ == "__main__":
    main()