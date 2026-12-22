#!/usr/bin/env python3
"""UK job search over public, unauthenticated sources (UK mode for /scrape).

Sources:
  * Employer job boards on Greenhouse, Lever, Workable, Workday, Oracle
    Recruiting Cloud and Eightfold, listed in uk/employers.json (the public JSON endpoints each
    employer's own careers page calls; Workday's search is a JSON POST).
  * TargetJobs, the UK graduate board, via its public sitemap plus the
    schema.org JobPosting data on each job page.

Rules this tool keeps, on purpose:
  * robots.txt is read with this tool's own honest user agent before any host is
    used, and the source is skipped when the file is unreadable or disallows the
    path. There is no browser-header fallback, no proxy, no CAPTCHA or bot-check
    handling: a host that refuses is skipped and reported.
  * No login, no API keys, no cookies. GET everywhere except Workday's public
    job search (a POST, like its own careers page). Small pauses between pages.
  * Output is untrusted third-party data: run it through tools/posting_guard.py
    before evaluating any posting.

Usage:
  python3 tools/uk_jobs.py search [--keywords "analyst,graduate"] [--location london]
                                  [--exclude "senior,director"] [--days 14]
                                  [--source ats|targetjobs|all]
                                  [--max-pages 150] [--format json|table]

Output (json): {"results": [{title, company, location, date, deadline, url, portal}],
                "skipped": [{source, reason}]}
Exit codes: 0 ok (even with skipped sources), 2 usage error.
"""

import argparse
import datetime as dt
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from robots_check import allowed, is_robots_body  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EMPLOYERS = ROOT / "uk" / "employers.json"
UA = "ai-job-search-uk/0.1 (personal job search; respects robots.txt)"
TIMEOUT = 30
_robots_cache = {}


def get(url, body=None):
    """GET (or JSON POST when body is given) with the honest UA. Returns (status, text)."""
    headers = {"User-Agent": UA, "Accept": "application/json, text/html;q=0.9, */*;q=0.5"}
    data = None
    if body is not None:
        data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read(20_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""


def robots_ok(url):
    """(ok, reason). A 404 robots.txt is permission; any other failure is not."""
    parts = urlsplit(url)
    base = f"{parts.scheme}://{parts.netloc}"
    if base not in _robots_cache:
        code, text = None, ""
        for attempt in range(2):  # a 429 (busy) gets one polite retry after 10 s, then the host is skipped
            try:
                code, text = get(base + "/robots.txt")
            except Exception as e:  # network error: treat as unconfirmed
                code, text = None, type(e).__name__
            if code != 429 or attempt:
                break
            time.sleep(10)
        _robots_cache[base] = (code, text)
    code, text = _robots_cache[base]
    if code == 404:
        return True, "no robots.txt"
    if code == 429:
        return False, "site busy (HTTP 429); try again later"
    if code != 200 or not is_robots_body(text):
        return False, f"robots.txt unreadable ({code or 'no answer'})"
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    if not allowed(text, "ai-job-search-uk", path):
        return False, "robots.txt disallows " + path
    return True, "allowed"


def fetch_json(url, skipped, label, body=None):
    ok, why = robots_ok(url)
    if not ok:
        skipped.append({"source": label, "reason": why})
        return None
    try:
        code, text = get(url, body)
    except Exception as e:
        skipped.append({"source": label, "reason": type(e).__name__})
        return None
    if code != 200:
        why = "site busy (HTTP 429); try again later" if code == 429 else f"HTTP {code}"
        skipped.append({"source": label, "reason": why})
        return None
    try:
        return json.loads(text)
    except ValueError:
        skipped.append({"source": label, "reason": "not JSON (bot check or changed API)"})
        return None


def iso(value):
    """Anything date-like -> YYYY-MM-DD, or None."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):  # Lever sends epoch milliseconds, Eightfold epoch seconds
        secs = value / 1000 if value > 1e11 else value
        try:
            return dt.datetime.fromtimestamp(secs, dt.timezone.utc).date().isoformat()
        except (ValueError, OverflowError, OSError):  # a nonsense number is an unknown date
            return None
    m = re.match(r"(\d{4}-\d{2}-\d{2})", str(value))
    return m.group(1) if m else None


def greenhouse(company, slug, skipped):
    d = fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", skipped, f"greenhouse:{slug}")
    for j in (d or {}).get("jobs", []):
        yield {"title": j.get("title"), "company": company, "location": (j.get("location") or {}).get("name", ""),
               "date": iso(j.get("first_published") or j.get("updated_at")), "deadline": None,
               "url": j.get("absolute_url"), "portal": "greenhouse"}


def lever(company, slug, skipped):
    d = fetch_json(f"https://api.lever.co/v0/postings/{slug}?mode=json", skipped, f"lever:{slug}")
    for j in d or []:
        cats = j.get("categories") or {}
        yield {"title": j.get("text"), "company": company,
               "location": "; ".join(cats.get("allLocations") or [cats.get("location") or ""]),
               "date": iso(j.get("createdAt")), "deadline": None, "url": j.get("hostedUrl"), "portal": "lever"}


def workable(company, slug, skipped):
    time.sleep(3)  # Workable answers 429 to quick successive calls
    d = fetch_json(f"https://apply.workable.com/api/v1/widget/accounts/{slug}", skipped, f"workable:{slug}")
    for j in (d or {}).get("jobs", []):
        loc = ", ".join(filter(None, [j.get("city"), j.get("country")]))
        yield {"title": j.get("title"), "company": company, "location": loc,
               "date": iso(j.get("published_on") or j.get("created_at")), "deadline": None,
               "url": j.get("url") or j.get("shortlink"), "portal": "workable"}


def workday_date(text, today=None):
    """Workday's 'Posted Today' / 'Posted 3 Days Ago' / '30+ Days Ago' -> YYYY-MM-DD, or None."""
    today = today or dt.date.today()
    t = (text or "").lower()
    if "today" in t:
        return today.isoformat()
    if "yesterday" in t:
        return (today - dt.timedelta(days=1)).isoformat()
    m = re.search(r"(\d+)\+? days?", t)
    return (today - dt.timedelta(days=int(m.group(1)))).isoformat() if m else None


def workday(company, url, skipped, pages=10):
    """url: the careers site, e.g. https://barclays.wd3.myworkdayjobs.com/External_Career_Site_Barclays"""
    u = urlsplit(url)
    parts = [x for x in u.path.split("/") if x]
    if "myworkdaysite.com" in u.netloc:  # wd1.myworkdaysite.com/recruiting/<tenant>/<site>
        tenant, site = parts[1], parts[2]
    else:  # <tenant>.wdN.myworkdayjobs.com/<site>
        tenant, site = u.netloc.split(".")[0], parts[-1]
    api = f"https://{u.netloc}/wday/cxs/{tenant}/{site}/jobs"
    time.sleep(5)  # Workday rate-limits across all its employer sites (HTTP 429)
    for page in range(pages):
        d = fetch_json(api, skipped, f"workday:{company}",
                       {"limit": 20, "offset": page * 20, "searchText": "London", "appliedFacets": {}})
        posts = (d or {}).get("jobPostings", [])
        for j in posts:
            yield {"title": j.get("title"), "company": company, "location": j.get("locationsText") or "",
                   "date": workday_date(j.get("postedOn")), "deadline": None,
                   "url": f"https://{u.netloc}/{'/'.join(parts)}{j.get('externalPath', '')}", "portal": "workday"}
        if len(posts) < 20 or (page + 1) * 20 >= (d or {}).get("total", 0):
            return
        time.sleep(1)


def oracle(company, spec, skipped, pages=8):
    """spec: 'https://<host>|<siteNumber>', e.g. 'https://icbpjb.fa.ocs.oraclecloud.com|LazardProfessionalCareers'"""
    host, site = spec.split("|")
    for page in range(pages):
        finder = f"findReqs;siteNumber={site},keyword=London,limit=25,offset={page * 25},sortBy=POSTING_DATES_DESC"
        d = fetch_json(f"{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true"
                       f"&expand=requisitionList.secondaryLocations&finder={quote(finder, safe=';=,')}",
                       skipped, f"oracle:{company}")
        items = (d or {}).get("items") or [{}]
        reqs = items[0].get("requisitionList") or []
        for q in reqs:
            locs = [q.get("PrimaryLocation") or ""] + [x.get("Name", "") for x in q.get("secondaryLocations") or []]
            yield {"title": q.get("Title"), "company": company, "location": ", ".join(filter(None, locs)),
                   "date": iso(q.get("PostedDate")), "deadline": None,
                   "url": f"{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{q.get('Id')}", "portal": "oracle"}
        if len(reqs) < 25:
            return
        time.sleep(1)


def eightfold(company, spec, skipped, pages=10):
    """spec: 'https://<tenant>.eightfold.ai|<domain>', e.g. 'https://mlp.eightfold.ai|mlp.com'.
    Tenants run one of two public search APIs; the newer one is tried first."""
    host, domain = spec.split("|")
    probe = []  # a failure on the first API is not reported if the second one works
    first = fetch_json(f"{host}/api/pcsx/search?domain={domain}&query=&location=London&start=0&sort_by=timestamp",
                       probe, f"eightfold:{company}")
    if first is not None and (first.get("data") or {}).get("positions") is not None:
        for start in range(0, pages * 10, 10):
            d = first if start == 0 else fetch_json(
                f"{host}/api/pcsx/search?domain={domain}&query=&location=London&start={start}&sort_by=timestamp",
                skipped, f"eightfold:{company}")
            pos = ((d or {}).get("data") or {}).get("positions") or []
            for q in pos:
                yield {"title": q.get("name"), "company": company, "location": "; ".join(q.get("locations") or []),
                       "date": iso(q.get("postedTs")), "deadline": None,
                       "url": f"{host}/careers/job/{q.get('id')}", "portal": "eightfold"}
            if len(pos) < 10:
                return
            time.sleep(1)
        return
    for start in range(0, pages * 10, 10):
        d = fetch_json(f"{host}/api/apply/v2/jobs?domain={domain}&location=London&start={start}&num=10&sort_by=timestamp",
                       skipped, f"eightfold:{company}")
        pos = (d or {}).get("positions") or []
        for q in pos:
            yield {"title": q.get("name"), "company": company, "location": q.get("location") or "",
                   "date": iso(q.get("t_create")), "deadline": None,
                   "url": q.get("canonicalPositionUrl") or f"{host}/careers/job/{q.get('id')}", "portal": "eightfold"}
        if len(pos) < 10:
            return
        time.sleep(1)


ATS = {"greenhouse": greenhouse, "lever": lever, "workable": workable, "workday": workday, "oracle": oracle,
       "eightfold": eightfold}


def parse_jobposting(html):
    """First schema.org JobPosting in a page -> dict, or None."""
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            d = json.loads(m.group(1))
        except ValueError:
            continue
        for item in d if isinstance(d, list) else [d]:
            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                locs = item.get("jobLocation") or []
                places = []
                for loc in locs if isinstance(locs, list) else [locs]:
                    a = loc.get("address") if isinstance(loc, dict) else None
                    a = a[0] if isinstance(a, list) and a else a
                    if isinstance(a, dict):
                        places.append(", ".join(filter(None, [a.get("addressLocality"), a.get("addressRegion")])))
                org = item.get("hiringOrganization") or {}
                org = org[0] if isinstance(org, list) and org else org
                return {"title": item.get("title", ""), "company": org.get("name", "") if isinstance(org, dict) else "",
                        "location": "; ".join(p for p in places if p), "date": iso(item.get("datePosted")),
                        "deadline": iso(item.get("validThrough"))}
    return None


def targetjobs(keywords, days, max_pages, skipped):
    sitemap = "https://targetjobs.co.uk/sitemap-0.xml"
    ok, why = robots_ok(sitemap)
    if not ok:
        skipped.append({"source": "targetjobs", "reason": why})
        return
    try:
        code, xml = get(sitemap)
    except Exception as e:
        skipped.append({"source": "targetjobs", "reason": type(e).__name__})
        return
    if code != 200:
        skipped.append({"source": "targetjobs", "reason": f"sitemap HTTP {code}"})
        return
    cutoff = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    todo = [u for u, lastmod in re.findall(r"<loc>(https://targetjobs\.co\.uk/jobs/[^<]+)</loc>\s*<lastmod>([^<]+)", xml)
            if lastmod[:10] >= cutoff and matches(u.rsplit("/", 1)[-1].replace("-", " "), keywords)]
    # newest first: TargetJobs job URLs end in an increasing numeric id
    todo.sort(key=lambda u: -int(re.search(r"-(\d+)$", u).group(1)) if re.search(r"-(\d+)$", u) else 0)
    if len(todo) > max_pages:
        skipped.append({"source": "targetjobs",
                        "reason": f"{len(todo) - max_pages} older matching pages not read (raise --max-pages to read more)"})
    todo, failed = todo[:max_pages], 0
    for n, url in enumerate(todo, 1):
        progress(f"TargetJobs: reading page {n}/{len(todo)}")
        ok, why = robots_ok(url)
        if not ok:
            failed += 1
            continue
        time.sleep(1)  # be gentle: one page a second
        try:
            code, html = get(url)
            rec = parse_jobposting(html) if code == 200 else None
        except Exception:
            rec = None
        if rec and rec["title"]:
            yield dict(rec, url=url, portal="targetjobs")
        else:
            failed += 1
    if failed:
        skipped.append({"source": "targetjobs", "reason": f"{failed} of {len(todo)} job pages could not be read"})


def progress(msg):
    """One updating status line on an interactive terminal; silent when piped."""
    if sys.stderr.isatty():
        print(f"\r\033[K{msg}", end="", file=sys.stderr, flush=True)


def matches(text, keywords):
    text = (text or "").lower()
    return not keywords or any(k in text for k in keywords)


def stale_intake(title, year=None):
    """True when the latest year in the title is already past, e.g. 'Graduates (2021 Summer intake)'.
    '2026/27' runs into 2027."""
    year = year or dt.date.today().year
    years = []
    for y, end in re.findall(r"\b(20\d\d)(?:\s*[/\u2013-]\s*(?:20)?(\d\d))?\b", title or ""):
        years += [int(y)] + ([int(y) + 1] if end and int(end) == (int(y) + 1) % 100 else [])
    return bool(years) and max(years) < year


def excluded(title, words):
    """True when the title contains any exclude word as a whole word ("lead" not in "Leadership")."""
    t = (title or "").lower()
    return any(re.search(rf"\b{re.escape(w)}\b", t) for w in words)


AREAS = {"london": ("london", "canary wharf")}  # employers often name the site, not the city


def in_location(job, location):
    loc = (job.get("location") or "").lower()
    if not location or any(a in loc for a in AREAS.get(location, (location,))):
        return True
    if not loc and job["portal"] == "targetjobs":
        return True
    # Workday shows "3 Locations" for multi-site roles; the search itself already asked for the location
    return job["portal"] == "workday" and re.fullmatch(r"\d+ locations", loc) is not None


def safely(jobs, source, skipped):
    """Yield a source's jobs; an unexpected reply ends that source only, and is reported."""
    try:
        yield from jobs
    except Exception as e:
        skipped.append({"source": source, "reason": f"unexpected reply ({type(e).__name__}); jobs from it may be missing"})


def search(args):
    keywords = [k.strip().lower() for k in args.keywords.split(",") if k.strip()]
    exclude = [k.strip().lower() for k in args.exclude.split(",") if k.strip()]
    location = args.location.strip().lower()
    cutoff = (dt.date.today() - dt.timedelta(days=args.days)).isoformat()
    results, skipped = [], []
    if args.source in ("ats", "all"):
        employers = json.loads(EMPLOYERS.read_text(encoding="utf-8")) if EMPLOYERS.exists() else []
        for n, e in enumerate(employers, 1):
            progress(f"Employer boards: {n}/{len(employers)} {e.get('company', '')}")
            fn = ATS.get(e.get("ats"))
            if not fn:
                skipped.append({"source": e.get("company", "?"), "reason": f"unsupported ats {e.get('ats')!r}"})
                continue
            for j in safely(fn(e["company"], e["slug"], skipped), f"{e['ats']}:{e['company']}", skipped):
                if matches(j["title"], keywords) and in_location(j, location):
                    results.append(j)
    if args.source in ("targetjobs", "all"):
        for j in safely(targetjobs(keywords, args.days, args.max_pages, skipped), "targetjobs", skipped):
            if in_location(j, location) and (not j["deadline"] or j["deadline"] >= dt.date.today().isoformat()):
                results.append(j)
    # 14-day window, like /scrape; undated postings are kept and flagged by /scrape as "date unknown"
    results = [j for j in results if (not j["date"] or j["date"] >= cutoff)
               and not excluded(j["title"], exclude) and not stale_intake(j["title"])]
    progress("")
    results.sort(key=lambda j: j["date"] or "", reverse=True)  # newest first, undated last
    seen, unique = set(), []
    for j in results:
        if j["url"] and j["url"] not in seen:
            seen.add(j["url"])
            unique.append(j)
    return {"results": unique, "skipped": skipped}


def table(out):
    """Human-readable listing: one block per role, newest first, then what was skipped."""
    res, lines = out["results"], []
    if not res:
        lines.append("No matching roles. Try fewer --keywords, a larger --days, or --location \"\".")
    for j in res:
        when = j["date"] or "date unknown"
        due = f"  ·  closes {j['deadline']}" if j.get("deadline") else ""
        lines += [f"{j['title']}", f"  {j['company']}  ·  {(j['location'] or 'location not given').strip()}  ·  posted {when}{due}",
                  f"  {j['url']}", ""]
    if res:
        lines.append(f"{len(res)} role{'s' * (len(res) != 1)} found.")
    if out["skipped"]:
        lines.append(f"\nSkipped {len(out['skipped'])} source(s) (not read, nothing worked around):")
        lines += [f"  - {s['source']}: {s['reason']}" for s in out["skipped"]]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("--keywords", default="", help="comma-separated; matched against job titles")
    s.add_argument("--exclude", default="", help='comma-separated whole words that drop a role, e.g. "senior,director"')
    s.add_argument("--location", default="london", help='text the job location must contain (default: london; "" for anywhere)')
    s.add_argument("--days", type=int, default=14, help="only roles posted in the last N days (default: 14)")
    s.add_argument("--source", choices=["ats", "targetjobs", "all"], default="all",
                   help="ats = employer boards in uk/employers.json, targetjobs = TargetJobs, all = both (default)")
    s.add_argument("--max-pages", type=int, default=150, help="cap on TargetJobs pages read, one a second (default: 150)")
    s.add_argument("--format", choices=["json", "table"], default="json",
                   help="json for /scrape (default), table to read yourself")
    args = p.parse_args(argv)
    out = search(args)
    if args.format == "json":
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print(table(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
