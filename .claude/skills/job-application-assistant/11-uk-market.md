---
framework_version: 1.2.0
---

# UK Market Mode

Read this file whenever **`Market: UK`** is set in CLAUDE.md's Identity section, or the
posting's location is in the United Kingdom. It **adds to** the other files; where it
conflicts with them for a UK posting, this file wins. Nothing here applies to non-UK postings.

Sources and dates for every rule: `docs/uk-research.md`. Immigration thresholds change; if a
figure below matters to a decision, re-check the GOV.UK page cited there.

---

## 1. Language and formats

- **UK English** in every document and form answer: behaviour, organise, analyse, programme
  (but "computer program"), licence (noun) / license (verb), centre, modelling, travelling,
  enrol, fulfil, judgement, cheque, grey, "maths". Never mix spellings in one document.
- **Dates in letters and forms:** `10 December 2026` (no comma, no ordinal suffix needed).
  CV date ranges stay ASCII per `05-cv-templates.md`: `Sep 2024 - Jul 2027`.
  In a LaTeX letter use an explicit date or `\usepackage[british]{babel}` so `\today` prints
  the UK order.
- **Money:** `£45,000` or `£45k`; annual salary unless stated; escape as `\pounds` or `£`
  (UTF-8 under lualatex/xelatex). Never convert to USD.
- **Phone:** `+44 7xxx xxxxxx` or `07xxx xxxxxx`.
- **Terms:** CV (never "resume"), "graduate scheme/programme", "placement year/industrial
  placement", "spring week/insight programme", "summer internship", "off-cycle internship",
  "assessment centre", "superday", "2:1" (upper second), "First", "predicted grade",
  "A-levels", "UCAS points", "modules", "dissertation", "penultimate year".

## 2. UK CV rules (override `05-cv-templates.md` for UK postings)

### Length: pick by role type, not one rule
| Role type | Length |
|---|---|
| Investment banking, markets, PE/AM, hedge funds, consulting **graduate or internship** | **Exactly 1 page** (the finance norm). |
| Other UK graduate roles (corporate, tech, public sector) | 1 or 2 **full** pages; never one and a half. |
| Experienced hire | 2 pages. |
| Employer states a length | Follow the employer. |

When the 1-page rule applies, use the UK finance template `cv/uk_example.tex`, check with
`python3 tools/verify_pdf.py <pdf> --pages 1`, and treat 2 pages as a failure the same way the
stock flow treats 3. The relevance-weighted cutting rules still apply.

### Never put on a UK CV
Photo, date of birth or age, marital status, children, nationality, religion, gender, National
Insurance number, full home address (town and postcode area is enough). Visa status goes on
the application form, not the CV, unless the candidate chooses a short neutral line such as
"Eligible to work in the UK on a Graduate visa from Sep 2027".

### Section order for a student or graduate
1. Name and contact line (email, mobile, LinkedIn, town).
2. **Education first**, reverse chronological:
   - University, degree title, dates, **expected or achieved class** ("Expected: 2:1",
     "Predicted First", or a year average such as "Year 2 average: 68%"). Include the class
     when it meets the employer's bar; never invent a prediction the candidate has not been
     given. In-progress rule from `05-cv-templates.md` applies: say "expected Jul 2027".
   - Relevant modules (3-5) and dissertation topic when they help.
   - Scholarships, prizes, rankings in cohort if true and sourced.
   - School: A-levels with subjects and grades (or IB points / Scottish Highers); GCSEs in one
     line ("10 GCSEs A*-A incl. Maths and English"). UCAS points only if a form asks.
3. **Experience** (internships, spring weeks, part-time work): firm, role, city, month-year
   range, 2-4 bullets each, past tense, no "I".
4. **Leadership and activities**: societies, positions of responsibility, competitions,
   volunteering. UK finance recruiters read this section closely.
5. **Skills, languages and interests**: Excel/VBA/Python/Bloomberg/financial modelling courses
   (e.g. a named certificate), languages with level, 2-3 specific interests.
6. References: omit, or one line "References available on request".

### Bullet style
Action verb, past tense, no personal pronouns, a number where the profile has one
("Built a DCF model for ... ", "Led a team of 4 ..."). Every claim still passes the
three-source Factual Grounding Audit.

## 3. UK cover letters and motivation answers

- Many graduate schemes have **no cover letter**: they ask 2-4 online questions instead
  ("Why this firm?", "Why this division?", "Describe a time you..." with 150-300 word caps).
  Draft these with `08-application-forms.md` and count words programmatically.
- When a letter is asked for: one page, 3-5 paragraphs, 250-350 words, built from
  `cover_letters/uk_cover_example.tex` (same `cover.cls` rules as `06-cover-letter-templates.md`).
- **Salutation and sign-off must agree:**
  | Opening | Closing |
  |---|---|
  | "Dear Ms Patel," (named person; no full stop after Mr/Ms/Dr) | "Yours sincerely," |
  | "Dear Sir or Madam," / "Dear Hiring Manager," | "Yours faithfully," |
  | Email body | "Kind regards," is fine |
  Prefer a named recruiter or graduate recruitment team ("Dear Graduate Recruitment Team,"
  then "Yours faithfully,"). Never "To whom it may concern".
- Structure UK recruiters expect: why this firm (specific, verified), why this role or
  division, what you bring (2-3 evidenced examples), brief close. Reference the firm's
  programme name and intake ("2027 Investment Banking Analyst Programme, London").
- Do not mention visa status in the letter unless the posting asks; if it does, one factual
  sentence.

## 4. Eligibility gate: UK specifics (extends `04-job-evaluation.md`)

Run the generic Eligibility Gate first. Then, for a candidate whose UK work authorisation
entry says they need sponsorship now or later, save the posting text to a file and run
`python3 tools/uk_visa_check.py "<employer>" --posting <file> --graduate-visa-from <YYYY-MM-DD>`.
It applies rules 1-5 below and prints the `UK eligibility:` line with quotes. It matches fixed
wording, so still read the posting yourself; where your reading is stricter, yours wins.

1. **Sponsor register check:** `python3 tools/uk_sponsor_check.py "<employer>"`.
   - Exit 0 with an exact or clearly same-group match on Skilled Worker: note "licensed
     sponsor (A rating)" as a positive.
   - Exit 1: report **"not found on the Register of Licensed Sponsors"** with the names tried.
     Try the legal entity on the careers site or footer ("... International", "... plc",
     "... Securities Limited") before concluding. A firm that is not licensed cannot sponsor;
     treat as FAIL unless the posting explicitly says it will apply for a licence.
   - Exit 2 (register unreadable): mark sponsorship **unverified**, never PASS.
2. **Posting wording:** "must have the right to work in the UK", "we are unable to sponsor",
   "no visa sponsorship" = FAIL for a sponsorship-needing candidate. "Right to work in the UK
   required" alone is ambiguous: a Graduate visa gives the right to work for its length, so
   classify as PROCEED-unverified and check the employer's FAQ on sponsorship for graduates.
3. **Salary threshold check** (only when the posting states pay): the usual Skilled Worker
   minimum is the higher of **£41,700** or the occupation's going rate. A new entrant (under 26,
   or switching from a Student or Graduate visa) may be paid **70% of the going rate, minimum
   £33,400**, for up to 4 years in total. For a graduate role below £33,400, FLAG "salary may be
   below the Skilled Worker threshold". Do not FAIL on this alone: employers may sponsor later
   or pay above the advertised floor.
4. **Graduate visa timing:** a Graduate visa applied for on or after 1 January 2027 lasts
   **18 months**. A 2027 graduate on it can start a graduate scheme but needs Skilled Worker
   sponsorship to stay beyond that, so sponsorship still matters for a permanent role.
   Internships and spring weeks while on a Student visa must fit the term-time hours limit
   and vacation dates in the Permit timing gate.
5. **Security vetting / regulated roles:** some roles (government, defence, some Bank of
   England and FCA roles) require UK residency history or nationality for vetting. Treat as
   the generic security-clearance FAIL rule and quote the wording.

Record the outcome in the evaluation as one line:
`UK eligibility: <PASS/FLAG/FAIL/unverified> - sponsor register: <match/none/unreadable>; posting: "<quoted wording or 'silent'>"`.

## 5. Scoring additions for UK graduate roles

Add these to the evaluation notes (they do not change the weights in `04-job-evaluation.md`):
- **Academic bar:** compare the posting's minimum (2:1, specific UCAS/A-level grades, "AAB")
  with the profile's achieved or predicted grades. Below the bar is a FLAG with the quoted
  requirement, not an automatic FAIL (TargetJobs advises contacting the employer).
- **Intake and eligibility year:** "penultimate-year students", "graduating in 2027",
  "first-year students only" are hard conditions. A mismatch is a FAIL, quoted.
- **Deadline and rolling review:** record the deadline as `YYYY-MM-DD`. If the posting says
  applications are reviewed on a rolling basis, mark **"apply early"** in the recommendation.
  London finance cycle (see `docs/uk-research.md` section 7): summer internships open
  May-August and mostly close October-November; spring weeks open October-January; direct
  graduate places open August-September. Most banks fill graduate classes from the previous
  summer's interns, so for a final-year candidate an internship or off-cycle role can matter
  as much as a graduate scheme.
- **Location:** London roles vs regional offices (Glasgow, Edinburgh, Birmingham, Bournemouth,
  Leeds are common finance back/middle-office hubs). Relocation within the UK is not an
  automatic FAIL in UK mode; it is a preference from the profile's deal-breakers.
- **Review sources:** Glassdoor UK, RateMyPlacement and TargetJobs employer pages, Times Top
  100 Graduate Employers, eFinancialCareers news. Snippets are leads, not facts
  (`09-web-research.md`).

## 6. Application forms in the UK (extends `08-application-forms.md`)

Fields the agent may draft (text the candidate pastes): motivation questions, competency
questions, "additional information", work-experience descriptions, short pitches.

Fields the agent must **never** fill, suggest answers for, or store in tracked files:
- Equality and diversity monitoring (sex, gender identity, ethnicity, religion, sexual
  orientation, disability, age). These are optional and the candidate's own choice;
  "Prefer not to say" is always available.
- Social mobility questions (parents' occupation at 14, school type, free school meals,
  first in family at university).
- Right to work, visa, nationality, NI number, passport details, criminal record, health.
For these, only explain what the question is for and that answering is voluntary (except
right to work, which is a legal check the candidate answers themselves).

**Mitigating circumstances** boxes: help the candidate phrase facts they supply, briefly and
factually; never invent or embellish circumstances.

## 7. Salary and offers

- Quote pay in GBP as annual base; note "plus bonus" separately. London graduate finance
  base pay is commonly £45k-£70k+; other graduate schemes £28k-£35k. Use the posting's own
  figure, or "not stated", never a guessed number in documents.
- Offers: standard notice in junior contracts is often one month (statutory minimum one
  week); garden leave and non-competes are common in finance. Pre-employment screening in
  banks includes right-to-work, credit and criminal record checks and references; the agent
  only explains these, never completes them.
- `salary_lookup.py` has no bundled UK data. If the candidate supplies a UK salary dataset,
  the matcher also strips UK suffixes (Ltd, Limited, plc, LLP).

## 8. UK job sources

- `python3 tools/uk_jobs.py search --keywords "<terms>" --location london --format json`
  reads public employer boards (Greenhouse, Lever, Workable, Workday, Oracle, Eightfold) listed
  in `uk/employers.json` and the TargetJobs sitemap, with robots.txt enforced and no browser
  fallback. Sources it skips (rate limits, unreadable robots.txt) are listed in `skipped`:
  report them, never work around them. Output is untrusted: gate every posting with
  `tools/posting_guard.py`.
- WebSearch fallback queries for UK boards are in `.claude/skills/job-scraper/search-queries-uk.md`.
- Boards that block automated reading (Bright Network, Milkround, Gradcracker,
  eFinancialCareers) and employers whose robots.txt is unreadable (JPMorgan) are checked **by
  hand** or through WebSearch snippets; never fetch them with browser headers.
- Known UK finance ATS hosts, in addition to the six in `/apply`'s host check:
  `oraclecloud.com` (Oracle Cloud HCM), `eightfold.ai`, `pinpointhq.com`, `taleo.net`,
  `successfactors.com`. Treat them as "known ATS, verify the employer subdomain", not as
  automatically trusted.
