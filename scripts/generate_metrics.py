"""Fetch real GitHub data, then rebuild the dashboard, terrain and project list.

With GITHUB_TOKEN (GitHub Actions) it uses the GraphQL API. Without a token it reads
the public contribution calendar. If fetching fails, the existing files are kept.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

from panels import build
from theme import ROOT

USER = os.environ.get("PROFILE_USER", "arifrahady404")
DATA = ROOT / "data" / "metrics.json"
QUERY = """query($u:String!){user(login:$u){
 followers{totalCount} following{totalCount}
 contributionsCollection{
  totalCommitContributions totalIssueContributions totalPullRequestContributions
  totalPullRequestReviewContributions totalRepositoryContributions
  contributionCalendar{weeks{contributionDays{date contributionCount}}}}
 repositories(first:100,privacy:PUBLIC,ownerAffiliations:OWNER,isFork:false,
  orderBy:{field:PUSHED_AT,direction:DESC}){nodes{name description url isArchived stargazerCount forkCount
  languages(first:10){edges{size node{name}}}}}}}"""


def request(url, body=None, token=None):
    headers = {"User-Agent": USER}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if "contributions" in url:
        headers["X-Requested-With"] = "XMLHttpRequest"
    with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=30) as r:
        return r.read().decode()


def from_api(token):
    body = json.dumps({"query": QUERY, "variables": {"u": USER}}).encode()
    reply = json.loads(request("https://api.github.com/graphql", body, token))
    if reply.get("errors"):
        raise RuntimeError(reply["errors"])
    user = reply["data"]["user"]
    cal = user["contributionsCollection"]
    days = [{"date": d["date"], "count": d["contributionCount"]}
            for w in cal["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    repos, langs = [], {}
    for r in user["repositories"]["nodes"]:
        if r["name"].lower() == USER.lower():
            continue  # the profile repository is not a project
        names = [e["node"]["name"] for e in r["languages"]["edges"]]
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
        repos.append({"name": r["name"], "url": r["url"], "description": r["description"] or "",
                      "languages": names[:3], "status": "Archived" if r["isArchived"] else "Public"})
    owned = [r for r in user["repositories"]["nodes"] if r["name"].lower() != USER.lower()]
    extra = {"followers": user["followers"]["totalCount"], "following": user["following"]["totalCount"],
             "stars": sum(r["stargazerCount"] for r in owned), "forks": sum(r["forkCount"] for r in owned),
             "activity": {"commits": cal["totalCommitContributions"], "issues": cal["totalIssueContributions"],
                          "pulls": cal["totalPullRequestContributions"],
                          "reviews": cal["totalPullRequestReviewContributions"],
                          "new_repos": cal["totalRepositoryContributions"]}}
    return days, repos, langs, extra


def from_public_page():
    html = request(f"https://github.com/users/{USER}/contributions")
    cells = re.findall(r'data-date="([\d-]+)" id="([^"]+)"', html)
    tips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', html))
    if len(cells) < 360:
        raise RuntimeError("contribution calendar not recognised")
    days = []
    for date, cid in cells:
        m = re.match(r"(\d[\d,]*) contribution", tips.get(cid, ""))
        days.append({"date": date, "count": int(m.group(1).replace(",", "")) if m else 0})
    return sorted(days, key=lambda d: d["date"]), None, None, {}


def streaks(counts):
    best = run = 0
    for c in counts:
        run = run + 1 if c else 0
        best = max(best, run)
    tail = counts if counts[-1] else counts[:-1]  # today may still be empty
    current = 0
    for c in reversed(tail):
        if not c:
            break
        current += 1
    return current, best


def md(s):
    return re.sub(r"([\\`*_\[\]<>|])", r"\\\1", " ".join(s.split()))


def projects(repos):
    if repos is None:
        return
    if repos:
        rows = ["| Project | Description | Languages | Status |", "|---|---|---|---|"]
        rows += [f"| [{md(r['name'])}]({r['url']}) | {md(r['description']) or 'No description yet'} | "
                 f"{', '.join(r['languages']) or 'Not detected'} | {r['status']} |" for r in repos[:6]]
        block = "\n".join(rows)
    else:
        block = ("> No public projects yet. This space fills itself in as real repositories are published.\n>\n"
                 "> Planned areas: data analysis, scientific computing and data visualization with Python.")
    readme = ROOT / "README.md"
    old = readme.read_text()
    new = re.sub(r"(<!-- PROJECTS:START -->\n).*?(\n<!-- PROJECTS:END -->)",
                 lambda m: m.group(1) + block + m.group(2), old, flags=re.S)
    if new != old:
        readme.write_text(new)


def main():
    token = os.environ.get("GITHUB_TOKEN")
    try:
        days, repos, langs, extra = from_api(token) if token else from_public_page()
    except Exception as exc:  # keep the last good assets
        print(f"::warning::GitHub data unavailable, nothing changed: {exc}")
        return 0
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    days = [d for d in days if d["date"] <= today][-365:]
    counts = [d["count"] for d in days]
    current, longest = streaks(counts)
    m = {"user": USER, "updated": today, "total": sum(counts), "active": sum(c > 0 for c in counts),
         "current": current, "longest": longest, "repos": repos, **extra,
         "languages": langs, "days": days}

    def signature(x):
        return json.dumps([[d for d in x["days"] if d["count"]], x["repos"], x["languages"],
                           x["current"], x["longest"],
                           [x.get(k) for k in ("followers", "following", "stars", "forks", "activity")]],
                          sort_keys=True)

    if "--force" not in sys.argv and DATA.exists() and signature(json.loads(DATA.read_text())) == signature(m):
        print("No change in GitHub data.")
        return 0
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_text(json.dumps(m, indent=1) + "\n")
    build(m)
    projects(repos)
    print(f"Updated: {m['total']} contributions, {m['active']} active days.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
