# MTC Value Checker

[![tests](https://github.com/manuarhosen/mtc-value-checker/actions/workflows/tests.yml/badge.svg)](https://github.com/manuarhosen/mtc-value-checker/actions/workflows/tests.yml) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

A small Python tool that checks **Mill Test Certificate (MTC)** values - chemistry and mechanical results - against the **limits of your specification**, and flags every value that is out of range or missing.

![Sample report](screenshot.png)

## How it works

1. Put the certificate values in a CSV - one row per heat. The first column is `heat`, then these 11 columns, with exactly these names: `C, Mn, P, S, Si, Cr, Ni, Mo, YS_MPa, UTS_MPa, EL_pct`. You can add more columns, for example `N`.
2. Put your limits in a second CSV: `property, min, max`. All 11 properties need a limit. Leave min or max empty when there is only one, but not both.
3. Run:

```bash
python mtc_check.py sample_certificate.csv sample_limits.csv --html report.html
```

```
DEMO-H001    PASS
DEMO-H002    PASS
DEMO-H003    FAIL   C=0.036 (FAIL)
DEMO-H004    FAIL   Si=missing (MISSING); Mo=1.95 (FAIL)
report written: report.html
```

The HTML report colours every cell: **green** within limits, **red** outside, **yellow** missing. The script exits with code 1 when any heat fails, so it can be used in a batch check.

## Important

- The sample certificate uses **made-up heats (DEMO-...)**.
- The sample limits are **typical example values for a 316L-type stainless steel, for demonstration only**. Always use the limits of **your own product standard or purchase specification** - a checker is only as good as the limits you give it.
- The tool reports; it never changes a value. Out-of-range results go to the Quality Manager, not into a correction.

Run the tests with `python test_mtc_check.py` (or `python -m pytest`). No packages needed - standard Python 3 only.

---
Made by **Manuar Hosen Khan** - QA/QC & QHSE Documentation · [manuarhosen.com](https://manuarhosen.com) · [LinkedIn](https://www.linkedin.com/in/manuarhosen) · MIT licence

### Validation rules
The supplied demonstration profile requires C, Mn, P, S, Si, Cr, Ni, Mo, YS_MPa, UTS_MPa and EL_pct. Adapt CHEMISTRY and MECHANICAL together with approved limits and units before using another specification. The program does no unit conversion or grade identification. Verify the correct bounds and units independently. Invalid or absent readings require review. Missing heat IDs, invalid limits and malformed files stop the run. Exit codes are 0 for all PASS, 1 for FAIL or CHECK and 2 for input errors. On errors disregard any previously generated report. Results are screening aids only.
