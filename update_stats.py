"""Draw assets/stats.svg from real GitHub data. Uses only the standard library."""
import json, os, urllib.request, datetime as dt

QUERY = """query($login:String!){user(login:$login){
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
 repositories(privacy:PUBLIC,ownerAffiliations:OWNER,first:100){totalCount nodes{stargazerCount}}}}"""

def fetch(login, token):
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    u = body["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = {d["date"]: d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]}
    repos = u["repositories"]
    return days, cal["totalContributions"], repos["totalCount"], sum(n["stargazerCount"] for n in repos["nodes"])

def render(days, total, repos, stars):
    months = {}
    for date, n in sorted(days.items()):
        months[date[:7]] = months.get(date[:7], 0) + n
    months = list(months.items())[-12:]
    top = max([n for _, n in months] + [1])
    latest = max([d for d, n in days.items() if n] or ["none"])
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 340" font-family="Segoe UI,Helvetica,Arial,sans-serif">',
         '<rect width="900" height="340" rx="16" fill="#0b0b10"/>']
    for i, (v, label) in enumerate([(total, "Contributions, last year"), (repos, "Public repositories"), (stars, "Stars")]):
        x = 30 + i * 285
        s.append(f'<rect x="{x}" y="24" width="270" height="92" rx="12" fill="#17171f"/>'
                 f'<text x="{x+135}" y="70" text-anchor="middle" font-size="34" font-weight="700" fill="#fff">{v}</text>'
                 f'<text x="{x+135}" y="98" text-anchor="middle" font-size="16" fill="#a78bfa">{label}</text>')
    s.append('<text x="30" y="150" font-size="16" fill="#93c5fd">Contributions by month (current month to date)</text>')
    for i, (m, n) in enumerate(months):
        x, h = 40 + i * 70, round(100 * n / top)
        name = dt.date.fromisoformat(m + "-01").strftime("%b %y")
        s.append(f'<rect x="{x}" y="{285-h}" width="44" height="{max(h,2)}" rx="4" fill="#8b5cf6"/>'
                 f'<text x="{x+22}" y="{277-h}" text-anchor="middle" font-size="13" fill="#fff">{n}</text>'
                 f'<text x="{x+22}" y="305" text-anchor="middle" font-size="12" fill="#b4b4c0">{name}</text>')
    s.append(f'<text x="870" y="328" text-anchor="end" font-size="11" fill="#777784">Generated from GitHub data. Latest contribution: {latest}</text></svg>')
    return "".join(s)

if __name__ == "__main__":
    svg = render(*fetch(os.environ["PROFILE_USER"], os.environ["GITHUB_TOKEN"]))
    open("assets/stats.svg", "w", encoding="utf-8").write(svg)
