"""
mtc_check - check Mill Test Certificate values against specification limits.

Reads two CSV files:
  certificate CSV : one row per heat, one column per property (C, Mn, ..., YS_MPa ...)
  limits CSV      : property, min, max   (leave min or max empty if there is none)

and reports PASS / FAIL / MISSING for every value, on screen and as an HTML report.

    python mtc_check.py sample_certificate.csv sample_limits.csv --html report.html

The sample limits are typical example values for a 316L-type stainless steel,
for demonstration only. Always use the limits from your own product standard
or purchase specification.

Author: Manuar Hosen Khan - https://manuarhosen.com - MIT licence
"""
import argparse
import csv
import html
import sys


def _num(text):
    text = (text or "").strip()
    return float(text) if text else None


def load_limits(path):
    limits = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            prop = (row.get("property") or "").strip()
            if prop:
                limits[prop] = (_num(row.get("min")), _num(row.get("max")))
    return limits


def load_certificate(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def check_value(value, lo, hi):
    """Return 'PASS', 'FAIL' or 'MISSING' for one value."""
    if value is None:
        return "MISSING"
    if lo is not None and value < lo:
        return "FAIL"
    if hi is not None and value > hi:
        return "FAIL"
    return "PASS"


def check(cert_rows, limits):
    """Return a list of results: dict(heat, results={prop: (value, status)}, overall)."""
    out = []
    for row in cert_rows:
        heat = (row.get("heat") or "").strip()
        res = {}
        for prop, (lo, hi) in limits.items():
            try:
                v = _num(row.get(prop))
            except ValueError:
                v = None
            res[prop] = (v, check_value(v, lo, hi))
        statuses = {s for _, s in res.values()}
        overall = "FAIL" if "FAIL" in statuses else ("CHECK" if "MISSING" in statuses else "PASS")
        out.append({"heat": heat, "results": res, "overall": overall})
    return out


def limit_text(lo, hi):
    if lo is not None and hi is not None:
        return f"{lo:g} - {hi:g}"
    if lo is not None:
        return f"min {lo:g}"
    if hi is not None:
        return f"max {hi:g}"
    return "-"


def to_html(results, limits):
    colour = {"PASS": "#e3f4e8", "FAIL": "#fde2e1", "MISSING": "#fff4cc"}
    head = "".join(f"<th>{html.escape(p)}<br><small>{html.escape(limit_text(*limits[p]))}</small></th>" for p in limits)
    body = []
    for r in results:
        cells = []
        for p in limits:
            v, s = r["results"][p]
            shown = "" if v is None else f"{v:g}"
            cells.append(f'<td style="background:{colour[s]}" title="{s}">{shown or "missing"}</td>')
        ov = {"PASS": "#1e7a3c", "FAIL": "#b91c1c", "CHECK": "#a16207"}[r["overall"]]
        body.append(f'<tr><th>{html.escape(r["heat"])}</th>{"".join(cells)}<td style="color:{ov};font-weight:700">{r["overall"]}</td></tr>')
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>MTC check report</title>
<style>body{{font:14px Segoe UI,Arial,sans-serif;color:#13213b;margin:20px}}h1{{color:#0b2d5b;font-size:20px}}
table{{border-collapse:collapse}}th,td{{border:1px solid #dfe4ee;padding:6px 9px;text-align:center}}
thead th{{background:#0b2d5b;color:#fff}}small{{font-weight:400;opacity:.85}}p{{color:#5b6678}}</style></head><body>
<h1>MTC value check</h1><p>Green = within limits · Red = outside limits · Yellow = value missing on the certificate</p>
<table><thead><tr><th>Heat</th>{head}<th>Result</th></tr></thead><tbody>{"".join(body)}</tbody></table>
<p>Limits used are those in the limits file. The sample limits are typical example values for a 316L-type stainless steel, for demonstration only - always use the limits of your own product standard or purchase specification.</p></body></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check MTC values against limits")
    ap.add_argument("certificate", help="certificate CSV (heat + one column per property)")
    ap.add_argument("limits", help="limits CSV (property,min,max)")
    ap.add_argument("--html", help="write an HTML report to this file")
    a = ap.parse_args(argv)

    limits = load_limits(a.limits)
    results = check(load_certificate(a.certificate), limits)
    for r in results:
        problems = [f"{p}={'missing' if v is None else f'{v:g}'} ({s})" for p, (v, s) in r["results"].items() if s != "PASS"]
        print(f"{r['heat']:<12} {r['overall']:<6} {'; '.join(problems)}")
    if a.html:
        with open(a.html, "w", encoding="utf-8") as f:
            f.write(to_html(results, limits))
        print("report written:", a.html)
    return 1 if any(r["overall"] == "FAIL" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
