#!/usr/bin/env python3
"""One UK sponsorship verdict for a job: sponsor register + posting wording + pay + visa dates.

For a candidate who will need sponsorship. Follows section 4 of
.claude/skills/job-application-assistant/11-uk-market.md and quotes the posting for
every finding. Clear wording gives a FAIL; any other line about visas, sponsorship,
citizenship or clearance is quoted as a FLAG for you to read. A PASS means "nothing found
against it", never "this role will be sponsored". Not legal advice.

Usage:
  python3 tools/uk_visa_check.py "Company" --posting posting.txt [--salary 45000]
                                 [--graduate-visa-from 2027-09-01] [--json]
  (--posting - reads standard input)

Verdicts and exit codes: PASS 0, FAIL 1, unverified 2 (also bad arguments), FLAG 3.
"""

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import uk_sponsor_check as register  # noqa: E402

# GOV.UK figures as read for docs/uk-research.md. They change: re-check before relying on them.
CHECKED = "10 December 2026"
SALARY_USUAL = 41_700        # gov.uk/skilled-worker-visa/your-job
SALARY_NEW_ENTRANT = 33_400  # gov.uk/skilled-worker-visa/when-you-can-be-paid-less
GRADUATE_18_MONTHS_FROM = dt.date(2027, 1, 1)  # gov.uk/graduate-visa: 2 years before this date

CANNOT = r"(?:unable to|not able to|cannot|can not|can't|do not|don't|does not|(?:will not|won't)(?: be able to)?|not be able to|not in a position to)"
NO_SPONSOR = [
    rf"{CANNOT}\s+(?:currently\s+)?(?:offer|provide|support|consider|give)\s+(?:any\s+|employment\s+)?(?:visa\s+|work permit\s+)?sponsorship",
    rf"{CANNOT}\s+(?:currently\s+)?sponsor\b(?!\s+(?:\w+\s+)?(?:event|conference|team|charit|societ))",
    rf"{CANNOT}\s+(?:offer|provide|support)\s+(?:\w+\s+)?visas?\b",
    r"(?:requir|need)\w*\s+(?:visa\s+)?sponsorship\s+(?:will|can)\s?not\s+be\s+(?:considered|accepted|progressed)",
    r"\bno\s+(?:visa\s+)?sponsorship\b(?!\s+(?:cap|limit|fee|needed|required))",
    r"without\s+(?:the\s+need\s+for\s+|requiring\s+|needing\s+)?(?:current\s+or\s+future\s+|any\s+)?(?:visa\s+|employer\s+|company\s+)?sponsorship",
    r"sponsorship\s+(?:(?:is|will|can)\s*)?(?:not|n't|un)\s*(?:be\s+)?(?:available|offered|provided|possible)",
    r"not\s+eligible\s+for\s+(?:visa\s+)?sponsorship",
    r"(?:permanent|unrestricted|indefinite)\s+right\s+to\s+work",
]
VETTING = [
    r"(?:must|need to|required to)\s+(?:be|hold|have)\s+(?:a\s+)?(?:sole\s+)?(?:british|uk)\s+(?:citizen|national)\w*",
    r"(?:must|need to|required to|requires?)\s+(?:\w+\s+){0,4}(?:security clearance|security vetting|sc clearance|dv clearance)",
]
OFFERS = [r"(?<!not )(?:we|will|can|able to|happy to)\s+(?:offer|provide|support|consider)\s+(?:visa\s+)?sponsorship",
          r"sponsorship\s+(?:is\s+|may\s+be\s+|will\s+be\s+)?(?:available|offered|provided|considered)"]
# a question or a condition is not a refusal: "If you cannot work without sponsorship, we can sponsor you"
NOT_A_RULE = r"\?\s*$|^\W*(?:even\s+)?if\b|(?:not|n't)\s+(?:need|have|require|reject)"
# any other line that touches the subject: quoted for the candidate to read, so an unusual refusal never becomes a PASS
MENTIONS = [r"\bsponsorship\b(?!\s+of\b)|(?:not|n't|unable to|can|to)\s+sponsor\b(?!\s+(?:\w+\s+)?(?:event|conference|team|charit|societ))|\bsponsor\w*\s+(?:\w+\s+){0,3}(?:candidate|applicant|graduate|employee)s?|\bvisas?\b"
            r"|(?:permission|authori[sz]ation)\s+to\s+work|work\s+(?:permit|permission|authori[sz]ation)|settled status|indefinite(?:ly| leave)"
            r"|sponsor(?:ship)? licen[cs]e|licen[cs]ed sponsor|tier (?:2|two)\b|skilled worker|(?:overseas|foreign|migrant) (?:workers|nationals)|immigration|passport"]
VETTING_MENTIONS = [r"\b(?:british|uk)\s+(?:citizen|national)\w*|citizenship|(?:security|sc|dv|bpss)\s+(?:clearance|cleared|vetting)|lived in the (?:uk|united kingdom)"]
RIGHT_TO_WORK = r"(?:right|eligible|eligibility|authori[sz]ed)\s+to\s+(?:live\s+and\s+)?work\s+in\s+the\s+(?:uk|united kingdom)"
NUMBER = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


def quote(text, m):
    """The sentence or bullet around a match."""
    a = max(text.rfind(c, 0, m.start()) for c in ".•\n;") + 1
    ends = [i for i in (text.find(c, m.end()) for c in ".•\n;") if i != -1]
    q = " ".join(text[a:min(ends, default=len(text))].split()).strip(" -*")
    return q if len(q) <= 200 else " ".join(text[max(a, m.start() - 60):m.end() + 60].split())


def first(patterns, text, skip=None):
    """The first matching sentence, quoted. Sentences that match `skip` don't count."""
    for p in patterns:
        for m in re.finditer(p, text, re.I):
            start = max(text.rfind(c, 0, m.start()) for c in ".•\n;?") + 1
            sentence = re.match(r"[^.•\n;?]*\??", text[start:]).group(0)
            if not (skip and re.search(skip, sentence, re.I)):
                return quote(text, m)
    return None


def top_salary(text):
    """(highest annual pay in pounds, quote) or (None, None). The highest, so a range is judged by its top end."""
    best = (None, None)
    #                              £33,400 / £33400 / £35k            or the top of a range: £30,000-35,000 / £30-35k
    for m in re.finditer(r"(?:(?:£|GBP)\s?|(?:£|GBP)\s?\d{2,3}(?:,?\d{3})?\s?k?\s?(?:-|–|to)\s?£?)"
                         r"(\d{2,3}(?:,\d{3}|\d{3})|\d{2,3}(?=(?:\.\d)?\s?k\b))(?![,\d])(?!\s*(?:m|bn|million|billion)\b)(?!\s?(?:-|–|to)\s?£?\d)", text, re.I):
        n = int(m.group(1).replace(",", ""))
        n = n * 1000 if n < 1000 else n
        if 15_000 <= n <= 250_000 and n > (best[0] or 0):
            best = (n, quote(text, m))
    return best


def programme_months(text):
    """Length of a fixed programme ('two-year graduate programme', '24-month rotation'), or None."""
    n, kind = r"(\d{1,2}|one|two|three|four|five)[\s-]+(year|month)s?", r"(?:programme|program|scheme|rotation|contract)"
    m = (re.search(rf"\b{n}[\s-]+(?:\w+[\s-]+){{0,3}}{kind}", text, re.I)
         or re.search(rf"{kind}\s+(?:length|duration|lasts|runs)\W+(?:(?:is|for|over)\s+)?{n}", text, re.I))
    if not m:
        return None
    n = NUMBER.get(m.group(1).lower()) or int(m.group(1))
    return n * 12 if m.group(2).lower() == "year" else n


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    for day in range(d.day, 27, -1):  # 31 Aug + 18 months -> 28 Feb
        try:
            return dt.date(d.year + y, m + 1, day)
        except ValueError:
            pass
    return dt.date(d.year + y, m + 1, min(d.day, 28))


def day(d):
    return f"{d.day} {d:%B %Y}"


def check(company, posting, matches, salary=None, visa_from=None):
    """matches: uk_sponsor_check.find() rows, or None when the register could not be read."""
    text = posting.replace("\u2019", "'")
    no, vetting, offers = first(NO_SPONSOR, text, NOT_A_RULE), first(VETTING, text, NOT_A_RULE), None
    if not no:
        offers = first(OFFERS, text, r"\b(?:not|never|no longer|cannot|only|unless|except|limited)\b|n't")
    fails, flags, unknown, notes = [], [], [], []

    if no:
        fails.append(f'the posting rules out sponsorship: "{no}"')
    if vetting:
        fails.append(f'nationality or vetting requirement: "{vetting}"')
    elif (line := first(VETTING_MENTIONS, text)):
        flags.append(f'read this line about nationality or vetting yourself: "{line}"')

    if matches is None:
        reg = "unreadable"
        unknown.append("the sponsor register could not be read, so the licence is unverified")
    elif not matches:
        reg = "none"
        unknown.append(f"{company!r} is not on the sponsor register under that name. Try the legal name from the posting or"
                       " website footer; if that is missing too, the firm cannot sponsor and this is a FAIL")
    elif matches[0]["exact"]:
        reg = f"{matches[0]['name']} ({matches[0]['rating']})"
        if "A" not in matches[0]["rating"].partition("(")[2]:
            flags.append(f"the sponsor licence is not A-rated: {matches[0]['rating'] or 'rating not given'}")
    else:
        reg = f"similar name only: {matches[0]['name']}"
        flags.append(f"only a similar name is on the register ({matches[0]['name']}): confirm it is the same employer")

    pay, pay_quote = (salary, "given by you") if salary else top_salary(text)
    if pay is None:
        notes.append(f"pay is not stated: ask, because it must reach £{SALARY_NEW_ENTRANT:,} even at the new-entrant rate")
    elif pay < SALARY_NEW_ENTRANT:
        flags.append(f"£{pay:,} is below £{SALARY_NEW_ENTRANT:,}, the lowest pay for a new-entrant Skilled Worker visa (\"{pay_quote}\")")
    elif pay < SALARY_USUAL:
        notes.append(f"£{pay:,} only works at the new-entrant rate (at most 4 years in total, Graduate visa time included);"
                     f" the usual minimum is £{SALARY_USUAL:,}")
    else:
        notes.append(f"£{pay:,} is above the usual £{SALARY_USUAL:,} minimum")
    if pay and pay >= SALARY_NEW_ENTRANT:
        notes.append("pay must also reach the going rate for the job's occupation code (70% of it for a new entrant): not checked here")

    rtw = None
    if offers:
        notes.append(f'the posting mentions sponsorship: "{offers}"')
    elif not no:
        rtw = first([RIGHT_TO_WORK], text)
        if rtw:
            flags.append(f'"{rtw}" is ambiguous: a Graduate visa gives the right to work, so ask if they sponsor afterwards')
        unclear = first(MENTIONS, text)
        if unclear and unclear != rtw:
            flags.append(f'read this line about visas or sponsorship yourself, it may rule you out: "{unclear}"')
            rtw = rtw or unclear
        if not rtw:
            notes.append("the posting does not mention sponsorship")

    if visa_from:
        months = 18 if visa_from >= GRADUATE_18_MONTHS_FROM else 24
        end = add_months(visa_from, months)
        notes.append(f"a Graduate visa applied for on {day(visa_from)} lasts {months} months, to about {day(end)} (3 years after a PhD);"
                     " sponsorship must be in place by then")
        length = programme_months(text)
        if length and length > months:
            flags.append(f"the programme runs {length} months, longer than the {months}-month Graduate visa: sponsorship is needed before it ends")

    verdict = "FAIL" if fails else "unverified" if unknown else "FLAG" if flags else "PASS"
    return {"verdict": verdict, "register": reg, "posting": no or vetting or offers or rtw or "silent",
            "reasons": fails + unknown + flags, "notes": notes}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("company")
    p.add_argument("--posting", required=True, help='file with the job posting text, or "-" for standard input')
    p.add_argument("--salary", type=int, help="annual pay in pounds, if you know it and the posting doesn't say")
    p.add_argument("--graduate-visa-from", type=dt.date.fromisoformat, metavar="YYYY-MM-DD", help="when you expect to apply for your Graduate visa")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    a = p.parse_args(argv)
    try:
        posting = sys.stdin.read() if a.posting == "-" else Path(a.posting).read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        p.error(f"cannot read the posting: {e}")
    if not posting.strip():
        p.error("the posting is empty")
    try:
        matches = register.find(register.load_register(), a.company, "Skilled Worker")
    except Exception as e:
        print(f"uk_visa_check: could not read the sponsor register ({type(e).__name__})", file=sys.stderr)
        matches = None
    out = check(a.company, posting, matches, a.salary, a.graduate_visa_from)
    if a.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        said = out["posting"] if out["posting"] == "silent" else f'"{out["posting"]}"'
        print(f"UK eligibility: {out['verdict']} - sponsor register: {out['register']}; posting: {said}")
        for title, items in (("Why", out["reasons"]), ("Also", out["notes"])):
            if items:
                print(f"\n{title}:")
                print("\n".join(f"  - {x}" for x in items))
        print(f"\nVisa figures as read on GOV.UK on {CHECKED}. Re-check them before you rely on this.")
    return {"PASS": 0, "FAIL": 1, "unverified": 2, "FLAG": 3}[out["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
