"""Plain-assert tests for fanout.py. Offline only: --live is never used here."""
import contextlib
import io
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "research-coordinator-agent" / "scripts"))
import fanout  # noqa: E402


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = fanout.main(argv)
    return rc, out.getvalue()


def test_briefs_written_and_wide_question_flagged():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        q = tmp / "q.txt"
        q.write_text("# questions\nWhich file formats does the tide-table library read?\n"
                     "What is the licence of the library? And who maintains it?\n", encoding="utf-8")
        rc, out = run(["briefs", str(q), "--out", str(tmp / "b"), "--cap", "900"])
        assert rc == 0
        files = sorted((tmp / "b").glob("reader-*.txt"))
        assert len(files) == 2
        one = files[0].read_text(encoding="utf-8")
        assert "at most 900 characters" in one and "scratch/reader-01" in one
        assert "reader-02: not narrow" in out and "reader-01" not in out.split("brief(s)")[0]


def test_check_returns_cap_and_sources():
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        (d / "a.md").write_text("ANSWER:\nIt reads CSV and JSON.\nSOURCES:\n- https://example.org/docs/formats\n",
                                encoding="utf-8")
        (d / "b.md").write_text("ANSWER:\n" + "x" * 300 + "\nSOURCES:\n- https://example.org/x\n", encoding="utf-8")
        (d / "c.md").write_text("ANSWER:\nNo link here.\n", encoding="utf-8")
        rc, out = run(["check-returns", str(d), "--cap", "200"])
        assert rc == 1
        assert "ok    a.md" in out
        assert "over the 200 cap" in out and "no source link" in out


def test_normalise_escaped_and_footnotes():
    assert fanout.normalise("https\\://example.org/page") == "https://example.org/page"
    assert fanout.normalise("https://example.org/page[3]") == "https://example.org/page"
    assert fanout.normalise("https://example.org/page.") == "https://example.org/page"


def test_cite_check_offline():
    report = (
        "# Findings\n"
        "Tides peak twice a day (https://example.org/tides). Moon data from https\\://example.net/moon.\n"
        "A claim with no listed source https://example.com/orphan.\n\n"
        "## Works cited\n"
        "- https://example.org/tides\n- https://example.net/moon\n- https://example.net/moon\n"
        "- https://example.edu/never-used\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "r.md"
        p.write_text(report, encoding="utf-8")
        rc, out = run(["cite-check", str(p)])
        assert rc == 1
        assert "UNLISTED  https://example.com/orphan" in out
        assert "UNUSED    https://example.edu/never-used" in out
        assert "DUPLICATE https://example.net/moon" in out
        assert "links not fetched" in out
        p.write_text(report.replace("A claim with no listed source https://example.com/orphan.\n", ""), encoding="utf-8")
        rc, out = run(["cite-check", str(p)])
        assert rc == 0, out


def test_narrow_issues():
    assert fanout.narrow_issues("What port does it use?") == []
    assert fanout.narrow_issues("What port? What host?")
    assert fanout.narrow_issues(" ".join(["word"] * 40) + "?")


def test_merge_builds_ledger_with_fact_checker_columns():
    import csv
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        a = tmp / "answers"
        a.mkdir()
        (a / "reader-01.md").write_text(
            "ANSWER:\nLibrary A retries three times by default. It waits 2 seconds between tries.\n"
            "SOURCES:\n- https://docs.example/a/retries (retry defaults)\n", encoding="utf-8")
        (a / "reader-02.md").write_text(
            "ANSWER:\n- Library B has no retry (https://docs.example/b/http)\n- Library B is MIT licensed\n"
            "SOURCES:\n- https://docs.example/b/http\n- https://repo.example/b/LICENSE\n", encoding="utf-8")
        out = tmp / "ledger.csv"
        rc, _ = run(["merge", str(a), "--out", str(out)])
        assert rc == 0
        rows = list(csv.DictReader(out.open(encoding="utf-8")))
        assert list(rows[0].keys()) == fanout.LEDGER_COLUMNS
        assert [r["id"] for r in rows] == ["R01-01", "R01-02", "R02-01", "R02-02"]
        assert rows[0]["source"] == "https://docs.example/a/retries"
        assert rows[2]["claim"] == "Library B has no retry" and rows[2]["source"] == "https://docs.example/b/http"
        assert rows[3]["source"] == ""  # two sources listed, none inline: the coordinator fills it
        assert all(r["status"] == "" for r in rows) and all(r["note"] == "" for r in rows)


def test_address_with_brackets_and_footnote_is_whole():
    assert fanout.urls("See https://en.example.org/wiki/Tide_(sea). (https://a.example/x) [t](https://a.example/z_(y)) https://a.example/page[3]") == [
        "https://en.example.org/wiki/Tide_(sea)", "https://a.example/x", "https://a.example/z_(y)", "https://a.example/page"]


def test_bold_headings_are_headings():
    r = fanout.cite_report("It is 3 m high https://a.example/x.\n\n**Sources**\n- https://a.example/x\n")
    assert r["has_sources"] and not r["unlisted"]
    text = "**ANSWER:**\nIt is fast.\n\n**SOURCES:**\n- https://a.example/x (docs)\n"
    assert fanout.claims_from_answer(text) == [("It is fast.", "https://a.example/x")]


def test_merge_keeps_a_claim_whole_with_its_link():
    c = fanout.claims_from_answer
    assert c("ANSWER:\n- Library B has no retry when the\n  server is down (https://b.example/x)\n") == [("Library B has no retry when the server is down", "https://b.example/x")]
    assert c("ANSWER:\nLibrary A retries three times by\ndefault. (https://a.example/x)\nIt is free\nNo login\n") == [
        ("Library A retries three times by default.", "https://a.example/x"), ("It is free", ""), ("No login", "")]
    assert c("ANSWER:\nIt has no retry. (https://b.example/x) It waits. (https://b.example/y)\n") == [("It has no retry.", "https://b.example/x"), ("It waits.", "https://b.example/y")]
    assert c("ANSWER:\nNot found.\n") == []


def test_a_byte_order_mark_is_not_a_question():
    with tempfile.TemporaryDirectory() as tmp:
        q = pathlib.Path(tmp) / "q.txt"
        q.write_text("﻿# questions\nWhich formats does it read?\n", encoding="utf-8")
        assert "1 brief(s)" in run(["briefs", str(q), "--out", tmp + "/b"])[1]


def test_live_check_survives_a_broken_server_and_an_accent():
    import http.client
    asked, real = [], fanout.urllib.request.urlopen

    def broken(req, timeout):
        asked.append(req.full_url)
        raise http.client.BadStatusLine("?")
    fanout.urllib.request.urlopen = broken
    try:
        assert fanout.status("https://de.example.org/Österreich", 1) == "error: BadStatusLine"
    finally:
        fanout.urllib.request.urlopen = real
    assert asked == ["https://de.example.org/%C3%96sterreich"]


def test_many_links_stuck_together_do_not_hang_the_merge():
    import subprocess
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import fanout; "
            "fanout.claims_from_answer('ANSWER: It is so.' + '(https:a)' * 400 + 'x')")
    subprocess.run([sys.executable, "-c", code, str(pathlib.Path(fanout.__file__).parent)], check=True, timeout=10)
    got = fanout.claims_from_answer("ANSWER: Port 80 is used. ([docs](https://a.example/x_(y)))(https://b.example/z) It is open.")
    assert [s for _, s in got] == ["https://a.example/x_(y)", ""] and got[1][0] == "It is open.", got
