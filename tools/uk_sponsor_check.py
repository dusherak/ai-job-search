#!/usr/bin/env python3
"""Is an employer on the UK Register of Licensed Sponsors (workers)?

Reads the register that UK Visas and Immigration publishes on GOV.UK (a CSV
updated most working days). The CSV link changes each day, so it is found
through GOV.UK's public Content API for the publication page. The file is
cached in the system temp directory for 24 hours.

A match means the organisation holds a licence; it does NOT mean a given
role will be sponsored (the job must also be eligible and pay the salary
threshold - see .claude/skills/job-application-assistant/11-uk-market.md).
No match is a strong warning sign, but names on the register are legal
entity names ("Goldman Sachs International", "J.P. Morgan Securities plc"),
so check near-misses and the employer's own careers page before ruling a role
out.

Usage:
  python3 tools/uk_sponsor_check.py "Company name" [--route "Skilled Worker"] [--json] [--refresh]

Exit codes: 0 at least one licensed match on the route; 1 none; 2 could not
read the register.
"""

import argparse
import csv
import io
import json
import os
import re
import sys
import tempfile
import time
import unicodedata
import urllib.request

PAGE_API = "https://www.gov.uk/api/content/government/publications/register-of-licensed-sponsors-workers"
UA = "ai-job-search-uk/0.1 (personal job search)"
CACHE = os.path.join(tempfile.gettempdir(), "ai-job-search-uk-sponsor-register.csv")
MAX_AGE = 24 * 3600

# Legal-form and filler words dropped before comparing names.
NOISE = {"ltd", "limited", "plc", "llp", "lp", "llc", "inc", "uk", "u.k.", "group", "holdings", "holding",
         "international", "europe", "emea", "the", "and", "&", "co", "company", "services", "t/a"}


LEGAL = {"ltd", "limited", "plc", "llp", "lp", "llc", "inc", "the", "t/a"}  # legal suffixes only


def norm(name, drop=NOISE):
    plain = "".join(c for c in unicodedata.normalize("NFKD", name or "") if not unicodedata.combining(c))  # é -> e
    words = re.sub(r"[^a-z0-9& ]+", " ", plain.lower().replace(".", "")).split()
    return " ".join(w for w in words if w not in drop)


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def load_register(refresh=False):
    if refresh or not os.path.exists(CACHE) or time.time() - os.path.getmtime(CACHE) > MAX_AGE:
        meta = json.loads(_get(PAGE_API))
        urls = [a.get("url", "") for a in meta.get("details", {}).get("attachments", [])
                if a.get("url", "").lower().endswith(".csv")]
        if not urls:
            raise RuntimeError("no CSV attachment on the GOV.UK register page")
        data = _get(urls[0])
        if b"Organisation Name" not in data[:1000]:
            raise RuntimeError("the download is not the sponsor register")
        # replaced in one step: a half-written cache would answer "No" for licensed employers all day
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(CACHE))
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, CACHE)
    with open(CACHE, encoding="utf-8-sig", errors="replace") as f:
        return list(csv.DictReader(f))


def find(rows, company, route=None):
    """Rows whose normalised name contains, or is contained in, the query's."""
    q, ql = norm(company), norm(company, LEGAL)
    if not q:
        return []
    # "JPMorgan" is "J.P. Morgan" on the register: spacing is ignored for names long enough to be distinctive
    letters = ql.replace(" ", "")
    spaced = re.compile(r"\b" + (r"\s?".join(map(re.escape, letters)) if len(letters) > 5 else re.escape(ql)) + r"\b")
    out = []
    for r in rows:
        raw = r.get("Organisation Name", "")
        name, light = norm(raw), norm(raw, LEGAL)
        if not name:
            continue
        # Exact ignores Group/Holdings/UK etc., but not when that leaves a tiny word ("Man Group" -> "man").
        exact = name == q and (len(q) > 3 or light == ql)
        # Partial matching keeps those words, so "Man Group" finds "Man Group Services" but not "Man & Co".
        partial = spaced.search(light) or (len(light) > 3 and re.search(rf"\b{re.escape(light)}\b", ql))
        if (exact or partial) and (not route or route.lower() in (r.get("Route") or "").lower()):
            out.append({"name": (r.get("Organisation Name") or "").strip(), "town": (r.get("Town/City") or "").strip(),
                        "rating": (r.get("Type & Rating") or "").strip(), "route": (r.get("Route") or "").strip(),
                        "exact": bool(exact)})
    out = list({tuple(m.items()): m for m in out}.values())  # the register repeats some rows
    out.sort(key=lambda m: (not m["exact"], m["name"]))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="Check the UK Register of Licensed Sponsors")
    p.add_argument("company", help='employer name, e.g. "Goldman Sachs" (Ltd, plc, LLP etc. are ignored)')
    p.add_argument("--route", default="Skilled Worker", help='visa route to require (default: Skilled Worker; "" for any)')
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--refresh", action="store_true", help="ignore the 24h cache")
    a = p.parse_args(argv)
    try:
        rows = load_register(a.refresh)
    except Exception as e:
        print(f"uk_sponsor_check: could not read the register ({type(e).__name__}: {e})", file=sys.stderr)
        return 2
    matches = find(rows, a.company, a.route or None)
    if a.json:
        print(json.dumps({"query": a.company, "route": a.route, "matches": matches[:25]}, indent=2, ensure_ascii=False))
    elif matches:
        n = len(matches)
        verdict = "Yes" if any(m["exact"] for m in matches) else "Probably"
        print(f"{verdict}: {a.company!r} is on the UK sponsor register ({n} entr{'y' if n == 1 else 'ies'}, route: {a.route or 'any'}).")
        for m in matches[:25]:
            tag = "exact" if m["exact"] else "similar name"
            print(f"  - {m['name']}, {m['town'] or 'town not given'}  [{m['rating']}]  ({tag})")
        if n > 25:
            print(f"  ...and {n - 25} more. Use a more specific name.")
        if not any(m["exact"] for m in matches):
            print("Only similar names matched: confirm it is the same employer (legal name is in the job ad or website footer).")
    else:
        print(f"No: no entry for {a.company!r} on route {a.route or 'any'}.")
        print("Before ruling the job out, try the employer's legal entity name (job ad or website footer),"
              " e.g. \"Goldman Sachs International\".")
    return 0 if matches else 1


if __name__ == "__main__":
    sys.exit(main())
