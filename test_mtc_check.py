"""Tests for mtc_check. Run:  python -m pytest   or   python test_mtc_check.py"""
import mtc_check as m


def test_check_value():
    assert m.check_value(0.02, None, 0.03) == "PASS"
    assert m.check_value(0.036, None, 0.03) == "FAIL"
    assert m.check_value(15.9, 16.0, 18.0) == "FAIL"
    assert m.check_value(None, 16.0, 18.0) == "MISSING"
    assert m.check_value(170, 170, None) == "PASS"      # exactly on the limit passes


def test_sample_files():
    limits = m.load_limits("sample_limits.csv")
    res = {r["heat"]: r for r in m.check(m.load_certificate("sample_certificate.csv"), limits)}
    assert res["DEMO-H001"]["overall"] == "PASS"
    assert res["DEMO-H002"]["overall"] == "PASS"
    assert res["DEMO-H003"]["overall"] == "FAIL"                    # C 0.036 over example max 0.030
    assert res["DEMO-H003"]["results"]["C"][1] == "FAIL"
    assert res["DEMO-H004"]["results"]["Si"][1] == "MISSING"
    assert res["DEMO-H004"]["results"]["Mo"][1] == "FAIL"           # 1.95 under example min 2.00
    assert res["DEMO-H004"]["overall"] == "FAIL"


def test_html_report():
    limits = m.load_limits("sample_limits.csv")
    page = m.to_html(m.check(m.load_certificate("sample_certificate.csv"), limits), limits)
    assert "<table>" in page and "DEMO-H003" in page and "FAIL" in page


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
