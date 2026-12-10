#!/usr/bin/env python3
"""UK job search over public, unauthenticated sources (UK mode for /scrape).

Sources:
  * Employer job boards on Greenhouse, Lever and Workable, listed in
    uk/employers.json (their documented public JSON endpoints).
  * TargetJobs, the UK graduate board, via its public sitemap plus the
    schema.org JobPosting data on each job page.

Rules this tool keeps, on purpose:
  * robots.txt is read with this tool's own honest user agent before any host is
    used, and the source is skipped when the file is unreadable or disallows the
    path. There is no browser-header fallback, no proxy, no CAPTCHA or bot-check
    handling: a host that refuses is skipped and reported.
  * GET only, no login, no API keys, small pauses between TargetJobs pages.
  * Output is untrusted third-party data: run it through tools/posting_guard.py
    before evaluating any posting.

Usage:
  python3 tools/uk_jobs.py search [--keywords "analyst,graduate"] [--location london]
                                  [--days 14] [--source ats|targetjobs|all]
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
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from robots_check import allowed, is_robots_body  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EMPLOYERS = ROOT / "uk" / "employers.json"
UA = "ai-job-search-uk/0.1 (personal job search; respects robots.txt)"
TIMEOUT = 30
_robots_cache = {}


def get(url):
    """GET a URL with the honest UA. Returns (status, text)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json, text/html;q=0.9, */*;q=0.5"})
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
        try:
            code, text = get(base + "/robots.txt")
        except Exception as e:  # network error: treat as unconfirmed
            code, text = None, type(e).__name__
        _robots_cache[base] = (code, text)
    code, text = _robots_cache[base]
    if code == 404:
        return True, "no robots.txt"
    if code != 200 or not is_robots_body(text):
        return False, f"robots.txt unreadable ({code})"
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    if not allowed(text, "ai-job-search-uk", path):
        return False, "robots.txt disallows " + path
    return True, "allowed"


def fetch_json(url, skipped, label):
    ok, why = robots_ok(url)
    if not ok:
        skipped.append({"source": label, "reason": why})
        return None
    try:
        code, text = get(url)
    except Exception as e:
        skipped.append({"source": label, "reason": type(e).__name__})
        return None
    if code != 200:
        skipped.append({"source": label, "reason": f"HTTP {code}"})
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
    if isinstance(value, (int, float)):  # Lever: epoch milliseconds
        return dt.datetime.fromtimestamp(value / 1000, dt.timezone.utc).date().isoformat()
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


ATS = {"greenhouse": greenhouse, "lever": lever, "workable": workable}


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
        skipped.append({"source": "targetjobs", "reason": f"{len(todo) - max_pages} pages over --max-pages not read"})
    todo = todo[:max_pages]
    for n, url in enumerate(todo, 1):
        progress(f"TargetJobs: reading page {n}/{len(todo)}")
        ok, why = robots_ok(url)
        if not ok:
            continue
        time.sleep(1)  # be gentle: one page a second
        try:
            code, html = get(url)
        except Exception:
            continue
        rec = parse_jobposting(html) if code == 200 else None
        if rec and rec["title"]:
            yield dict(rec, url=url, portal="targetjobs")


def progress(msg):
    """One updating status line on an interactive terminal; silent when piped."""
    if sys.stderr.isatty():
        print(f"\r\033[K{msg}", end="", file=sys.stderr, flush=True)


def matches(text, keywords):
    text = (text or "").lower()
    return not keywords or any(k in text for k in keywords)


def in_location(job, location):
    loc = (job.get("location") or "").lower()
    return not location or location in loc or (not loc and job["portal"] == "targetjobs")


def search(args):
    keywords = [k.strip().lower() for k in args.keywords.split(",") if k.strip()]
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
            for j in fn(e["company"], e["slug"], skipped):
                if matches(j["title"], keywords) and in_location(j, location):
                    results.append(j)
    if args.source in ("targetjobs", "all"):
        for j in targetjobs(keywords, args.days, args.max_pages, skipped):
            if in_location(j, location) and (not j["deadline"] or j["deadline"] >= dt.date.today().isoformat()):
                results.append(j)
    # 14-day window, like /scrape; undated postings are kept and flagged by /scrape as "date unknown"
    results = [j for j in results if not j["date"] or j["date"] >= cutoff]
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
