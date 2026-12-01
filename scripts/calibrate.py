#!/usr/bin/env python3
"""Zelfkalibratie: wat werkt en wat niet, op basis van site/data/history.json.

Gebruik: python3 scripts/calibrate.py [--weeks N]
Toont per groep: aantal, raak%, verwachte kans, rendement. Groepen met minder dan
MIN_N afgeronde bets krijgen '(te weinig)': daar trek je nog geen conclusies uit.
"""
import argparse
import collections
import json
import os

MIN_N = 20
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def odds_bucket(o):
    for hi, lab in ((1.30, "<1,30"), (1.45, "1,30–1,44"), (1.60, "1,45–1,59"), (1.80, "1,60–1,79"), (3.0, "1,80–2,99")):
        if o < hi:
            return lab
    return "≥3,00"


def ev_bucket(ev):
    if ev is None:
        return "onbekend"
    return "ev ≥ −3%" if ev >= -0.03 else ("ev −3..−6%" if ev >= -0.06 else "ev < −6%")


def table(title, rows, keyf, stakef, oddsf, pf):
    d = collections.defaultdict(lambda: [0, 0, 0.0, 0.0, 0.0])
    for b in rows:
        k = keyf(b)
        s, o = stakef(b), oddsf(b)
        r = d[k]
        r[0] += 1
        r[1] += b["status"] == "won"
        r[2] += s
        r[3] += (s * (o - 1)) if b["status"] == "won" else -s
        r[4] += pf(b)
    print(f"\n{title}")
    for k in sorted(d, key=str):
        n, w, s, pnl, ps = d[k]
        flag = "" if n >= MIN_N else "  (te weinig)"
        print(f"  {str(k):<22} n={n:<4} raak={w / n:5.0%}  verwacht={ps / n:5.0%}  rendement={pnl / s:+6.1%}{flag}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", type=int, default=0, help="alleen de laatste N weken (0 = alles)")
    a = ap.parse_args()
    hist = json.load(open(os.path.join(ROOT, "site/data/history.json")))["bets"]
    done = [b for b in hist if b.get("status") in ("won", "lost")]
    picks = [b for b in done if b.get("claude_pick")]
    if a.weeks:
        wks = sorted({b["pick_week"] for b in picks})[-a.weeks:]
        picks = [b for b in picks if b["pick_week"] in wks]

    st = lambda b: b.get("pick_stake") or 10.0
    od = lambda b: b.get("pick_odds") or b["odds"]
    pp = lambda b: b.get("pick_p") or b.get("p") or 0
    one = lambda b: 1.0
    o1 = lambda b: b["odds"]
    p1 = lambda b: b.get("p") or 0

    print(f"Afgeronde bets: {len(done)} gevolgd, waarvan {len(picks)} keuzes van Claude.")
    table("Claude: per week", picks, lambda b: b["pick_week"], st, od, pp)
    table("Claude: eigen keuze of automatisch", picks,
          lambda b: "automatisch" if b.get("pick_auto") else ("combi" if b.get("type") == "combi" else "eigen keuze"), st, od, pp)
    table("Claude: per odds", [b for b in picks if b.get("type") != "combi"], lambda b: odds_bucket(od(b)), st, od, pp)

    singles = [b for b in done if b.get("type") != "combi" and b.get("odds")]
    fav = [b for b in singles if b["odds"] < 1.8]
    table("Alle gevolgde bets (vlak €1): per odds", singles, lambda b: odds_bucket(b["odds"]), one, o1, p1)
    table("Favorieten < 1,80: per value", fav, lambda b: ev_bucket(b.get("ev")), one, o1, p1)
    table("Favorieten < 1,80: thuis of uit", fav, lambda b: b.get("outcome"), one, o1, p1)
    table("Favorieten < 1,80: per competitie", fav, lambda b: b.get("league"), one, o1, p1)
    print(f"\nRegel: pas een kalibratieregel pas aan bij n ≥ {MIN_N} en een duidelijk verschil (> 8 procentpunt rendement).")


if __name__ == "__main__":
    main()
