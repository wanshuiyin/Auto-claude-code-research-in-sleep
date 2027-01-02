"""Tests for tools/evidence_check.py — deterministic evidence pre-check."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import evidence_check as ec  # noqa: E402


def _write(d, rel, text):
    p = Path(d) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def test_verified_string_value():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "results/eval.md", "Our method reaches SOTA on COCO with a 4-point gain.")
        assert ec.check_claim("4-point gain", "results/eval.md", d)["status"] == "verified"
        assert ec.check_claim("SOTA on COCO", "results/eval.md", d)["status"] == "verified"


def test_numeric_equality_matches_trailing_zeros():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "r.json", '{"mAP": 73.20, "acc": "0.912%"}')
        assert ec.check_claim("73.2", "r.json", d)["status"] == "verified"     # 73.2 == 73.20
        assert ec.check_claim("0.912%", "r.json", d)["status"] == "verified"


def test_bare_number_does_not_false_match_a_different_number():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "r.txt", "baseline accuracy was 73.5 percent")
        # "73" must NOT be reported verified by substring of "73.5".
        assert ec.check_claim("73", "r.txt", d)["status"] == "value_not_found"
        # but the real number is found.
        assert ec.check_claim("73.5", "r.txt", d)["status"] == "verified"


def test_path_missing():
    with tempfile.TemporaryDirectory() as d:
        assert ec.check_claim("73.2", "results/nope.json", d)["status"] == "path_missing"


def test_value_not_found():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "r.txt", "the accuracy was 50.0")
        assert ec.check_claim("99.9", "r.txt", d)["status"] == "value_not_found"


def test_glob_source():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "results/seed1/metrics.json", '{"f1": 0.88}')
        _write(d, "results/seed2/metrics.json", '{"f1": 0.91}')
        assert ec.check_claim("0.91", "results/*/metrics.json", d)["status"] == "verified"
        assert ec.check_claim("0.77", "results/*/metrics.json", d)["status"] == "value_not_found"


def test_batch_summary_and_unparseable():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "r.json", '{"x": 12.5}')
        out = ec.check_batch([
            {"id": "c1", "value": "12.5", "source": "r.json"},   # verified
            {"id": "c2", "value": "99",   "source": "r.json"},   # value_not_found
            {"id": "c3", "value": "1",    "source": "gone.json"},# path_missing
            {"id": "c4"},                                        # unparseable
        ], d)
        statuses = {r["id"]: r["status"] for r in out["results"]}
        assert statuses == {"c1": "verified", "c2": "value_not_found",
                            "c3": "path_missing", "c4": "unparseable"}
        assert out["summary"]["verified"] == 1


def test_verified_means_exists_not_correct():
    """A verified result asserts the evidence EXISTS, never that the claim holds."""
    with tempfile.TemporaryDirectory() as d:
        _write(d, "r.txt", "random_seed = 42")
        # 42 exists in the file, so it 'verifies' — but whether 42 SUPPORTS any
        # claim is the jury's call, not this gate's. The status is about existence.
        assert ec.check_claim("42", "r.txt", d)["status"] == "verified"


def test_no_false_verified_adversarial():
    """Every fabricated value codex flagged must NOT be 'verified'; real ones still must."""
    cases = [
        # (value, file_text, must_verify)
        ("1",                 "decay = 1e-5",              False),  # 1e-5 is one token, no spurious "1"
        ("-5",                "lr range 1-5 and 1e-5",     False),  # no spurious negative token
        ("1e-5",              "value 11e-5 here",          False),  # not a substring of 11e-5
        ("5%",                "seed = 5",                  False),  # percent must match percent
        ("50",                "we use resnet50",           False),  # not embedded in a word
        ("5",                 "abc5def token",             False),  # not embedded in a word
        ("1.0000000001",      "x = 1.0000000002",          False),  # exact decimal, no float epsilon
        ("10000000000000001", "n=10000000000000000",       False),  # big-int exactness
        ("1",                 "n = 1,000",                 False),  # thousands grouping not split
        ("0",                 "n = 1,000",                 False),
        ("234.5",             "loss = 1,234.5",            False),  # grouped number whole-token
        ("1",                 "count 1 000 items",         False),  # space grouping not split
        (".5",                "acc = 10.5",                False),  # leading-decimal not substring
        ("1.",                "x = 11.",                   False),  # trailing-decimal not substring
        ("1",                 "ratio 1/2",                 False),  # fraction not split
        ("2",                 "ratio 1/2",                 False),
        ("2026",              "run date 2026-05-30",       False),  # date components not split
        ("5",                 "run date 2026-05-30",       False),
        ("30",                "run date 2026-05-30",       False),
        ("12",                "at 12:30 utc",              False),  # time not split
        ("1.2",               "version 1.2.3",             False),  # version not split
        ("1",                 "euro 1.000,5 eur",          False),  # locale decimal not split
        ("73.2",              '{"mAP": 73.20}',            True),   # trailing-zero equality
        ("1e-5",              "decay = 1e-5",              True),   # sci-notation equality
        ("5%",                "dropout = 5%",              True),   # percent matches percent
        ("0",                 "bias = 0",                  True),   # zero is a real value
        ("1,000",             "n = 1,000",                 True),   # grouped value ≡ grouped token
        ("1000",              "n = 1,000",                 True),   # 1000 ≡ 1,000 (numeric equality)
        (".5",                "acc = 0.5",                 True),   # .5 ≡ 0.5
        # normal-sentence positives (must NOT be over-rejected by the boundaries):
        ("73.2",              "mAP: 73.2 on the test set", True),   # colon-space before is fine
        ("0.91",              "f1 = 0.91, acc = 0.93",     True),   # trailing comma-space is sentence
        ("100",               "(100 epochs)",              True),   # parens are a good boundary
    ]
    with tempfile.TemporaryDirectory() as d:
        for value, text, want in cases:
            _write(d, "f.txt", text)
            got = ec.check_claim(value, "f.txt", d)["status"] == "verified"
            assert got == want, f"{value!r} vs {text!r}: verified={got}, want {want}"


def test_no_false_verified_unicode_delimiters():
    """Unicode minus/dash/fullwidth/space constructs must NOT yield a false verified."""
    cases = [
        ("5.2", "loss −5.2 here",   False),  # U+2212 MINUS, not [+-] sign
        ("5",   "delta −5",          False),
        ("20",  "range 10–20 ok",   False),  # U+2013 EN DASH
        ("20",  "range 10—20 ok",   False),  # U+2014 EM DASH
        ("1",   "n 1 234.5 x",      False),  # U+2009 THIN SPACE grouping
        ("234.5", "n 1 234.5 x",    False),
        ("1",   "id 1，000 x",        False),  # U+FF0C FULLWIDTH COMMA
        ("1",   "t 1：2 x",           False),  # U+FF1A FULLWIDTH COLON
        ("2",   "t 1／2 x",           False),  # U+FF0F FULLWIDTH SLASH
        ("1",   "n 1 000 x",         False),  # U+00A0 NBSP grouping
    ]
    with tempfile.TemporaryDirectory() as d:
        for value, text, want in cases:
            _write(d, "f.txt", text)
            got = ec.check_claim(value, "f.txt", d)["status"] == "verified"
            assert got == want, f"{value!r} vs {text!r}: verified={got}, want {want}"


def test_no_false_verified_multiwhitespace_grouping():
    """Whitespace grouping with 1+ whitespace of any kind must fail closed."""
    cases = [
        ("1",   "n 1 234 x",     False),  # single space
        ("234", "n 1 234 x",     False),
        ("1",   "n 1  234 x",    False),  # two spaces
        ("234", "n 1  234 x",    False),
        ("1",   "n 1 \t 234 x",  False),  # mixed run (space tab space)
        ("1",   "n 1\n234 x",    False),  # newline
        # not grouping (not exactly 3 digits) → the standalone number still verifies:
        ("2345", "n 1  2345 x",  True),
        ("1",   "got 1 and 50",  True),   # plain separate numbers, not grouping
    ]
    with tempfile.TemporaryDirectory() as d:
        for value, text, want in cases:
            _write(d, "f.txt", text)
            got = ec.check_claim(value, "f.txt", d)["status"] == "verified"
            assert got == want, f"{value!r} vs {text!r}: verified={got}, want {want}"


def test_value_zero_checkable_in_batch():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "r.json", '{"bias": 0}')
        out = ec.check_batch([{"id": "c", "value": 0, "source": "r.json"},
                              {"id": "e", "value": "", "source": "r.json"}], d)
        st = {r["id"]: r["status"] for r in out["results"]}
        assert st["c"] == "verified"      # 0 must not be 'unparseable'
        assert st["e"] == "unparseable"   # empty string is unparseable


def test_batch_cli_preserves_decimal_literals_before_matching():
    import json
    import subprocess

    with tempfile.TemporaryDirectory() as d:
        _write(d, "rounded.txt", "1.0  0  9007199254740992")
        _write(d, "precise.txt", "1.0000000000000001  1e-400  9007199254740993")
        # Build the JSON text directly so Python floats cannot round the fixture.
        rows = [
            '{"value": %s, "source": "%s.txt", "weight": 0.5}' % (literal, source)
            for source in ("rounded", "precise")
            for literal in ("1.0000000000000001", "1e-400", "9007199254740993.0")
        ]
        _write(d, "claims.json", "[" + ",".join(rows) + "]")
        run = subprocess.run(
            [sys.executable, ec.__file__, d, "--batch", str(Path(d) / "claims.json")],
            capture_output=True, text=True,
        )
        results = json.loads(run.stdout)["results"]
        assert [r["status"] for r in results] == ["value_not_found"] * 3 + ["verified"] * 3
        assert all(r["weight"] == 0.5 for r in results)
        assert run.returncode == 1


def test_percent_units_survive_horizontal_spacing():
    with tempfile.TemporaryDirectory() as d:
        for sep in ("", " ", "\t", "\u2009", "\u00a0", "\u202f"):
            _write(d, "r.txt", f"accuracy = 73.20{sep}%")
            assert ec.check_claim("73.2", "r.txt", d)["status"] == "value_not_found"
            assert ec.check_claim("73.2%", "r.txt", d)["status"] == "verified"
        _write(d, "r.txt", "accuracy = 73.2 %ile")
        assert ec.check_claim("73.2", "r.txt", d)["status"] == "value_not_found"
        assert ec.check_claim("73.2%", "r.txt", d)["status"] == "value_not_found"
        _write(d, "r.txt", "accuracy = 73.2\n% change in next metric")
        assert ec.check_claim("73.2", "r.txt", d)["status"] == "verified"
        assert ec.check_claim("73.2%", "r.txt", d)["status"] == "value_not_found"


def test_grouped_numbers_do_not_expose_exponents_or_trailing_decimal_tails():
    with tempfile.TemporaryDirectory() as d:
        for text, tail in (("1 234.", "234"), ("1 234e-3", ".234"), ("1\u2009234.5E+2", "23450")):
            _write(d, "r.txt", text)
            assert ec.check_claim(tail, "r.txt", d)["status"] == "value_not_found"
            _write(d, "r.txt", text[2:])
            assert ec.check_claim(tail, "r.txt", d)["status"] == "verified"


def test_compact_json_and_array_structural_matching():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "compact.json", '{"accuracy":0.8473,"flag":true}')
        assert ec.check_claim("0.8473", "compact.json", d)["status"] == "verified"
        assert ec.check_claim("84.73%", "compact.json", d)["status"] == "value_not_found"
        assert ec.check_claim("1", "compact.json", d)["status"] == "value_not_found"

        _write(d, "arr.json", "[1,234]")
        assert ec.check_claim("1234", "arr.json", d)["status"] == "value_not_found"
        assert ec.check_claim("1", "arr.json", d)["status"] == "verified"
        assert ec.check_claim("234", "arr.json", d)["status"] == "verified"

        _write(d, "time.txt", "run started at 12:30")
        assert ec.check_claim("30", "time.txt", d)["status"] == "value_not_found"


def test_csv_spaces_before_quoted_groups():
    with tempfile.TemporaryDirectory() as d:
        for gap in (" ", "   ", ""):
            _write(d, "r.csv", f'x,{gap}"27,418,905"\ny,{gap}"70,526,333"')
            assert ec.check_claim("418", "r.csv", d)["status"] == "value_not_found", gap
            assert ec.check_claim("27418905", "r.csv", d)["status"] == "verified", gap


def test_csv_spaces_before_quoted_notes():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "r.csv", 'x, "notes,46,other"')
        assert ec.check_claim("46", "r.csv", d)["status"] == "value_not_found"
        _write(d, "r.csv", 'x, , "a ""quote"",\nnext", "82 %",')
        assert ec.check_claim("82%", "r.csv", d)["status"] == "verified"
        assert ec.check_claim("82", "r.csv", d)["status"] == "value_not_found"


def test_csv_incomplete_spaced_quote():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "r.csv", 'a,b,c\nx, "incomplete,46')
        assert ec.check_claim("46", "r.csv", d)["status"] == "value_not_found"


def test_csv_ambiguous_quotes_fail_closed():
    with tempfile.TemporaryDirectory() as d:
        for gap in ("\t", " \t ", "\u00a0", "stray"):
            _write(d, "a.csv", f'13,a,b,c\nx,{gap}"notes,46,other"')
            for value in ("13", "46"):
                assert ec.check_claim(value, "a.csv", d)["status"] == "value_not_found", (gap, value)
            _write(d, "b.csv", "x,46")
            result = ec.check_claim("46", "*.csv", d)
            assert result["status"] == "verified" and Path(result["source"]).name == "b.csv", gap


def test_csv_numeric_cells_match_exactly():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "data.CSV", "variant,quality,cost\norchid,0.713625,48\n")
        for value in ("0.713625", "7.13625e-1", "48"):
            assert ec.check_claim(value, "data.CSV", d)["status"] == "verified", value
        assert ec.check_claim("0.71362500000000001", "data.CSV", d)["status"] == "value_not_found"
        assert ec.check_claim("orchid,0.713625,48", "data.CSV", d)["status"] == "verified"


def test_csv_adjacent_columns_are_not_grouped_numbers():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "pair.csv", "series,index\n27,418\n")
        for value in ("27418", "27,418"):
            assert ec.check_claim(value, "pair.csv", d)["status"] == "value_not_found", value
        for value in ("27", "418"):
            assert ec.check_claim(value, "pair.csv", d)["status"] == "verified", value
        _write(d, "pair.txt", "27,418")
        assert ec.check_claim("27418", "pair.txt", d)["status"] == "verified"


def test_csv_quoted_fields_and_newlines():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "quoted.csv"
        path.write_bytes(b'\xef\xbb\xbf"27,418","a ""quote"",\r\nmore",\r\n\r\n9,ok,13\r\n')
        for value in ("27418", "9", "13"):
            assert ec.check_claim(value, path.name, d)["status"] == "verified", value
        assert ec.check_claim("418", path.name, d)["status"] == "value_not_found"


def test_csv_decimal_forms_and_units():
    with tempfile.TemporaryDirectory() as d:
        for cell, value in ((".75", "75e-2"), ("57.", "57"), ("+0.8", ".8"),
                            ("-7e-3", "-0.007"), ('"2,345.60"', "2345.6")):
            _write(d, "r.csv", f"x,{cell}")
            assert ec.check_claim(value, "r.csv", d)["status"] == "verified", cell
            assert ec.check_claim(value + "%", "r.csv", d)["status"] == "value_not_found", cell


def test_csv_percent_units_and_compound_cells():
    with tempfile.TemporaryDirectory() as d:
        for sep in ("", " ", "\t", "\u2009", "\u00a0", "\u202f"):
            _write(d, "r.csv", f"x,82{sep}%,y")
            assert ec.check_claim("82%", "r.csv", d)["status"] == "verified", sep
            for value in ("82", "0.82"):
                assert ec.check_claim(value, "r.csv", d)["status"] == "value_not_found", (sep, value)
        for cell, value in (("82%ile", "82%"), ("82\n%", "82%"), ("score = 46", "46"),
                            ("46 ms", "46"), ("12:45", "45"), ("v2.3.4", "2.3"),
                            ("2 456e-2", "4.56"), ("27,41", "2741")):
            _write(d, "r.csv", f'"{cell}"')
            assert ec.check_claim(value, "r.csv", d)["status"] == "value_not_found", (cell, value)


def test_csv_invalid_file_cannot_verify_an_early_match():
    with tempfile.TemporaryDirectory() as d:
        for tail in ('"unfinished', '"bad"x,3', 'extra,3,4', 'bad,\ufffd'):
            _write(d, "r.csv", "46,ok\n" + tail)
            assert ec.check_claim("46", "r.csv", d)["status"] == "value_not_found", tail


def test_csv_glob_dispatches_per_file():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "a.csv", "27,418")
        _write(d, "b.csv", '36,ok\n"unfinished')
        _write(d, "c.json", '{"key":27418}')
        _write(d, "d.csv", "x,36")
        for value, expected in (("418", "a.csv"), ("27418", "c.json"), ("36", "d.csv")):
            result = ec.check_claim(value, "*", d)
            assert result["status"] == "verified" and Path(result["source"]).name == expected, (value, result)


def test_csv_batch_and_cli_contract():
    import json
    import subprocess

    with tempfile.TemporaryDirectory() as d:
        def run(*args):
            proc = subprocess.run([sys.executable, ec.__file__, d, *args],
                                  capture_output=True, text=True)
            return proc.returncode, json.loads(proc.stdout)

        _write(d, "r.csv", "27,418\nx,1e-400\nx,0.46000000000000001")
        for value, code in (("418", 0), ("27418", 1)):
            assert run("--source", "r.csv", "--value", value)[0] == code, value
        batch = _write(d, "batch.json", "[" + ",".join(
            '{"source":"r.csv","id":%d,"value":%s}' % (i, v)
            for i, v in enumerate(("1e-400", "0.46000000000000001", "0", "0.46", "null"))
        ) + "]")
        code, out = run("--batch", str(batch))
        assert code == 1
        assert [r["id"] for r in out["results"]] == list(range(5))
        expected = ["verified"] * 2 + ["value_not_found"] * 2 + ["unparseable"]
        assert [r["status"] for r in out["results"]] == expected
        assert out["summary"] == {"verified": 2, "value_not_found": 2, "unparseable": 1}

        _write(d, "zero.csv", "x,0")
        batch = _write(d, "batch.json", '[{"source":"zero.csv","value":0},{}]')
        code, out = run("--batch", str(batch))
        assert code == 0 and out["summary"] == {"verified": 1, "unparseable": 1}
        batch = _write(d, "batch.json", '[{"source":"missing.csv","value":0}]')
        code, out = run("--batch", str(batch))
        assert code == 1 and out["summary"] == {"path_missing": 1}


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = failed = 0
    for t in tests:
        try:
            t(); print(f"  PASS {t.__name__}"); passed += 1
        except Exception as e:  # noqa: BLE001
            print(f"  FAIL {t.__name__}: {e}"); failed += 1
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
