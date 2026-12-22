# UK adaptation: what changed

Branch `uk-adaptation` of `dusherak/ai-job-search` (fork of MadsLorentzen/ai-job-search at
`143aa6c`). Nothing upstream was deleted; every change adds a UK mode alongside the existing
behaviour. Read `how-it-works.md` first, then `uk-research.md` for sources.

## How to turn it on

Set `- **Market:** UK` in `CLAUDE.md` (or run `/setup`, which now asks). UK postings then use
the UK rules automatically; non-UK postings behave exactly as upstream.

## What changed

| File | Change |
|---|---|
| `.claude/skills/job-application-assistant/11-uk-market.md` (new) | UK spelling, dates, £; UK CV rules (1 page for finance graduate roles, 1-2 full pages otherwise, education first, A-levels and expected class, no photo/DOB/nationality); letter salutation/sign-off pairing; **UK eligibility gate** (sponsor register, "right to work" wording, £33,400 new-entrant floor, 18-month Graduate visa from 1 Jan 2027); academic bar, intake year and rolling-deadline checks; form fields the agent must never fill (equality monitoring, social mobility, right to work); salary and offer notes; UK sources and extra known ATS hosts. |
| `.claude/skills/job-application-assistant/12-uk-assessments.md` (new) | Online tests (SHL, Cappfinity, Arctic Shores, SJTs), HireVue, assessment centres and superdays, finance technicals, commercial awareness. Hard honesty rule: practice and coaching only, never help during a live test. |
| `tools/uk_jobs.py` (new) + `uk/employers.json` (new) | Searches public Greenhouse/Lever/Workable/Workday/Oracle/Eightfold boards of 35 London finance employers (10 Dec 2026: 25 answered with live roles; JPMorgan refuses robots.txt and some Workday sites were rate-limited, so those are skipped and listed) and the TargetJobs sitemap. Honest user agent, robots.txt enforced with the repo's own strict parser, no browser fallback, 1 page/s on TargetJobs, 3 s between Workable calls, 5 s between Workday firms. Reports skipped sources instead of working around them. `--exclude` drops experienced-hire titles (whole words; the graduate list is in `search-queries-uk.md`), and titles naming a past intake year ("2021 Summer intake") are dropped because TargetJobs re-dates old listings. |
| `tools/uk_sponsor_check.py` (new) | Looks a company up on the GOV.UK Register of Licensed Sponsors (via the GOV.UK Content API, cached 24 h). Exit 0 match / 1 none / 2 unreadable. |
| `tools/uk_visa_check.py` (new) | One verdict (PASS / FLAG / FAIL / unverified) from the sponsor register, the posting's wording, its pay and the Graduate visa dates, with the posting quoted. |
| `cv/uk_example.tex` (new) | One-page UK finance graduate CV (moderncv banking, same ATS-safe preamble as the stock CV). |
| `cover_letters/uk_cover_example.tex` (new) | UK letter: UK date, named-person salutation, sincerely/faithfully sign-off. |
| `.claude/skills/job-scraper/search-queries-uk.md` (new) | UK query template and a table of which UK boards can be read automatically. |
| `salary_lookup.py` | Also strips Ltd, Limited, plc, LLP, UK when matching names. |
| `CLAUDE.md`, `SKILL.md`, `04-job-evaluation.md`, `/apply`, `/setup`, `/interview`, `/scrape` | Short additive "UK mode" lines pointing to the new files. `framework_version` bumped on edited skill files. |
| `/rank` | UK mode: sponsor-register flag on shortlisted UK jobs; scorers quote sponsorship, degree-class and graduation-year conditions as gaps. |
| `/gmail-sync` | UK mode: UK test/video-interview senders (HireVue, Cappfinity, SHL, Sova, Arctic Shores, Oracle, Eightfold, Pinpoint, Workable) and "assessment centre"/"superday" phrases; strips Limited/plc/LLP when matching. |
| `tests/test_uk_jobs.py`, `tests/test_uk_sponsor_check.py`, `tests/test_salary_uk_suffixes.py` (new) | Offline tests (no network). |
| `docs/how-it-works.md`, `docs/uk-research.md`, `docs/uk-changes.md` (new) | Study notes, sources, this summary. |
| `README.md` | A short UK mode box near the top: how to switch it on, and the two tools you can run yourself (`--format table` prints a readable list with links; the sponsor check answers Yes / Probably / No in plain words). |

## UK dry run (10 Dec 2026)

Run in a throwaway clone, with no profile filled in and nothing submitted. Each tool that
`/scrape`, `/rank` and `/apply` call was run in order on a real posting (Man Group, "Analyst,
Market Data", London):

1. `uk_jobs.py search --source ats --keywords "analyst,graduate"` found 11 London roles from
   Greenhouse, Workday and Oracle boards. 8 sources were skipped and listed: Workday rate limits
   and JPMorgan's unreadable robots.txt.
2. `scrape_state.py candidates` accepted the output as is.
3. The posting was fetched from Greenhouse's public API with the honest user agent
   (`fetch_page.py` was not used). `posting_guard.py` said it was clean.
4. `scrape_state.py store` saved it once `/scrape`'s own fields were filled in (`first_seen`,
   `posted_date` from `date`, `fit`). `rank_state.py candidates` then listed it for `/rank`.
5. `uk_sponsor_check.py "Man Group"` **found a bug**, now fixed: dropping "Group" left "man",
   which matched 32 unrelated firms. Legal suffixes (Ltd, plc, LLP) are still ignored, but
   words like Group and Holdings now have to match. It now returns only Man Group Services
   Limited. Goldman Sachs, Jane Street, Lazard, Barclays and Monzo were checked too.
6. `/apply`'s host check accepts `job-boards.eu.greenhouse.io` and `myworkdayjobs.com`.
   Oracle links, and firms that host Greenhouse on their own site (Jane Street, William Blair),
   get the "unverified host" warning. That is the safe default.

Not covered: writing the CV and cover letter needs a real profile, and compiling them needs
LaTeX, which this Mac doesn't have.

## What was checked

- Full upstream test suite before and after (see the final line in the commit history /
  session report); `tools/lint_skills.py` and `tools/security_guards.py` pass.
- `uk_jobs.py` and `uk_sponsor_check.py` were run live against the real sources.
- **Not checked:** the two new LaTeX templates were **not compiled** (no TeX on this Mac).
  Compile both once (`lualatex cv/uk_example.tex`, `xelatex` in `cover_letters/`) and confirm
  1 page each before relying on them. The prompt changes were not exercised end to end with a
  real `/apply` run.

## Kept exactly as upstream (on purpose)

- `tools/fetch_page.py` / `tools/robots_check.py`: the robots-gated **browser-header retry**
  for HTTP 403. There is **no CAPTCHA, Cloudflare-solving, stealth or proxy code in this repo**
  (searched; see `how-it-works.md`). The retry is the nearest thing, and the UK files add no
  new use of it. It is still called by upstream `/apply`, `/rank` and the reviewer agent.
- Danish examples, the IDA salary converter, the language gate, all CI and security guards.

## Still assumes non-UK defaults

- The stock CV rule is still "exactly 2 pages" outside UK mode, and `verify_layout.py`'s
  thresholds are calibrated for the 2-page stock CV, not the 1-page UK one.
- `03-writing-style.md` and the stock templates are in American spelling; UK mode overrides
  spelling in output, but the instructions themselves are unchanged.
- `/apply`'s Step 0 still describes posting language as "Danish or English".
- `/rank` only flags (never excludes) employers missing from the sponsor register; the full gate runs in `/apply`.
- `/gmail-sync` maps UK test and assessment-centre emails onto the existing `interview` status; there is no separate status per UK stage.
- Salary benchmarking has no UK data source.

## Needs Roman's input

1. **The fork is public.** GitHub doesn't allow private forks of public repos. Don't run
   `/setup` in this fork and push: it writes personal data into tracked files. Either keep
   profile commits local, or make a private copy (README "Fork and clone" recipe) before
   personalising. Nothing personal has been pushed.
2. **Keep the 403 browser-header retry?** Your job agent's rule is "normal mode only". This
   retry sends browser-like headers to sites whose robots.txt allows the page. It isn't bot-check
   solving, but if you want strict parity, the simplest switch is to tell the workflow to skip
   escalation step 3 in `09-web-research.md`. Left untouched as you asked.
3. **Pre-approve the UK tools?** `uk_jobs.py` and `uk_sponsor_check.py` are not in
   `.claude/settings.json` or the scraper's `allowed-tools`, because the repo's security guard
   requires a reviewed allowlist change. Claude Code will ask before running them. If you want
   them pre-approved, add them to `ALLOWED_SKILL_TOOLS` in `tools/security_guards.py` and to
   `settings.json` together.
4. **Employer list:** `uk/employers.json` has 35 public boards, including banks on Workday
   (Barclays, Deutsche Bank, Morgan Stanley, Citi...) and Oracle (Lazard, Schroders, WTW).
   Add your targets. Eightfold covers Millennium and BCG. JPMorgan is listed but
   skipped because its robots.txt is unreadable.
5. **Reed / Adzuna keys:** their official APIs need free keys and their robots.txt disallows
   the API paths for crawlers, so they're not used. Your call whether keyed API use is fine.
6. **Sponsorship profile line:** write your actual status, e.g.
   `United Kingdom: Student visa until <date>, requires sponsorship` and the term-time hours
   limit in the Permit timing gate, so the UK gate can run without asking.
7. **Compile the templates** (see "Not checked").
