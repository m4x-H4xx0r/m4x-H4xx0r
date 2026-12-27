import html
import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ["GITHUB_USERNAME"]
TOKEN = os.environ["GITHUB_TOKEN"]
OUT_DIR = Path("assets")
OUT_DIR.mkdir(parents=True, exist_ok=True)

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    pullRequests {
      totalCount
    }
    issues {
      totalCount
    }
  }
}
"""

req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode(),
    headers={
        "Authorization": f"bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "profile-stats-generator",
    },
)

with urllib.request.urlopen(req, timeout=30) as resp:
    payload = json.loads(resp.read().decode())

if "errors" in payload:
    raise RuntimeError(f"GraphQL error: {payload['errors']}")

user = payload["data"]["user"]
contrib = user["contributionsCollection"]
repos = user["repositories"]["nodes"]

stars = sum(r["stargazerCount"] for r in repos)
commits = (
    contrib["totalCommitContributions"]
    + contrib["restrictedContributionsCount"]
)
prs = user["pullRequests"]["totalCount"]
issues = user["issues"]["totalCount"]
contribs_year = contrib["contributionCalendar"]["totalContributions"]

stats_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="460" height="195" viewBox="0 0 460 195" role="img" aria-label="{html.escape(USERNAME)} GitHub Stats">
  <rect width="460" height="195" rx="10" fill="#1c1917" />
  <text x="24" y="38" fill="#ffffff" font-family="system-ui, -apple-system, sans-serif" font-size="18" font-weight="700">{html.escape(USERNAME)}'s GitHub Stats</text>
  <g fill="#ffffff" font-family="system-ui, -apple-system, sans-serif" font-size="14">
    <text x="24" y="74"><tspan fill="#0891b2" font-weight="700">★</tspan> Total Stars Earned: <tspan font-weight="700">{stars}</tspan></text>
    <text x="24" y="102"><tspan fill="#0891b2" font-weight="700">●</tspan> Total Commits (1y): <tspan font-weight="700">{commits}</tspan></text>
    <text x="24" y="130"><tspan fill="#0891b2" font-weight="700">⇄</tspan> Total PRs: <tspan font-weight="700">{prs}</tspan></text>
    <text x="24" y="158"><tspan fill="#0891b2" font-weight="700">!</tspan> Total Issues: <tspan font-weight="700">{issues}</tspan></text>
    <text x="24" y="182" fill="#a8a29e" font-size="12">Contributions (past year): {contribs_year}</text>
  </g>
</svg>
"""
(OUT_DIR / "stats.svg").write_text(stats_svg.strip() + "\n", encoding="utf-8")

lang_totals = {}
lang_colors = {}
for repo in repos:
    for edge in repo["languages"]["edges"]:
        name = edge["node"]["name"]
        color = edge["node"]["color"] or "#0891b2"
        lang_totals[name] = lang_totals.get(name, 0) + edge["size"]
        lang_colors[name] = color

top_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:8]
total_bytes = sum(size for _, size in top_langs) or 1

bar_x = 24
bar_y = 62
bar_w = 412
segments = []
legend_items = []

for idx, (name, size) in enumerate(top_langs):
    pct = (size / total_bytes) * 100
    seg_w = (size / total_bytes) * bar_w
    color = lang_colors[name]
    segments.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="10" fill="{color}" />'
    )
    bar_x += seg_w

    col = idx % 2
    row = idx // 2
    lx = 24 + col * 210
    ly = 102 + row * 24
    legend_items.append(
        f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{color}" />'
        f'<text x="{lx + 18}" y="{ly}" fill="#ffffff" font-family="system-ui, -apple-system, sans-serif" font-size="13">'
        f'{html.escape(name)} <tspan fill="#a8a29e">{pct:.1f}%</tspan></text>'
    )

langs_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="460" height="210" viewBox="0 0 460 210" role="img" aria-label="Top Languages">
  <rect width="460" height="210" rx="10" fill="#1c1917" />
  <text x="24" y="38" fill="#ffffff" font-family="system-ui, -apple-system, sans-serif" font-size="18" font-weight="700">Top Languages</text>
  <clipPath id="bar-clip">
    <rect x="24" y="62" width="412" height="10" rx="5" />
  </clipPath>
  <g clip-path="url(#bar-clip)">
    {"".join(segments)}
  </g>
  {"".join(legend_items)}
</svg>
"""
(OUT_DIR / "top-langs.svg").write_text(langs_svg.strip() + "\n", encoding="utf-8")
