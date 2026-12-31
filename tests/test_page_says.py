"""Plain-assert tests for page_says.py with invented pages. Nothing is sent: --live is only tried on addresses it must refuse."""
import contextlib
import csv
import importlib.util
import io
import pathlib
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1] / "skills/research-coordinator-agent/scripts"
spec = importlib.util.spec_from_file_location("page_says", ROOT / "page_says.py")
ps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ps)
PAGE = "Tidecount limits. The free plan keeps 30 days of history. The paid plan keeps 1,234.50 megabytes for each harbour. We had 1,2 million readers. It does not work offline."


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = ps.main(list(argv))
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue() + err.getvalue()


def tmp(text, name="report.md"):
    p = pathlib.Path(tempfile.mkdtemp()) / name
    p.write_text(text, encoding="utf-8")
    return str(p)


def result(claim, page=PAGE):
    return ps.judge(claim, page)[0]


def test_sample():
    code, out = run(str(ROOT / "sample-report/report.md"), "--pages", str(ROOT / "sample-report/pages"))
    assert code == 1 and "5 claims, 4 pages: 1 other number, 1 not there, 1 far apart, 1 limit, 1 there. 1 sentence(s)" in out, out
    assert "United States" in out and out.index("OTHER NUMBER") < out.index("THERE\n  claim  Slotly takes")


def test_results():
    assert result("The free plan keeps 30 days of history") == "THERE"
    assert result("The free plan keeps 90 days of history") == "OTHER NUMBER"
    assert result("The free plan keeps thirty days") in ("THERE", "NOT THERE")  # words above twelve are not read
    assert result("The office in Lisbon has 30 desks") == "NOT THERE"
    assert result('It says "keeps your history forever and ever"') == "NOT THERE"


def test_number_forms():
    assert ps.numbers("1,234.50 and 5% and $3 million and seven") == {1234.5: "1,234.50", 5.0: "5%", 3e6: "$3 million", 7.0: "seven"}
    assert ps.numbers("1.2 million") == {1.2e6: "1.2 million"} and 1.2e6 in ps.numbers("1,200,000 users") and 1.2e6 in ps.numbers("1 200 000")
    assert ps.numbers("12,50,000 rupees") == {1250000.0: "12,50,000"} and ps.numbers("1,5%") == {1.5: "1,5%"}
    assert ps.numbers("GPT-4 and v2 and ISO27001") == {}
    assert result("The paid plan keeps 1234.5 megabytes for each harbour") == "THERE"


def test_links_marks_and_brackets():
    claims, unlinked = ps.from_report("One plan keeps 30 days ([a](https://a.example/x_(y))). Two keep 40 days [2]. Three keep 50 days.\n\n## Sources\n[1] https://b.example\n[2] Title, https://c.example/z.\n")
    assert [u for _, u in claims] == [["https://a.example/x_(y)"], ["https://c.example/z"]] and unlinked == 1, claims


def test_ledger_and_out_file():
    led = tmp('id,Claim,Source,status\n1,"The free plan, says the page, keeps 30 days",https://t.example/limits,\n2,No link,,\n', "ledger.csv")
    pages = pathlib.Path(tempfile.mkdtemp())
    (pages / "1.txt").write_text("https://www.t.example/limits/\n" + PAGE, encoding="utf-8")
    out = str(pathlib.Path(tempfile.mkdtemp()) / "checked.csv")
    code, text = run(led, "--pages", str(pages), "--out", out)
    rows = list(csv.DictReader(open(out, encoding="utf-8")))
    assert code == 0 and rows[0]["status"] == "" and rows[0]["note"] == "THERE" and "30 days" in rows[0]["evidence"], text
    assert run(led, "--pages", str(pages), "--out", out)[0] == 2  # never overwrites


def test_nothing_checked_is_exit_2():
    pages = str(ROOT / "sample-report/pages")
    assert run(tmp(""), "--pages", pages)[0] == 2
    assert run(tmp("Sales grew by 30%."), "--pages", pages)[0] == 2
    assert run("no-such-report.md", "--pages", pages)[0] == 2
    assert run(tmp("id,text\n1,x\n", "l.csv"), "--pages", pages)[0] == 2
    assert run(tmp("claim,source\n", "l.csv"), "--pages", pages)[0] == 2
    assert run(tmp("A keeps 3 days https://a.example"), "--pages", tempfile.mkdtemp())[0] == 2


def test_unsaved_page_is_not_read():
    code, out = run(tmp("A keeps 3 days https://a.example/x"), "--pages", str(ROOT / "sample-report/pages"))
    assert code == 1 and "NOT READ" in out


def test_private_addresses_are_refused():
    for url in ("http://127.0.0.1/", "http://192.168.1.1/admin", "http://169.254.169.254/latest", "http://[::1]/", "file:///etc/hosts"):
        assert not ps.is_public(url), url
        assert ps.fetch(url, 1)[0] == ""


def test_a_page_cannot_steer_the_screen():
    folder = pathlib.Path(tempfile.mkdtemp())
    (folder / "a.txt").write_text("https://a.example/x\nThe free plan \x1b]0;pwn\x07keeps \x1b[2J30 days\u200b of history.\n", encoding="utf-8")
    code, out = run(tmp("The free \x1b[1mplan keeps 30 days of history [a](https://a.example/x).\n"), "--pages", str(folder))
    assert "THERE" in out and not any(c in out for c in "\x1b\x07\u200b"), repr(out)


def test_openings_that_never_end_cost_no_extra_time():
    import time
    start = time.perf_counter()
    for piece in ("<script ", "<!--", "<svg", "<p", "<", "</script "):
        ps.to_text(piece * (1_000_000 // len(piece)))
    assert time.perf_counter() - start < 30
    assert ps.to_text("a<SVG x>b</svg >c<script>d</script>e<style f").split() == ["a", "c", "e<style", "f"]


# A blind reader of 2026-12-31: "SSO on every plan" against a page that says "on the Enterprise plan only" came back as THERE.
LIMITED = [
    ("Harbourly offers SSO on every plan.", "Harbourly offers SSO on the Enterprise plan only."),
    ("Harbourly has SSO on every plan.", "Security. Harbourly has SSO. Enterprise plan only."),
    ("Harbourly includes SSO in all plans", "Harbourly includes SSO in the Enterprise plan"),
    ("Harbourly includes SSO in the Free plan", "Harbourly includes SSO in the Enterprise plan"),
    ("Harbourly stores customer data in Europe", "Harbourly does not store customer data in Europe"),
    ("Harbourly doesn't store customer data in Europe", "Harbourly stores customer data in Europe"),
    ("Harbourly exports calendar data", "Harbourly exports calendar data, except shared calendars"),
    ("Harbourly allows 50 bookings a month", "Harbourly allows up to 50 bookings a month"),
    ("Harbourly costs 12 euros a month", "Harbourly costs from 12 euros a month"),
    ("Harbourly costs 12 euros a month", "Harbourly costs 12 euros a month, billed yearly"),
    ("Harbourly supports offline bookings", "Harbourly supports offline bookings (beta)"),
    ("Harbourly supports offline bookings", "Harbourly no longer supports offline bookings"),
    ("Harbourly deletes backups always after a month", "Harbourly deletes most backups after a month"),
    ("Harbourly is free for schools", "Harbourly has discounts for schools"),
    ("Encryption is enabled for bookings", "Encryption is disabled for bookings"),
    ("Bookings increased after the Harbourly launch", "Bookings decreased after the Harbourly launch"),
    ("Only owners see the bookings of Harbourly", "Owners and guests see the bookings of Harbourly"),
]


def test_a_limit_or_a_contradiction_is_never_there():
    wrong = [(c, p, result(c, p)) for c, p in LIMITED if result(c, p) == "THERE"]
    assert not wrong, wrong
    got, passage, why = ps.judge(*LIMITED[0])
    assert got == "LIMIT" and "only" in why and "Enterprise" in why and "every" in why and passage, (got, why)


def test_the_same_limit_on_both_sides_is_there():
    for c, p in (("Harbourly offers SSO on the Enterprise plan only", "Harbourly offers SSO on the Enterprise plan only."),
                 ("Harbourly has SSO on all plans", "Harbourly has SSO on every plan."), ("Harbourly does not sell customer data", "We at Harbourly don't sell customer data."),
                 ("Harbourly allows up to 50 bookings", "Harbourly allows up to 50 bookings."), ("Harbourly runs in 40 countries", "Harbourly runs in 40 countries.")):
        assert result(c, p) == "THERE", (c, p, ps.judge(c, p))


def test_a_limit_counts_in_the_exit_code_and_the_summary():
    folder = pathlib.Path(tempfile.mkdtemp())
    (folder / "a.txt").write_text("https://a.example/x\nHarbourly offers SSO on the Enterprise plan only.\n", encoding="utf-8")
    code, out = run(tmp("Harbourly offers SSO on every plan [a](https://a.example/x).\n"), "--pages", str(folder))
    assert code == 1 and "LIMIT\n" in out and "1 limit" in out and "0 there" not in out and "THERE\n" not in out, out
