"""Asks GitHub for the numbers behind the profile graphs and writes them to a JSON file.

Run:  python tools/github_numbers.py numbers.json [login]
Needs a token in GH_TOKEN or GITHUB_TOKEN. Standard library only.
KIT_UTC_OFFSET sets the clock the commit times are shown in (default +05:30).

What is counted ("own repositories" are public, owned by the user, not forks, and not the profile repo):
  contributions     the last year, the total the profile calendar shows to this token
  weeks             that calendar, added up week by week
  kinds             the same year split into commits, pull requests, reviews, issues, new repositories
                    and contributions in private repositories
  prs               every pull request the user has opened, by state
  repos, releases   own repositories, and releases across them
  languages         languages ordered by bytes across own repositories
  commits_by_repo   the user's commits on the default branch of each own repository, last year
  punch             those commits by weekday (Monday first) and hour
  timeline          the day each own repository was created and the day each star arrived
"""
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

MAIN = """
query($login: String!, $repos: String, $prs: String) {
  user(login: $login) {
    id
    followers { totalCount }
    open: pullRequests(states: OPEN) { totalCount }
    closed: pullRequests(states: CLOSED) { totalCount }
    merged: pullRequests(states: MERGED) { totalCount }
    contributionsCollection {
      startedAt
      totalCommitContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      totalIssueContributions
      totalRepositoryContributions
      restrictedContributionsCount
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
    repositories(first: 50, after: $repos, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        createdAt
        releases { totalCount }
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
        stargazers(first: 100) { pageInfo { hasNextPage endCursor } edges { starredAt } }
      }
    }
    pullRequests(first: 100, after: $prs, states: MERGED) {
      pageInfo { hasNextPage endCursor }
      nodes { repository { owner { login } } }
    }
  }
}
"""

STARS = """
query($login: String!, $name: String!, $after: String) {
  repository(owner: $login, name: $name) {
    stargazers(first: 100, after: $after) { pageInfo { hasNextPage endCursor } edges { starredAt } }
  }
}
"""

COMMITS = """
query($login: String!, $name: String!, $id: ID!, $since: GitTimestamp!, $after: String) {
  repository(owner: $login, name: $name) {
    defaultBranchRef {
      target {
        ... on Commit {
          history(first: 100, after: $after, since: $since, author: {id: $id}) {
            pageInfo { hasNextPage endCursor }
            nodes { committedDate }
          }
        }
      }
    }
  }
}
"""

MAX_PAGES = 50  # per repository, for stars and for commits; a page is 100 entries


def ask(token, query, variables):
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-plate"},
    )
    out, why = None, ""
    for attempt in range(4):  # GitHub now and then answers 502 or times out; try again before giving up
        if attempt:
            time.sleep(3 * attempt)
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                out = json.load(res)
        except urllib.error.HTTPError as err:
            why = f"GitHub answered {err.code}: {err.read().decode(errors='replace')[:300]}"
            if err.code in (401, 404):
                break
            continue
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            why = f"GitHub could not be reached: {err}"
            continue
        if out.get("data"):
            break
        why = f"GitHub did not answer the query: {json.dumps(out.get('errors') or out)[:500]}"
    if not out or not out.get("data"):
        raise SystemExit(why)
    if out.get("errors"):  # an answer with holes in it: the callers skip what is missing
        print(f"note: GitHub left something out: {json.dumps(out['errors'])[:500]}", file=sys.stderr)
    return out["data"]


def clock():
    """The UTC offset commit times are shown in, as (text, timezone)."""
    text = os.environ.get("KIT_UTC_OFFSET") or "+05:30"
    m = re.fullmatch(r"([+-])(\d{1,2}):?(\d{2})", text)
    if not m:
        raise SystemExit(f"KIT_UTC_OFFSET should look like +05:30, not {text!r}.")
    minutes = int(m.group(2)) * 60 + int(m.group(3))
    delta = datetime.timedelta(minutes=minutes if m.group(1) == "+" else -minutes)
    return f"{m.group(1)}{int(m.group(2)):02d}:{m.group(3)}", datetime.timezone(delta)


def all_stars(token, login, repo):
    """Every star date of one repository; the first page came with the main query."""
    page = repo["stargazers"]
    dates = [e["starredAt"] for e in page["edges"]]
    pages = 1
    while page["pageInfo"]["hasNextPage"]:
        if pages >= MAX_PAGES:
            print(f"note: {repo['name']} has more stars than {MAX_PAGES * 100}; the rest are not drawn", file=sys.stderr)
            break
        data = ask(token, STARS, {"login": login, "name": repo["name"], "after": page["pageInfo"]["endCursor"]})
        page = (data.get("repository") or {}).get("stargazers")
        if not page:
            break
        dates += [e["starredAt"] for e in page["edges"]]
        pages += 1
    return dates


def commit_times(token, login, name, user_id, since):
    """When the user's commits on the default branch of one repository were made, last year."""
    times, cursor, pages = [], None, 0
    while pages < MAX_PAGES:
        data = ask(token, COMMITS, {"login": login, "name": name, "id": user_id, "since": since, "after": cursor})
        ref = (data.get("repository") or {}).get("defaultBranchRef")
        history = ((ref or {}).get("target") or {}).get("history")
        if not history:  # an empty repository has no default branch
            return times
        times += [c["committedDate"] for c in history["nodes"]]
        pages += 1
        if not history["pageInfo"]["hasNextPage"]:
            return times
        cursor = history["pageInfo"]["endCursor"]
    print(f"note: {name} has more commits than {MAX_PAGES * 100}; the rest are not counted", file=sys.stderr)
    return times


def collect(token, login):
    repos, merged, user = [], [], None
    repo_cursor = pr_cursor = None
    more_repos = more_prs = True
    while more_repos or more_prs:
        user = ask(token, MAIN, {"login": login, "repos": repo_cursor, "prs": pr_cursor}).get("user")
        if not user:
            raise SystemExit(f"GitHub knows no user called {login}.")
        if more_repos:
            page = user["repositories"]
            repos += page["nodes"]
            more_repos, repo_cursor = page["pageInfo"]["hasNextPage"], page["pageInfo"]["endCursor"]
        if more_prs:
            page = user["pullRequests"]
            merged += page["nodes"]
            more_prs, pr_cursor = page["pageInfo"]["hasNextPage"], page["pageInfo"]["endCursor"]

    own = [r for r in repos if r["name"].lower() != login.lower()]
    year = user["contributionsCollection"]
    offset, zone = clock()

    sizes = {}
    for r in own:
        for edge in (r["languages"] or {}).get("edges") or []:
            sizes[edge["node"]["name"]] = sizes.get(edge["node"]["name"], 0) + edge["size"]

    weeks = []
    for week in year["contributionCalendar"]["weeks"]:
        days = week["contributionDays"]
        if days:
            weeks.append({"start": days[0]["date"], "count": sum(d["contributionCount"] for d in days)})

    by_repo, punch = [], [[0] * 24 for _ in range(7)]
    for r in own:
        times = commit_times(token, login, r["name"], user["id"], year["startedAt"])
        if times:
            by_repo.append([r["name"], len(times)])
        for stamp in times:
            when = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(zone)
            punch[when.weekday()][when.hour] += 1
    by_repo.sort(key=lambda item: (-item[1], item[0].lower()))

    stars = sorted(date for r in own for date in all_stars(token, login, r))
    today = datetime.datetime.now(datetime.timezone.utc)
    return {
        "login": login,
        "date": f"{today.day} {today.strftime('%b %Y')}",
        "today": today.strftime("%Y-%m-%d"),
        "contributions": year["contributionCalendar"]["totalContributions"],
        "weeks": weeks,
        "kinds": {
            "commits": year["totalCommitContributions"],
            "pull_requests": year["totalPullRequestContributions"],
            "reviews": year["totalPullRequestReviewContributions"],
            "issues": year["totalIssueContributions"],
            "new_repos": year["totalRepositoryContributions"],
            "private": year["restrictedContributionsCount"],
        },
        "prs": {
            "open": user["open"]["totalCount"],
            "merged": user["merged"]["totalCount"],
            "closed": user["closed"]["totalCount"],
            "merged_elsewhere": sum(
                1 for p in merged if p and p.get("repository") and p["repository"]["owner"]["login"].lower() != login.lower()
            ),
        },
        "repos": len(own),
        "releases": sum(r["releases"]["totalCount"] for r in own),
        "followers": user["followers"]["totalCount"],
        "languages": [name for name, _ in sorted(sizes.items(), key=lambda kv: -kv[1])],
        "commits_by_repo": by_repo,
        "punch": punch,
        "utc_offset": offset,
        "timeline": {"repos": sorted(r["createdAt"][:10] for r in own), "stars": [s[:10] for s in stars]},
    }


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GH_TOKEN or GITHUB_TOKEN.")
    login = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("GITHUB_REPOSITORY_OWNER")
    if not login:
        raise SystemExit("Give a login, or run inside GitHub Actions.")
    data = collect(token, login)
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    brief = {k: v for k, v in data.items() if k not in ("weeks", "punch", "timeline")}
    print(json.dumps(brief, indent=1))


if __name__ == "__main__":
    main()
