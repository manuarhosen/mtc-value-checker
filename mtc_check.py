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


import math
import re

# Explicit demo profile. Replace as a unit for a different approved specification.
CHEMISTRY = "C Mn P S Si Cr Ni Mo".split()
MECHANICAL = "YS_MPa UTS_MPa EL_pct".split()


def _num(value):
    text = "" if value is None else str(value).strip()
    if not text:
        return None
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?", text):
        raise ValueError("Invalid numeric field")
    number = float(text)
    if not math.isfinite(number) or number < 0:
        raise ValueError("Expected a finite nonnegative measurement")
    return number


def _rows(path, required):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, strict=True)
        fields = reader.fieldnames or []
        keys = {key.strip().casefold() for key in fields}
        if len(keys) != len(fields) or "" in keys or not set(required) <= set(fields):
            raise ValueError("Missing or duplicate column names")
        rows = list(reader)
        if not rows or any(None in row or None in row.values() for row in rows):
            raise ValueError("Empty file or inconsistent CSV row width")
        return rows


def validate(limits):
    missing = set(CHEMISTRY + MECHANICAL) - limits.keys()
    if missing:
        raise ValueError("Missing required limits for " + ", ".join(sorted(missing)))
    seen = set()
    for prop, (lo, hi) in limits.items():
        key = prop.strip().casefold()
        if not key or key in seen or key == 'heat':
            raise ValueError("Invalid or duplicate property")
        seen.add(key)
        if lo is None and hi is None or any(x is not None and (not math.isfinite(x) or x < 0) for x in (lo, hi)):
            raise ValueError("Invalid limits for " + prop)
        if lo is not None and hi is not None and lo > hi:
            raise ValueError("Reversed limits for " + prop)


def load_limits(path):
    limits = {}
    for row in _rows(path, ['property','min','max']):
        prop = row['property'].strip()
        if prop in limits:
            raise ValueError("Duplicate property " + prop)
        limits[prop] = _num(row['min']), _num(row['max'])
    validate(limits)
    return limits


def load_certificate(path):
    return _rows(path, ['heat'] + CHEMISTRY + MECHANICAL)


def check_value(value, lo, hi):
    if lo is None and hi is None or any(x is not None and not math.isfinite(x) for x in (lo,hi)):
        raise ValueError("Missing or invalid limits")
    if lo is not None and hi is not None and lo > hi:
        raise ValueError("Reversed limits")
    if value is None or not math.isfinite(value) or value < 0:
        return "MISSING"
    return "FAIL" if (lo is not None and value < lo or hi is not None and value > hi) else "PASS"


def check(cert_rows, limits):
    validate(limits)
    out = []
    for row in cert_rows:
        heat = (row.get("heat") or "").strip()
        if not heat or heat.casefold() in {"nan","n/a","none","null","-"}:
            raise ValueError("Missing heat identifier")
        res = {}
        for prop, (lo, hi) in limits.items():
            try:
                v = _num(row.get(prop))
            except ValueError:
                v = None
            res[prop] = (v, check_value(v, lo, hi))
        statuses = {s for _, s in res.values()}
        overall = "FAIL" if "FAIL" in statuses else ("CHECK" if "MISSING" in statuses else "PASS")
        out.append(dict(heat=heat, results=res, overall=overall))
    if not out:
        raise ValueError("Empty certificate")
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
<h1>MTC value check</h1><p>Green = within limits · Red = outside limits · Yellow = invalid or missing value on the certificate</p>
<table><thead><tr><th>Heat</th>{head}<th>Result</th></tr></thead><tbody>{"".join(body)}</tbody></table>
<p>Limits used are those in the limits file. The sample limits are typical example values for a 316L-type stainless steel, for demonstration only - always use the limits of your own product standard or purchase specification.</p></body></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check MTC values against limits")
    ap.add_argument("certificate", help="certificate CSV (heat + one column per property)")
    ap.add_argument("limits", help="limits CSV (property,min,max)")
    ap.add_argument("--html", help="write an HTML report to this file")
    a = ap.parse_args(argv)

    try:
        limits = load_limits(a.limits)
        results = check(load_certificate(a.certificate), limits)
    except (OSError, ValueError, csv.Error) as exc:
        ap.error(str(exc))
    for r in results:
        problems = [f"{p}={'missing' if v is None else f'{v:g}'} ({s})" for p, (v, s) in r["results"].items() if s != "PASS"]
        print(f"{r['heat']:<12} {r['overall']:<6} {'; '.join(problems)}")
    if a.html:
        with open(a.html, "w", encoding="utf-8") as f:
            f.write(to_html(results, limits))
        print("report written:", a.html)
    return 1 if any(r["overall"] != "PASS" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
