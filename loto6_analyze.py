#!/usr/bin/env python3
"""Loto 6 analysis / candidate generator (standard library only).

Usage:
  python3 loto6_analyze.py report              # stats + trends of latest draws
  python3 loto6_analyze.py predict [-n 5]      # generate candidate sets
  python3 loto6_analyze.py backtest [-k 300]   # test strategy vs pure random
"""
import json, random, argparse, statistics as st
from collections import Counter
from pathlib import Path

DATA = Path(__file__).with_name("loto6.json")
N, PICK = 43, 6


def load():
    d = json.loads(DATA.read_text())
    d.sort(key=lambda r: r["draw"])  # oldest -> newest
    return d


def pct(vals, p):
    s = sorted(vals)
    return s[min(len(s) - 1, int(p * len(s)))]


def slope(ys):
    """Least-squares slope of a series."""
    n = len(ys)
    xm, ym = (n - 1) / 2, sum(ys) / n
    den = sum((i - xm) ** 2 for i in range(n)) or 1
    return sum((i - xm) * (y - ym) for i, y in enumerate(ys)) / den


def group_sig(nums):
    return tuple(sum(1 for x in nums if lo <= x <= lo + 9) for lo in (1, 11, 21, 31))


def profile(hist):
    """Historical 'shape' limits learned from past draws only."""
    sums = [sum(r["numbers"]) for r in hist]
    odd = Counter(sum(x % 2 for x in r["numbers"]) for r in hist)
    grp = Counter(group_sig(r["numbers"]) for r in hist)
    return {
        "sum_lo": pct(sums, .10), "sum_hi": pct(sums, .90),
        "sum_mean": st.mean(sums),
        "odd_ok": {k for k, v in odd.items() if v / len(hist) >= .08},
        "grp_ok": {k for k, v in grp.items() if v / len(hist) >= .01},
    }


def weights(hist, window=50):
    """Number weight = recent frequency + overdue (gap) bonus + position-trend nudge."""
    recent = hist[-window:]
    freq = Counter(x for r in recent for x in r["numbers"])
    last_seen = {}
    for i, r in enumerate(hist):
        for x in r["numbers"]:
            last_seen[x] = i
    w = {}
    for x in range(1, N + 1):
        gap = len(hist) - 1 - last_seen.get(x, 0)
        w[x] = 1 + freq[x] / (window * PICK / N) + min(gap, 30) / 30
    return w


def make_set(hist, prof, w, rng, tries=5000):
    nums_pool = list(range(1, N + 1))
    wl = [w[x] for x in nums_pool]
    for _ in range(tries):
        s = set()
        while len(s) < PICK:
            s.add(rng.choices(nums_pool, wl)[0])
        s = sorted(s)
        if not prof["sum_lo"] <= sum(s) <= prof["sum_hi"]:
            continue
        if sum(x % 2 for x in s) not in prof["odd_ok"]:
            continue
        if group_sig(s) not in prof["grp_ok"]:
            continue
        return s
    return sorted(rng.sample(nums_pool, PICK))


def report(d, window=20):
    recent = d[-window:]
    print(f"Draws: {len(d)}  ({d[0]['draw']}..{d[-1]['draw']})   window={window}\n")
    print("Ball position trend (sorted ball 1..6, last %d draws):" % window)
    for b in range(PICK):
        ys = [r["numbers"][b] for r in recent]
        sl = slope(ys)
        tag = "UP" if sl > .15 else "DOWN" if sl < -.15 else "flat"
        print(f"  Ball {b+1}: last={ys[-1]:>2} avg={st.mean(ys):5.1f} slope={sl:+.2f} {tag}")
    sums = [r["sum"] for r in d]
    rs = [r["sum"] for r in recent]
    print(f"\nSum: all-time mean {st.mean(sums):.1f} (10-90%: {pct(sums,.1)}-{pct(sums,.9)})"
          f" | recent mean {st.mean(rs):.1f} slope {slope(rs):+.2f} | last {rs[-1]}")
    print(f"Avg of last draw: {d[-1]['average']}")
    g = Counter(group_sig(r["numbers"]) for r in d)
    print("\nMost common group shapes (1-10 / 11-20 / 21-30 / 31-40):")
    for k, v in g.most_common(5):
        print(f"  {k}: {v/len(d):.1%}")
    oe = Counter(r["odd_even"] for r in d)
    print("Odd/Even:", ", ".join(f"{k} {v/len(d):.0%}" for k, v in oe.most_common(4)))
    w = weights(d)
    print("\nHot (recent freq+gap weight):", sorted(w, key=w.get, reverse=True)[:8])
    print("Cold:", sorted(w, key=w.get)[:8])


def predict(d, n, seed=None):
    rng = random.Random(seed)
    prof, w = profile(d), weights(d)
    print(f"Filter: sum {prof['sum_lo']}-{prof['sum_hi']}, odd counts {sorted(prof['odd_ok'])}")
    for i in range(n):
        s = make_set(d, prof, w, rng)
        print(f"  {i+1}. {s}  sum={sum(s)} avg={sum(s)/6:.1f} groups={group_sig(s)}")


def backtest(d, k, per=5, seed=1):
    rng = random.Random(seed)
    start = max(300, len(d) - k)
    m_strat, m_rand, hits3_s, hits3_r = 0, 0, 0, 0
    total = 0
    for i in range(start, len(d)):
        hist, truth = d[:i], set(d[i]["numbers"])
        prof, w = profile(hist), weights(hist)
        for _ in range(per):
            a = len(truth & set(make_set(hist, prof, w, rng)))
            b = len(truth & set(rng.sample(range(1, N + 1), PICK)))
            m_strat += a; m_rand += b
            hits3_s += a >= 3; hits3_r += b >= 3
            total += 1
    print(f"Backtest over {len(d)-start} draws x {per} sets = {total} tickets")
    print(f"  Strategy: avg matches {m_strat/total:.3f}, >=3 matches {hits3_s/total:.2%}")
    print(f"  Random  : avg matches {m_rand/total:.3f}, >=3 matches {hits3_r/total:.2%}")
    print(f"  Theoretical random avg = {PICK*PICK/N:.3f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["report", "predict", "backtest"])
    ap.add_argument("-n", type=int, default=5)
    ap.add_argument("-k", type=int, default=300)
    ap.add_argument("-w", type=int, default=20)
    ap.add_argument("--seed", type=int)
    a = ap.parse_args()
    data = load()
    if a.cmd == "report": report(data, a.w)
    elif a.cmd == "predict": predict(data, a.n, a.seed)
    else: backtest(data, a.k)
