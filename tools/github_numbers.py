"""Asks GitHub for the numbers on the profile plate and writes them to a JSON file.

Run:  python tools/github_numbers.py numbers.json [login]
Needs a token in GH_TOKEN or GITHUB_TOKEN. Standard library only.

What is counted:
  contributions     the last year, the total the profile calendar shows to this token
  repos             public repositories owned by the user, without forks and without the profile repo
  releases          releases across those repositories
  merged_elsewhere  merged pull requests in repositories owned by someone else
  languages         languages ordered by bytes across those repositories
"""
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

QUERY = """
query($login: String!, $repos: String, $prs: String) {
  user(login: $login) {
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(first: 100, after: $repos, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        releases { totalCount }
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
    pullRequests(first: 100, after: $prs, states: MERGED) {
      pageInfo { hasNextPage endCursor }
      nodes { repository { owner { login } } }
    }
  }
}
"""


def ask(token, variables):
    body = json.dumps({"query": QUERY, "variables": variables}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-plate"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            out = json.load(res)
    except urllib.error.HTTPError as err:
        raise SystemExit(f"GitHub answered {err.code}: {err.read().decode(errors='replace')[:300]}")
    if out.get("errors") or not (out.get("data") or {}).get("user"):
        raise SystemExit(f"GitHub did not answer the query: {json.dumps(out.get('errors') or out)[:500]}")
    return out["data"]["user"]


def collect(token, login):
    repos, merged, contributions = [], [], None
    repo_cursor = pr_cursor = None
    more_repos = more_prs = True
    while more_repos or more_prs:
        user = ask(token, {"login": login, "repos": repo_cursor, "prs": pr_cursor})
        contributions = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        if more_repos:
            page = user["repositories"]
            repos += page["nodes"]
            more_repos, repo_cursor = page["pageInfo"]["hasNextPage"], page["pageInfo"]["endCursor"]
        if more_prs:
            page = user["pullRequests"]
            merged += page["nodes"]
            more_prs, pr_cursor = page["pageInfo"]["hasNextPage"], page["pageInfo"]["endCursor"]

    own = [r for r in repos if r["name"].lower() != login.lower()]
    sizes = {}
    for r in own:
        for edge in (r["languages"] or {}).get("edges") or []:
            sizes[edge["node"]["name"]] = sizes.get(edge["node"]["name"], 0) + edge["size"]
    today = datetime.datetime.now(datetime.timezone.utc)
    return {
        "login": login,
        "contributions": contributions,
        "repos": len(own),
        "releases": sum(r["releases"]["totalCount"] for r in own),
        "merged_elsewhere": sum(
            1 for p in merged if p and p.get("repository") and p["repository"]["owner"]["login"].lower() != login.lower()
        ),
        "languages": [name for name, _ in sorted(sizes.items(), key=lambda kv: -kv[1])],
        "date": f"{today.day} {today.strftime('%b %Y')}",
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
        json.dump(data, f, indent=2)
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
