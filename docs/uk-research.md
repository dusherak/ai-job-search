# UK research notes (December 2026)

Collected on 10 December 2026 from public pages only: no logins, no forms, no bot-check
workarounds. **Read** means the page was opened in a browser and the text was read directly.
**Search** means the fact came from search-result summaries of the linked page and was not
read in full; check it before relying on it. Immigration figures change often, so re-check
GOV.UK before any decision.

## 1. Right to work and visas (GOV.UK)

| Topic | Finding | Source |
|---|---|---|
| Graduate visa length | **2 years if you apply on or before 31 Dec 2026; 18 months if you apply on or after 1 Jan 2027** (3 years for PhD). Cannot be extended; can switch to Skilled Worker. Fee £937 plus the health surcharge (usually £1,035 a year). For a July 2027 graduate this means **18 months**. | Read: [gov.uk/graduate-visa](https://www.gov.uk/graduate-visa) |
| Skilled Worker salary | Usual minimum is the higher of **£41,700** or the occupation's "going rate". Job must be at an eligible occupation code and the employer must be a licensed sponsor. | Read: [gov.uk/skilled-worker-visa/your-job](https://www.gov.uk/skilled-worker-visa/your-job) |
| New entrant discount | Can be paid **70% of the going rate, minimum £33,400**, if under 26, on/recently on a Student visa at degree level, on/recently on a Graduate visa, or working towards a professional qualification. Total stay on these terms capped at **4 years**, including Graduate visa time. | Read: [gov.uk/skilled-worker-visa/when-you-can-be-paid-less](https://www.gov.uk/skilled-worker-visa/when-you-can-be-paid-less) |
| Sponsor licence register | UKVI publishes a CSV (10 MB, updated most working days, last 9 Dec 2026) with columns `Organisation Name, Town/City, County, Type & Rating, Route`. Names are legal entities. The CSV link changes daily; GOV.UK's Content API gives the current one. | Read: [register page](https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers), [Content API](https://www.gov.uk/api/content/government/publications/register-of-licensed-sponsors-workers). Used by `tools/uk_sponsor_check.py`. |
| Student visa work | Work allowed depends on course and term time; the well-known limit for degree-level students is 20 hours a week in term time, full time in vacations. The overview page only says "may be able to work"; the exact rule is in the Student visa guidance. | Read: [gov.uk/student-visa](https://www.gov.uk/student-visa) (limit itself not shown on that page) |
| Right to work checks | Employers must check before employment starts: online with a share code (non-British/Irish) or original documents. For students they must see study and vacation dates. | Read: [gov.uk/check-job-applicant-right-to-work](https://www.gov.uk/check-job-applicant-right-to-work), [gov.uk/prove-right-to-work](https://www.gov.uk/prove-right-to-work) |

**What this means for the evaluation gate:** for a candidate who needs sponsorship, a UK
posting passes only if (a) the employer is on the register for Skilled Worker, (b) the role
is graduate-level and likely to clear £33,400 (new-entrant rate) and the going rate, and
(c) the posting or careers site does not say "no sponsorship". Many London finance graduate
salaries (£45k-£65k+) clear the threshold; many non-finance graduate schemes (£28k-£32k) do not.

## 2. Equality, diversity and what employers may ask

| Finding | Source |
|---|---|
| Employers must not ask about protected characteristics, marital status or children when recruiting. Health/disability questions only for job requirements, adjustments for tests/interviews, or positive action. | Read: [gov.uk/employer-preventing-discrimination/recruitment](https://www.gov.uk/employer-preventing-discrimination/recruitment) |
| Date of birth only on the application form if age is a job requirement; otherwise on a **separate equality monitoring form** not shown to selectors. | Read: same page |
| Spent convictions need not be disclosed (exceptions apply). | Read: same page |
| Social Mobility Commission recommended questions: main earner's occupation at 14, school type at 11-16, free school meal eligibility; optional parental-degree question for graduate hires. | Search: [GOV.UK SMC guidance](https://www.gov.uk/government/publications/understanding-a-workforces-socio-economic-background-for-change/simplifying-how-employers-measure-socio-economic-background-an-accompanying-report-to-new-guidance) |

Implication: a UK CV carries **no photo, date of birth, marital status, nationality or
religion**. Diversity and social-mobility questions are answered by the candidate on the form,
are optional ("prefer not to say" is always fine), and the agent must never fill them in.

## 3. Notice periods

Statutory minimum notice from an employee is **one week** after a month in the job; contracts
usually set more (a month is common for junior roles). Garden leave and restrictive covenants
are common in finance. Read: [gov.uk/handing-in-your-notice/giving-notice](https://www.gov.uk/handing-in-your-notice/giving-notice).
For a student applying for a 2027 graduate start, notice is normally not an issue.

## 4. UK CV conventions

| Finding | Source |
|---|---|
| UK says "CV"; US "résumé". Normal maximum **two A4 pages**; three only for senior/academic/medical. | Read: [Prospects - how to write a CV](https://www.prospects.ac.uk/careers-advice/cvs-and-cover-letters/how-to-write-a-cv) |
| Contact details: name, address (optional), mobile, email, LinkedIn. **Date of birth irrelevant; no photo** except acting/modelling. | Read: Prospects, same page |
| Sections: personal statement (optional), education with grades and dates (most recent first), work experience reverse-chronological, skills (languages, IT), relevant interests only, references usually omitted or "available upon request". | Read: Prospects; [TargetJobs CV FAQs](https://targetjobs.co.uk/careers-advice/cvs-applications-and-tests/how-long-should-cv-be-graduate-jobs-and-other-cv-faqs-answered) |
| Use one or two **full** pages; never one and a half. If the employer asks for one page, give one page. | Read: TargetJobs CV FAQs |
| Avoid "I" in CV bullets (repetitive, takes space). | Read: TargetJobs CV FAQs |
| Degree class optional but include it if you meet the requirement (2:1 is the usual bar). If you have a 2:2 and the role asks for a 2:1, contact the employer first. | Read: TargetJobs CV FAQs |
| Investment banking: **one page** at early career; leave out school-era achievements that don't help. TargetJobs has an IB graduate CV template. | Search: [TargetJobs IB CV](https://targetjobs.co.uk/career-sectors/investment-banking-and-investment/388424-compare-your-investment-banking-graduate-cv-to-the-competition), [TargetJobs IB template PDF](https://targetjobs.co.uk/static/4af3322cc30d737ffda3e04aba50bd41/Graduate%20investment%20banking%20CV%20template.pdf). Bright Network's IB CV guide was blocked by a bot check (section 9). |
| Prospects recommends 2.5 cm margins, 10-12 pt font, name as the title, filename like `Joe-Smith-CV`. | Read: Prospects |

Common UK additions for students: A-levels (or IB/Highers) with grades, sometimes UCAS
points; GCSE summary ("10 GCSEs A*-B including Maths and English"); predicted or expected
degree class; modules relevant to the role; societies and positions of responsibility.

## 5. Cover letters

| Finding | Source |
|---|---|
| Named contact -> "Yours sincerely"; "Dear Sir or Madam" -> "Yours faithfully". A named contact is preferred. | Search: [Prospects - cover letters](https://www.prospects.ac.uk/careers-advice/cvs-and-cover-letters/cover-letters/), [TargetJobs covering letter essentials](https://targetjobs.co.uk/careers-advice/cvs-applications-and-tests/covering-letter-essentials-graduate-vacancies) |
| 3-5 concise paragraphs, one page, formal tone. | Search: Prospects |
| Many large graduate schemes use **online application questions** ("Why this firm?", "Why this division?", 200-300 words) instead of, or as well as, a letter. | Search: [TargetJobs application forms guide](https://targetjobs.co.uk/careers-advice/applications-and-cvs/271309-the-graduates-guide-to-job-application-forms) |

UK date in a letter: "10 December 2026". Money: "£45,000". Spelling: UK English.

## 6. Hiring process: online tests, video interviews, assessment centres

| Stage | Typical providers / formats | Source |
|---|---|---|
| Online tests | Numerical, verbal and logical reasoning; situational judgement (SJT); personality questionnaires (SHL OPQ). Banking tests are most likely numerical/verbal. | Search: [TargetJobs psychometric tests](https://targetjobs.co.uk/careers-advice/cvs-applications-and-tests/psychometric-tests-what-they-are-and-why-graduates-need-know) |
| Game-based | **Arctic Shores** (about 25-30 min), Pymetrics/Harver style games; usually no second attempt. | Search: [TargetJobs game-based assessment](https://targetjobs.co.uk/careers-advice/cvs-applications-and-tests/graduate-job-hunters-guide-game-based-assessment) |
| Strengths-based | **Cappfinity** (strengths SJT plus numerical/critical thinking), used by e.g. Grant Thornton; Sova is also used in UK graduate hiring but no source was found in this pass. | Search: Bright Network Grant Thornton page (bot-checked when opened), TargetJobs listings |
| Video interview | **HireVue** pre-recorded answers, usually after tests: "phone interview or HireVue". | Search: [TargetJobs banking basics](https://targetjobs.co.uk/careers-advice/accountancy-banking-and-finance/how-get-banking-and-investment-graduate-job-basics) |
| Assessment centre / superday | Group exercise, presentation, case study, written exercise, competency and technical interviews, sometimes more tests. | Search: [TargetJobs assessment centres at investment banks](https://targetjobs.co.uk/career-sectors/investment-banking-and-investment/advice/420242-graduate-assessment-centres-at-investment-banks) |

## 7. Graduate recruitment timeline (London finance)

From TargetJobs listings and guides (Search), for the 2027 cycle:
- **Summer internships 2027** (penultimate-year students): typically open May-August 2026 and
  close October-November 2026; some close in January; many are **rolling**, so assessments start
  before the deadline and early applications have an advantage. Example deadlines seen:
  9 Oct, 31 Oct, 21 Nov, 1 Dec 2026.
- **Spring weeks / insight programmes** (first-year students): apply roughly October-January;
  example Standard Chartered Spring Insight closed 13 Nov 2026 for an April 2027 event.
- **Graduate schemes for a 2027 start**: mostly filled from the 2026 summer intern class; direct
  graduate places open from about August-September 2026 and close through the autumn and winter.
- **Off-cycle internships** (e.g. January or autumn starts) recruit on rolling timelines.

Sources: [TargetJobs investment banking internships 2027](https://targetjobs.co.uk/internships/investment-banking),
listing pages such as [Global Banking Intern UK 2027](https://targetjobs.co.uk/jobs/global-banking-intern-uk-2027-236131)
and [Spring Insight Programme 2027](https://targetjobs.co.uk/jobs/spring-insight-programme-2027-uk-254797).

## 8. Job boards and what can be read automatically

robots.txt was read on 10 Dec 2026 with plain requests (no browser headers). Only sources with
a readable robots.txt that allows the path are used by `tools/uk_jobs.py`.

| Board | robots.txt result | Used? |
|---|---|---|
| Greenhouse public API (`boards-api.greenhouse.io`) | Allows all except `/embed/` | **Yes** (employers in `uk/employers.json`) |
| Lever public API (`api.lever.co`) | Allow all | **Yes** |
| Workable widget API (`apply.workable.com`) | Allow all; answers 429 to fast calls | **Yes**, with 3 s pauses |
| Ashby (`api.ashbyhq.com`) | robots.txt returns **401** (policy unreadable); `jobs.ashbyhq.com` disallows `/api/` | No (unconfirmed) |
| SmartRecruiters API (`api.smartrecruiters.com`) | `Disallow: /` for everyone except LinkedInBot | **No** |
| TargetJobs | `Allow: /`; sitemap at `/sitemap-0.xml`, job pages carry schema.org JobPosting | **Yes**, 1 page per second, capped |
| Workday job sites (`*.myworkdayjobs.com`) | Readable where answered (e.g. Barclays: disallows only `/Private/`, `/refreshFacet/`); Workday answers **429** to repeated calls across all its employer sites | **Yes** (added 10 Dec), 5 s between firms, one 10 s retry on 429, then skipped |
| Oracle Recruiting Cloud (`*.oraclecloud.com`) | Lazard host: no robots.txt (404 = allowed). **JPMorgan host: robots.txt 403** | **Yes** for Lazard, Schroders, WTW; **JPMorgan skipped** (policy unreadable) |
| Eightfold (`*.eightfold.ai`) | Millennium and BCG hosts allow both public search APIs (`/api/pcsx/search`, `/api/apply/v2/jobs`) | **Yes** (Millennium, BCG) |
| Prospects | Allows job pages (disallows `/redirect/`, `/apply`), but vacancy lists are drawn by JavaScript and the sitemap lists only advice pages | **No**: nothing static to read (not a bot check); WebSearch `site:` fallback |
| Gradcracker | robots.txt allows job pages, but `/sitemap.xml` served a **Cloudflare "Just a moment" challenge** (10 Dec) | **No: bot check, skipped**, check by hand |
| eFinancialCareers | robots.txt disallows `/search`; the jobs sitemap served an **AWS WAF "Human Verification" page** (10 Dec) | **No: bot check, skipped**, check by hand |
| Civil Service Jobs | Allow all | Not yet (not finance-focused) |
| Indeed UK | Robots allow many paths, but Indeed's terms forbid scraping | **No**, manual only |
| Reed | `/api/` disallowed for all agents; the official API needs a free key | No (key API is Roman's call) |
| Adzuna API (`api.adzuna.com`) | `Disallow: /`; the official API needs a free key | No (same) |
| **Bright Network** | **Cloudflare "Just a moment" challenge**, robots.txt itself 403 | **No: bot check, skipped**, check by hand |
| **Milkround** | robots.txt **Access Denied** | **No**, check by hand |
| RateMyPlacement | robots.txt URL serves an HTML page (no policy) | No (unconfirmed) |
| DWP Find a Job | 503 at time of check | No |

Common ATS at London finance employers (from Roman's existing feed and public careers sites):
Workday (`myworkdayjobs.com`: Morgan Stanley, Barclays, Citi, Deutsche Bank, Moelis, PJT, Blackstone), Oracle Cloud HCM (`oraclecloud.com`: JPMorgan, Lazard, Schroders, WTW), Eightfold (`eightfold.ai`: Millennium, BCG), Greenhouse
(hedge funds, prop trading, fintech, consultancies), SmartRecruiters (e.g. Wise, Legal & General),
Pinpoint (some UK mid-size firms), Workable (smaller asset managers and advisory boutiques).
The upstream repo's `/apply` host check already knows Greenhouse, Lever, Workday, Ashby,
SmartRecruiters and Workable; Oracle, Eightfold and Pinpoint are added to the UK guidance as
known hosts to verify.

## 9. Pages skipped because of a bot check or block

- `brightnetwork.co.uk` (all pages tried, including robots.txt): Cloudflare challenge. Not opened, not retried.
- `milkround.com/robots.txt`: Access Denied.
- `adzuna.co.uk/robots.txt`: 403 (the separate API host disallows all).
- `gradcracker.com/sitemap.xml`: Cloudflare challenge (10 Dec). Not opened, not retried.
- `efinancialcareers.co.uk/gb-en-jobs-sitemap.xml`: AWS WAF "Human Verification" (10 Dec). Not opened, not retried.
- `jpmc.fa.oraclecloud.com/robots.txt`: 403, so JPMorgan's job API is not used.
- Several Workday sites (Morgan Stanley, Citi, Moelis, PJT, Blackstone and others) answered 429 "too many requests" after repeated test runs. That is rate limiting, not a bot check: the tool waits once, then skips and says so.

## 10. Instructions aimed at AI

None of the pages or repo files read during this research contained instructions aimed at an AI.
