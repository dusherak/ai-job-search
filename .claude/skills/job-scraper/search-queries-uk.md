# UK Search Queries (template for UK mode)

Starting point for a UK finance graduate search. `/setup` copies the relevant blocks into
`search-queries.md` with the user's own titles and cities; edit freely. Same structure as
`search-queries.md`: **Plain terms** feed `tools/uk_jobs.py --keywords` (comma-separated,
matched against job titles); **WebSearch-only** blocks are Google `site:` syntax for the
fallback and are never passed to a CLI.

## Sources and access (checked 10 Dec 2026, see `docs/uk-research.md` section 8)

| Source | How `/scrape` reaches it |
|---|---|
| Employer boards on Greenhouse, Lever, Workable, Workday, Oracle, Eightfold | `tools/uk_jobs.py` (public JSON APIs, robots.txt enforced). Add employers to `uk/employers.json`. Workday sites may answer 429 (busy): they are skipped and listed, so retry later. JPMorgan's Oracle host refuses robots.txt: check jpmorganchase.com/careers by hand. |
| TargetJobs | `tools/uk_jobs.py` (public sitemap + JobPosting data, 1 page/s). |
| Prospects, Civil Service Jobs | WebSearch `site:` fallback below (Prospects lists vacancies only via JavaScript). |
| Gradcracker, eFinancialCareers | Bot-checked: WebSearch `site:` fallback below, never fetch the site itself. |
| Bright Network, Milkround | Bot-checked / access denied: **check by hand**, never fetch automatically. |
| Indeed UK | Terms forbid scraping: check by hand. |
| Reed, Adzuna | Official APIs need a free key and their robots.txt disallows the API paths for crawlers; not used. |
| LinkedIn | Community `linkedin-search` portal if installed, else by hand. Never log in from the agent. |

## Seniority exclude list (uk_jobs.py --exclude)

For a student or graduate candidate, pass this on every `uk_jobs.py` call so experienced-hire
roles never reach `/rank`. Words match whole words in the title only. Remove a word if the
candidate's target titles use it.
```
senior, sr, manager, director, vice president, vp, avp, head, principal, lead, leader, partner, experienced, executive director, managing director, chief
```

## Priority 1: Front-office graduate and internship roles

#### Plain terms (uk_jobs.py)
```
investment banking analyst, summer analyst, summer internship, spring week, spring insight, off-cycle, graduate analyst, graduate programme
```

#### WebSearch-only (`site:` fallback)
```
site:gradcracker.com "graduate" finance London 2027
site:prospects.ac.uk/graduate-jobs "investment banking" London
site:efinancialcareers.co.uk "graduate" OR "analyst" London 2027
site:targetjobs.co.uk/jobs "2027" "investment banking" London
```

## Priority 2: Markets, asset management, research

#### Plain terms (uk_jobs.py)
```
markets analyst, sales and trading, trading analyst, asset management graduate, investment analyst, research analyst, quantitative analyst
```

#### WebSearch-only (`site:` fallback)
```
site:efinancialcareers.co.uk "graduate" "asset management" London
site:targetjobs.co.uk/jobs "markets" "2027" London
```

## Priority 3: Advisory, transaction services, consulting

#### Plain terms (uk_jobs.py)
```
transaction services, valuations, restructuring, deal advisory, consulting analyst, financial services consulting
```

#### WebSearch-only (`site:` fallback)
```
site:targetjobs.co.uk/jobs "deal advisory" OR "transaction services" 2027 London
site:prospects.ac.uk/graduate-jobs "consulting" London 2027
```

## Priority 4: Fintech and corporate finance

#### Plain terms (uk_jobs.py)
```
finance graduate, financial analyst, FP&A, treasury analyst, risk analyst, data analyst
```

## Location filter (London default)

- Ideal: London (City, Canary Wharf, Mayfair, Westminster)
- Acceptable: Greater London, Reading, Guildford (if the profile allows)
- Borderline: Birmingham, Bristol, Leeds, Manchester, Edinburgh, Glasgow (regional finance hubs)
- Remote-UK roles: acceptable if the profile allows

## Date and deadline notes

- Discovery window is 14 days like the default; graduate schemes stay open for weeks, so a
  role first seen earlier is kept in `seen_jobs.json` and its deadline tracked by `/rank`.
- UK graduate deadlines cluster in **October-January**; many are rolling. Flag "apply early"
  whenever a posting says applications are reviewed as they arrive.
