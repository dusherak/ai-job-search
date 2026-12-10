# How ai-job-search works (study notes for the UK fork)

Written before any change was made, from a full read of the upstream repo at commit
`143aa6c` (MadsLorentzen/ai-job-search, MIT, ~75k stars). Purpose: know exactly what the
framework does and where it carries assumptions about one country, so the UK adaptation
adds to it instead of breaking it.

## 1. Headline findings

1. **It is not really a US framework.** The author is a Danish geophysicist who built it for
   his own search in Denmark. It describes itself as "language- and country-agnostic", and
   the defaults lean **Danish/European**, not American: a 2-page CV, "CV" rather than
   "resume", Jobindex as the example board, the Danish IDA salary workbook, A/S and ApS
   legal suffixes, "Med venlig hilsen" as the example foreign sign-off.
2. **There is no US employment law content at all.** A grep for H-1B, green card, EEO,
   veteran, disability, at-will, 401(k), USD, ZIP code or US state handling finds nothing.
   The only true "US-isms" are **American spelling** throughout (behavior, organize,
   program, color, specializing) and a couple of generic phrasings ("Dear Hiring Manager").
3. **There is no CAPTCHA, Cloudflare or stealth code.** Searches for captcha, cloudflare,
   turnstile, stealth and fingerprint match nothing. The closest thing is
   `tools/fetch_page.py`, a **browser-header retry for HTTP 403**: when WebFetch is refused,
   it re-requests the page with ordinary browser headers via curl. It is gated by
   `tools/robots_check.py`, refuses to run when robots.txt disallows the path, is GET-only,
   and never solves challenges. It is kept unchanged in this fork (see section 6).
4. **The framework is mostly prompts, not code.** Behaviour lives in Markdown instructions
   under `.claude/` that Claude Code follows. Python in `tools/` is deterministic helpers
   (security gates, state files, PDF checks). Job-board scrapers are **not** shipped: they
   live in a separate `community-portals` repo as Bun/TypeScript CLIs you copy in.

## 2. Core concept

You fork it, run `/setup` to turn your CV, LinkedIn export and an interview into profile
files, then use slash commands:

```
/setup -> /scrape -> /rank -> /apply -> /interview -> /outcome
            (find)   (triage)  (draft)   (prep)       (track)
```

Everything is grounded in **three fact sources**: `CLAUDE.md` (profile section),
`.claude/skills/job-application-assistant/01-candidate-profile.md`, and the master CV
`cv/main_example.tex`. Any claim in a tailored document must trace to one of them
(the "Factual Grounding Audit"). New facts the user states must be written back to `01`
in the same turn, or a later run will strip them as fabrications.

## 3. Files and what each does

### Profile and rules
| File | Role |
|---|---|
| `CLAUDE.md` | Profile placeholders filled by `/setup`; the verification checklist every CV/letter must pass (2-page CV, 1-page letter, compile with lualatex/xelatex, ATS text-layer checks). |
| `AGENTS.md` | Thin pointer for other agents (Codex, Gemini CLI): `.claude/` is the single source of truth. |
| `SETUP.md`, `README.md`, `CONTRIBUTING.md`, `SECURITY.md` | Human docs. SECURITY explains the trust boundary and the limits of the 403 retry. |

### Skill: `job-application-assistant/`
| File | Role | Country assumptions |
|---|---|---|
| `SKILL.md` | Workflow: evaluate fit, tailor CV, write letter, record, interview prep. | Trigger words include Danish "ansøgning, stilling". |
| `01-candidate-profile.md` | Structured profile; work authorisation per country. | Example lines use Denmark and the UK Graduate visa. |
| `02-behavioral-profile.md` | PI/DISC style profile. | PI (Predictive Index) is common in Denmark; neutral otherwise. |
| `03-writing-style.md` | No em-dashes, no clichés, verify company claims, "interview backtrack test". | American spelling; Danish headline example. |
| `04-job-evaluation.md` | **Eligibility gate** (citizenship, sponsorship, clearance), **permit timing gate**, **language gate**, then 5 scored dimensions (skills 30%, experience 25%, culture 15%, career 30%, location pass/fail), optional salary benchmark, company research cache (30-day TTL). | Review sites "Glassdoor, Jobindex"; relocation = automatic FAIL; nothing on UK sponsor register, graduate schemes, degree class cut-offs or online-test stages. |
| `05-cv-templates.md` | moderncv banking LaTeX, **hard 2-page limit**, relevance-weighted cutting, ATS text-layer checks, ASCII date ranges (a real Workday import failure), references section. | 2 pages is right for most UK experienced hires but **wrong for UK banking/finance graduate CVs, which are 1 page**. No A-levels/UCAS/degree class guidance. "References available upon request" line. DKK example. |
| `06-cover-letter-templates.md` | `cover.cls` XeLaTeX, 1 page, 250-300 words, salutations, "Kind regards". | Danish sign-off example; no "Yours sincerely / faithfully" rule. |
| `07-interview-prep.md` | STAR examples, tough questions, roleplay protocol. | Nothing on assessment centres, psychometric tests, HireVue, technicals, competency frameworks. |
| `08-application-forms.md` | Free-text portal fields with word/character counts. | Generic; UK forms add motivational questions, Equality monitoring, right-to-work, UCAS and A-level fields. |
| `09-web-research.md` | Trust boundary; 403 escalation order (portal CLI, WebFetch, `fetch_page.py`, WebSearch); prefer employer's own posting. | Barclays named as an example 403 site. |
| `10-echo-traps.md` | Don't copy the posting's voice words or 5+ word phrases. | Neutral. |

### Other skills
- `job-scraper/SKILL.md` + `search-queries.md`: `/scrape`. Runs any installed portal CLI under
  `.agents/skills/*/` (none shipped) or falls back to WebSearch `site:` queries; 14-day window;
  dedup via `tools/scrape_state.py` and `tools/job_key.py`; generates LinkedIn people-search
  links (links only, never scraped). Placeholders `[YOUR_JOB_BOARD]`, `[YOUR_CITY]`.
- `upskill/SKILL.md`: skill-gap heatmap and learning plan from tracked postings.

### Commands (`.claude/commands/`)
`setup`, `apply` (drafter, then a fresh `application-reviewer` agent, revise, compile, ATS check,
record row in `job_search_tracker.csv`), `rank` (parallel `posting-scorer` agents), `interview`,
`outcome` (+ follow-up drafts, never sent), `gmail-sync` (read Gmail, propose status changes,
user approves), `notion-sync`, `html-report`, `expand`, `add-portal`, `add-template`, `reset`.

### Agents (`.claude/agents/`)
`posting-fetcher`, `posting-scorer`, `application-reviewer`: read/fetch only, no Edit/Write, so
the component touching untrusted web text cannot change files.

### Tools (`tools/`, Python)
| Tool | Purpose |
|---|---|
| `posting_guard.py` | Integrity gate: strips hidden HTML/invisible characters, quotes instruction-shaped lines. Every posting goes through it. |
| `robots_check.py` | Strict robots.txt reader (longest match, Disallow wins ties, blocks `*` or `Claude-User`). |
| `fetch_page.py` | GET-only browser-header retry for 403s, robots-gated, output only to temp dir. |
| `scrape_state.py`, `rank_state.py`, `job_key.py` | Dedup state in `job_scraper/seen_jobs.json`. `rank_state.py` strips trailing country names ("Acme UK") when matching companies. |
| `verify_pdf.py`, `verify_layout.py` | Page count, text layer, ASCII dates, layout holes/orphans. |
| `html_report.py`, `report_data.py` | Offline dashboard. |
| `salary_lookup.py`, `convert_salary_excel.py` | Bring-your-own salary index; Danish suffix/character handling. |
| `security_guards.py`, `lint_skills.py`, `check_framework_version.py` | CI guards. |
| `install_portal_clis.py` | `bun install --ignore-scripts` for copied portals. |
| `upstream_triage.py`, `check_upstream_updates.py` | Keeping a fork current. |

## 4. Data flow

```
posting URL / text
   -> posting-fetcher agent (portal CLI | WebFetch | fetch_page.py | WebSearch)
   -> posting_guard.py (clean text + verdict)
   -> eligibility gate -> permit timing gate -> language gate -> 5-dimension score
   -> user says "proceed"
   -> drafter writes cv/main_<co>_<role>.tex + cover_letters/cover_<co>_<role>.tex
   -> application-reviewer agent (company research, critique, echo traps) returns edits
   -> drafter applies edits -> compile (lualatex/xelatex) -> verify_pdf/verify_layout
   -> ATS text-layer + keyword table -> checklist -> tracker row "drafted"
   -> documents/applications/<co>_<role>/job_posting.md archived
/outcome and /gmail-sync move the row: applied -> interview -> offer/rejected/...
/setup Path A later mines outcomes to calibrate 04-job-evaluation.md
```

State files: `job_search_tracker.csv`, `job_scraper/seen_jobs.json`,
`company_research/*.json`, `documents/applications/*/` (all gitignored or personal).

## 5. Every place with a country assumption (and the UK view)

| Area | What upstream assumes | UK reality (see `uk-research.md`) |
|---|---|---|
| Word "resume" | Appears only as a trigger synonym and in a Workday anecdote. | UK says CV. No change needed beyond UK files. |
| CV length | Hard 2 pages everywhere. | 2 pages normal for UK experienced hires; **1 page for banking/finance graduate CVs**. |
| CV content | Generic sections; references with contact details. | No photo, date of birth, marital status, nationality (Equality Act); A-levels with grades, UCAS points sometimes asked; degree class or predicted class (2:1); "References available on request" or omit. |
| Spelling | American (behavior, organize, program). | UK (behaviour, organise, programme, analyse, licence noun). |
| Dates | ISO in state files; `\today` in letters (babel default US-style "December 10, 2026"). | Letters: "10 December 2026". Tracker can stay ISO. |
| Currency | DKK in examples; LaTeX `\$` escape. | £ GBP, "£32,000" or "£32k"; salaries annual, often "competitive"; London weighting. |
| Cover letter | "Dear Hiring Manager", "Kind regards", 1 page. | Named person -> "Yours sincerely"; "Dear Sir or Madam" -> "Yours faithfully"; "Kind regards" acceptable for email. Many grad schemes use form questions instead of letters. |
| Work authorisation | Generic per-country line; example "United Kingdom: Graduate visa ... requires sponsorship". | Add: Skilled Worker sponsorship, Register of Licensed Sponsors check, Graduate visa length, Student visa 20h/week term-time cap, right-to-work check timing. |
| Diversity questions | None. | Equality Act monitoring forms (optional, separate from assessment); social mobility questions common in finance. |
| Job boards | Jobindex, LinkedIn, freehire. | TargetJobs, Prospects, Bright Network, Gradcracker, RateMyPlacement, eFinancialCareers, Milkround, Indeed UK, Reed, Adzuna, Civil Service Jobs, employer ATS (Workday, Oracle, Eightfold, Greenhouse, SmartRecruiters, Pinpoint). |
| Hiring process | Interview rounds only. | Online application -> psychometric tests (SHL, Cappfinity, Sova, Arctic Shores, Pymetrics/Harver) -> video interview (HireVue) -> assessment centre / superday -> offer. Rolling deadlines. |
| Timelines | Rolling, 14-day scrape window. | Graduate schemes open Aug-Nov for the following September; spring weeks Oct-Jan; off-cycle rolling. |
| Notice periods | Not modelled. | 1 month typical for juniors; statutory minimum 1 week. |
| Salary data | Danish IDA union workbook; Glassdoor. | No equivalent free index; use posting ranges, ONS ASHE, firm grad pages. Suffixes Ltd, Limited, PLC, LLP not stripped. |
| Review sites | "Glassdoor, Jobindex". | Glassdoor UK, Indeed company reviews, RateMyPlacement, TargetJobs/Times Top 100 rankings. |
| Relocation | Automatic FAIL. | Neutral; for London grad roles it's a location preference. |
| Languages | Language gate expects a Danish/English split. | Mostly English-only; useful for multilingual roles. |

## 6. Things kept exactly as they are

- `tools/fetch_page.py` and `tools/robots_check.py` (the 403 retry). Note for Roman: his own
  job agent's rules say "normal mode only", and this retry sends browser-like headers. It is
  not CAPTCHA solving or fingerprint spoofing, and it refuses whenever robots.txt says no,
  but it is the nearest thing to a bot-check workaround in the repo. The UK files do not add
  any new use of it. Decide whether to keep using it (see `uk-changes.md`).
- All Danish examples, the IDA salary converter and the language gate.
- All tests, CI and security guards.
