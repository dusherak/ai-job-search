"""Offline tests for tools/uk_visa_check.py."""

import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import uk_visa_check as v  # noqa: E402

EXACT = [{"name": "Acme Ltd", "town": "London", "rating": "Worker (A rating)", "route": "Skilled Worker", "exact": True}]


def verdict(text, matches=EXACT, **kw):
    return v.check("Acme", text, matches, **kw)["verdict"]


@pytest.mark.parametrize("text", [
    "We are unable to offer visa sponsorship for this role.",
    "Unfortunately we can\u2019t sponsor work visas.",
    "You must have the right to work in the UK without sponsorship.",
    "No visa sponsorship.",
    "Sponsorship is not available.",
    "Applicants need the permanent right to work in the UK.",
    "Candidates must be British citizens.",
    "You will be required to obtain security clearance.",
])
def test_postings_that_rule_you_out(text):
    out = v.check("Acme", "Great team. " + text + " Apply now.", EXACT)
    assert out["verdict"] == "FAIL"
    assert out["posting"] in text.replace("\u2019", "'")        # quoted, not paraphrased


@pytest.mark.parametrize("text", [
    "We offer visa sponsorship. Salary £45,000.",
    "Salary £45,000. We cannot sponsor charity events.",
    "Salary £45,000. You will cover financial sponsors and private equity clients.",
])
def test_postings_that_do_not(text):
    assert verdict(text) == "PASS"


@pytest.mark.parametrize("text", [
    "Candidates requiring sponsorship will not be considered.",
    "Regrettably, visa sponsorship cannot be provided.",
    "We won't be able to sponsor your visa.",
    "We are unable to sponsor.",
])
def test_more_ways_of_saying_no(text):
    assert verdict(text) == "FAIL"


@pytest.mark.parametrize("text", [
    "This role is not open to applicants who need sponsorship.",
    "Sponsorship is offered only to experienced hires.",
    "We're not always able to provide sponsorship.",
    "As a small firm we have no sponsor licence.",
    "This post is reserved for UK nationals.",
    "You will analyse security clearance data.",                      # harmless, but worth a glance
    "If you cannot work without sponsorship, we can sponsor you.",    # a condition, not a refusal
    "You do not need to be a British citizen.",
])
def test_other_visa_lines_are_quoted_never_passed(text):
    out = v.check("Acme", "Great team. " + text + " £45,000.", EXACT)
    assert out["verdict"] == "FLAG"
    assert text.rstrip(".") in " ".join(out["reasons"])


def test_register_result_decides_what_the_posting_leaves_open():
    assert verdict("Salary £45,000.", None) == "unverified"
    assert verdict("Salary £45,000.", []) == "unverified"
    assert verdict("Salary £45,000.", [dict(EXACT[0], exact=False)]) == "FLAG"
    assert verdict("Salary £45,000.", [dict(EXACT[0], rating="Worker (B rating)")]) == "FLAG"
    assert verdict("No sponsorship.", None) == "FAIL"


def test_plain_right_to_work_wording_is_a_question_not_a_no():
    out = v.check("Acme", "You must have the right to work in the UK. £45,000.", EXACT)
    assert (out["verdict"], out["posting"]) == ("FLAG", "You must have the right to work in the UK")


def test_salary():
    assert v.top_salary("£28,000 - £31,500 plus a £2,000 bonus")[0] == 31500
    assert v.top_salary("Pay: £45k")[0] == 45000
    assert v.top_salary("We manage £50,000,000 and £120bn for clients and 45,000 people") == (None, None)
    assert v.top_salary("a £50 million fund, £50m") == (None, None)
    assert v.top_salary("£40,000-45,000")[0] == v.top_salary("£40-45k")[0] == v.top_salary("GBP 45,000")[0] == 45000
    assert [v.programme_months(t) for t in ("The programme lasts three years", "a 2-3 year scheme", "no length")] == [36, 36, None]
    assert verdict("Pay £31,500.") == "FLAG"
    assert verdict("Pay £33,400.") == "PASS"
    assert verdict("A great role.", salary=30000) == "FLAG"


def test_graduate_visa_dates():
    text = "Two-year graduate programme. £45,000."
    assert verdict(text, visa_from=dt.date(2026, 12, 31)) == "PASS"      # still 24 months
    assert verdict(text, visa_from=dt.date(2027, 1, 1)) == "FLAG"        # 18 months
    assert v.add_months(dt.date(2027, 8, 31), 18) == dt.date(2029, 2, 28)
    assert v.programme_months("an 18-month rotational programme") == 18
    assert v.programme_months("3 years of experience") is None


def test_command_line(tmp_path, monkeypatch, capsys):
    p = tmp_path / "job.txt"
    p.write_text("Analyst, £45,000. We offer visa sponsorship.", encoding="utf-8")
    monkeypatch.setattr(v.register, "load_register", lambda: [
        {"Organisation Name": "Acme Ltd", "Type & Rating": "Worker (A rating)", "Route": "Skilled Worker"}])
    assert v.main(["Acme", "--posting", str(p)]) == 0
    assert capsys.readouterr().out.startswith("UK eligibility: PASS - sponsor register: Acme Ltd")
