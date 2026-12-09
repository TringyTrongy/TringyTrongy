"""Asks GitHub for the numbers behind the profile graphs and writes them to a JSON file.

Run:  python tools/github_numbers.py numbers.json [login] [--history history.json]
Needs a token in GH_TOKEN or GITHUB_TOKEN. Standard library only.
KIT_UTC_OFFSET sets the clock the commit times are shown in (default +05:30).

The token a workflow gets may not read who starred a repository or when, only how many stars
there are. So the star line is drawn from a record this script keeps itself: --history names a
file of [day, total] pairs, which is read, given today's total if it changed, and written back.
Without that file the record starts from star_seed.json beside this script.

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
  timeline          the day each own repository was created, and the star total on each day it changed
"""
import argparse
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
        stargazerCount
      }
    }
    pullRequests(first: 100, after: $prs, states: MERGED) {
      pageInfo { hasNextPage endCursor }
      nodes { repository { owner { login } } }
    }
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


def star_record(path, total, today):
    """The star total on each day it changed, as [day, total] pairs, brought up to today."""
    seed = os.path.join(os.path.dirname(os.path.abspath(__file__)), "star_seed.json")
    points = []
    for source in (path, seed):
        if source and os.path.exists(source):
            with open(source, encoding="utf-8") as f:
                points = [[str(day), int(count)] for day, count in json.load(f).get("stars", [])]
            break
    points.sort(key=lambda p: p[0])
    if total != (points[-1][1] if points else 0):
        if points and points[-1][0] == today:
            points[-1][1] = total
        else:
            points.append([today, total])
    if path:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"stars": points}, f, indent=1)
    return points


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


def collect(token, login, history=None):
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

    if any(r is None for r in repos):  # better no picture today than a wrong count
        raise SystemExit("GitHub withheld one or more repositories; see the note above.")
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

    today = datetime.datetime.now(datetime.timezone.utc)
    stars = star_record(history, sum(r["stargazerCount"] for r in own), today.strftime("%Y-%m-%d"))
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
        "timeline": {"repos": sorted(r["createdAt"][:10] for r in own), "stars": stars},
    }


def main():
    ap = argparse.ArgumentParser(description="Write the numbers behind the profile graphs to a JSON file.")
    ap.add_argument("out", help="the JSON file to write")
    ap.add_argument("login", nargs="?", default=os.environ.get("GITHUB_REPOSITORY_OWNER"), help="the GitHub user")
    ap.add_argument("--history", metavar="FILE", help="the star record to read, bring up to today and write back")
    args = ap.parse_args()
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GH_TOKEN or GITHUB_TOKEN.")
    if not args.login:
        raise SystemExit("Give a login, or run inside GitHub Actions.")
    data = collect(token, args.login, args.history)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    brief = {k: v for k, v in data.items() if k not in ("weeks", "punch")}
    print(json.dumps(brief, indent=1))


if __name__ == "__main__":
    main()
