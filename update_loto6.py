#!/usr/bin/env python3
"""Download new Loto 6 draws from lottolyzer, update loto6.json and rebuild loto6.html.

  python3 update_loto6.py          # fetch only new draws (fast)
  python3 update_loto6.py --full   # re-download everything
"""
import json, re, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
JSON_F, TPL_F, HTML_F = HERE/"loto6.json", HERE/"loto6_template.html", HERE/"loto6.html"
URL = "https://en.lottolyzer.com/history/japan/lotto-6/page/{}/per-page/50/summary-view"


def fetch(p):
    req = urllib.request.Request(URL.format(p), headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")


def parse(h):
    out = []
    b = h[h.find("<tbody>"):h.find("</tbody>")]
    for t in re.findall(r"<tr[^>]*>(.*?)</tr>", b, re.S):
        c = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", t, re.S)]
        if len(c) < 14 or not c[0].isdigit():
            continue
        out.append({"draw": int(c[0]), "date": c[1],
                    "numbers": [int(x) for x in re.findall(r"\d+", c[2])],
                    "bonus": int(c[3]) if c[3].isdigit() else c[3],
                    "from_last": c[4], "sum": int(c[5]), "average": float(c[6]),
                    "low_high": c[7], "odd_even": c[8],
                    "range_1_10": int(c[9]), "range_11_20": int(c[10]), "range_21_30": int(c[11]),
                    "range_31_40": int(c[12]), "range_41_50": int(c[13])})
    return out


def main():
    full = "--full" in sys.argv
    known = {} if full or not JSON_F.exists() else {r["draw"]: r for r in json.loads(JSON_F.read_text())}
    before, p = len(known), 1
    while True:
        rows = parse(fetch(p))
        if not rows:
            break
        new = [r for r in rows if r["draw"] not in known]
        for r in rows:
            known[r["draw"]] = r
        print(f"page {p}: {len(rows)} rows, {len(new)} new")
        if not new and not full:
            break
        p += 1
        time.sleep(0.5)
    if not known:
        sys.exit("No data downloaded - site layout may have changed. Files left untouched.")
    data = sorted(known.values(), key=lambda r: -r["draw"])
    JSON_F.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    slim = [{k: r[k] for k in ("draw", "date", "numbers", "bonus")} for r in data]
    HTML_F.write_text(TPL_F.read_text().replace("__DATA__", json.dumps(slim, separators=(",", ":"))))
    print(f"Done: {len(data)} draws ({len(data)-before} added). Latest: draw {data[0]['draw']} on {data[0]['date']}.")


if __name__ == "__main__":
    main()
