"""Generate a transparent Tokyo Night contribution graph using GitHub GraphQL."""
import datetime as dt
import json
import os
import pathlib
import urllib.request
from xml.sax.saxutils import escape

end = dt.datetime.now(dt.timezone.utc)
start = end - dt.timedelta(days=29)
query = """query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) { contributionsCollection(from:$from,to:$to) {
    contributionCalendar { weeks { contributionDays { date contributionCount } } }
  } }
}"""
payload = json.dumps({"query":query,"variables":{"login":"LuoMingxiang","from":start.isoformat(),"to":end.isoformat()}}).encode()
request = urllib.request.Request("https://api.github.com/graphql", data=payload, headers={"Authorization":"Bearer "+os.environ["GH_TOKEN"],"Content-Type":"application/json","User-Agent":"profile-svg"})
with urllib.request.urlopen(request, timeout=45) as response:
    result = json.load(response)
if result.get("errors"):
    raise RuntimeError("GitHub GraphQL contribution query failed")
weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
days = sorted((d for w in weeks for d in w["contributionDays"] if start.date().isoformat() <= d["date"] <= end.date().isoformat()),key=lambda d:d["date"])
if not days:
    raise RuntimeError("No contribution calendar returned")
maximum = max(4, max(d["contributionCount"] for d in days))
maximum = ((maximum + 3) // 4) * 4
points = [(65+i*810/max(1,len(days)-1), 242-d["contributionCount"]*175/maximum) for i,d in enumerate(days)]
line = " ".join(f"{x:.2f},{y:.2f}" for x,y in points)
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="300" viewBox="0 0 900 300" role="img" aria-label="Contribution Graph">','<title>Contribution Graph</title>','<g font-family="Arial, sans-serif" fill="#a9b1d6" font-size="12">','<text x="450" y="30" text-anchor="middle" font-size="20" fill="#70a5fd" font-weight="600">Contribution Graph</text>']
for i in range(5):
    y = 242-i*175/4
    svg.append(f'<line x1="65" y1="{y}" x2="875" y2="{y}" stroke="#414868" stroke-dasharray="3 4"/><text x="52" y="{y+4}" text-anchor="end">{maximum*i//4}</text>')
svg.append(f'<polygon points="65,242 {line} {points[-1][0]:.2f},242" fill="#70a5fd" opacity="0.18"/><polyline points="{line}" stroke="#70a5fd" stroke-width="2" fill="none" stroke-linejoin="round"/>')
for i,(x,y) in enumerate(points):
    d=days[i]
    svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="#bf91f3"><title>{escape(d["date"])}: {d["contributionCount"]} contributions</title></circle>')
    if i%7==0 or i==len(days)-1 and i%7>=4:
        svg.append(f'<text x="{x:.2f}" y="264" text-anchor="middle">{escape(d["date"][5:])}</text>')
svg.append('<text x="450" y="290" text-anchor="middle">Date</text><text x="15" y="155" transform="rotate(-90 15 155)" text-anchor="middle">Contributions</text></g></svg>')
path=pathlib.Path("profile/activity-graph.svg")
path.parent.mkdir(parents=True,exist_ok=True)
path.write_text("\n".join(svg),encoding="utf-8")
