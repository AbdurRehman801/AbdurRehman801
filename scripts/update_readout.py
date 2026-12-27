"""Regenerate the Developer Readout card with live GitHub numbers.
Runs in GitHub Actions with the built-in token. English comments only."""
import json, os, re, urllib.request, datetime, pathlib

USER = "AbdurRehman801"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

def api(url):
    headers = {"User-Agent": "readout-updater", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    return json.loads(urllib.request.urlopen(req, timeout=30).read())

def main():
    user = api(f"https://api.github.com/users/{USER}")
    repos = user.get("public_repos", 0)
    created = user.get("created_at", "2021-03-01")[:4]

    # Contribution calendar via GraphQL (needs token)
    total, cur, longest = 0, 0, 0
    if TOKEN:
        query = {"query": """
        query($login:String!){ user(login:$login){
          contributionsCollection{ contributionCalendar{
            totalContributions
            weeks{ contributionDays{ date contributionCount } }
          } } } }""", "variables": {"login": USER}}
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps(query).encode(),
            headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "readout-updater"},
        )
        data = json.loads(urllib.request.urlopen(req, timeout=30).read())
        cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        total = cal["totalContributions"]
        days = {}
        for w in cal["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
        today = datetime.date.today()
        d = today if days.get(str(today), 0) > 0 else today - datetime.timedelta(days=1)
        while days.get(str(d), 0) > 0:
            cur += 1
            d -= datetime.timedelta(days=1)
        run = 0
        for day in sorted(days):
            run = run + 1 if days[day] > 0 else 0
            longest = max(longest, run)

    years = datetime.date.today().year - int(created)
    svg_path = pathlib.Path(__file__).resolve().parent.parent / "assets" / "readout.svg"
    svg = svg_path.read_text()

    # Replace the four big numbers in order: contributions, repositories, year, streak, longest
    numbers = [str(total), str(repos), created, str(cur), str(longest)]
    pattern = re.compile(r'(font-size="52"[^>]*>)(\d+)(</text>)')
    idx = {"i": 0}
    def repl(m):
        v = numbers[idx["i"]] if idx["i"] < len(numbers) else m.group(2)
        idx["i"] += 1
        return m.group(1) + v + m.group(3)
    svg, n = pattern.subn(repl, svg)
    svg = re.sub(r"\d+ years building", f"{years} years building", svg)
    svg_path.write_text(svg)
    print(f"updated: contributions={total} repos={repos} since={created} streak={cur} longest={longest} replaced={n}")

if __name__ == "__main__":
    main()
