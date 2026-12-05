import io

from quorum.progress import Progress, count, quoted


def test_step_lines_are_plain_ascii_and_one_per_step():
    stream = io.StringIO()
    progress = Progress("ask", stream=stream)
    progress.step("search pubmed", f"2 PMIDs for {quoted('IFN-\u03b3 and\nPD-L1')}")
    progress.step("extract", "1/2 PMID:1: ok")
    assert stream.getvalue().splitlines() == [
        '[ask] search pubmed: 2 PMIDs for "IFN-\\u03b3 and PD-L1"',
        "[ask] extract: 1/2 PMID:1: ok",
    ]
    assert stream.getvalue().isascii()


def test_quiet_prints_nothing():
    stream = io.StringIO()
    Progress("ask", quiet=True, stream=stream).step("search pubmed", "2 PMIDs")
    assert stream.getvalue() == ""


def test_counts_agree_with_their_number():
    assert [count(n, "claim") for n in (0, 1, 2)] == ["0 claims", "1 claim", "2 claims"]
    assert count(2, "series", "series") == "2 series"
