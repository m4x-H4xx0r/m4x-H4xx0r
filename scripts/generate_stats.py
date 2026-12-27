import html
import json
import os
import urllib.request
from pathlib import Path

OUT_DIR = Path("assets")

# ── Theme ────────────────────────────────────────────────────────────
BG = "#08080b"
PANEL = "#0e0e13"
LINE = "#23232e"
TEXT = "#e8e8f0"
MUTED = "#8a8a9c"
RED = "#ff2a4d"
CYAN = "#00e5ff"
FONT = "'JetBrains Mono','Fira Code',Consolas,Menlo,monospace"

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


def fetch_user(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-stats-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode())
    if "errors" in payload:
        raise RuntimeError(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def frame(width, height, label, title, body, css=""):
    """Shared card shell: grid, scanline, running neon border, title bar."""
    w, h = width - 2, height - 2
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(label)}">
<style>
  text {{ font-family: {FONT}; }}
  .trace {{ stroke-dasharray: 14 86; animation: trace 6s linear infinite; }}
  .scan {{ animation: scan 5s linear infinite; }}
  .in {{ animation: in .5s ease-out both; }}
  .blink {{ animation: blink 1.1s steps(1) infinite; }}
  .pulse {{ animation: pulse 2s ease-in-out infinite; }}
  @keyframes trace {{ to {{ stroke-dashoffset: -100; }} }}
  @keyframes scan {{ from {{ transform: translateY(-60px); }} to {{ transform: translateY({height}px); }} }}
  @keyframes in {{ from {{ opacity: 0; transform: translateX(-14px); }} to {{ opacity: 1; transform: translateX(0); }} }}
  @keyframes blink {{ 50% {{ opacity: 0; }} }}
  @keyframes pulse {{ 50% {{ opacity: .35; }} }}
  {css}
  @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
</style>
<defs>
  <pattern id="grid" width="22" height="22" patternUnits="userSpaceOnUse"><path d="M22 0H0V22" fill="none" stroke="#ffffff" stroke-opacity=".035"/></pattern>
  <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/><stop offset="1" stop-color="{RED}" stop-opacity=".09"/></linearGradient>
  <clipPath id="card"><rect x="1" y="1" width="{w}" height="{h}" rx="8"/></clipPath>
</defs>
<g clip-path="url(#card)">
  <rect width="{width}" height="{height}" fill="{BG}"/>
  <rect width="{width}" height="{height}" fill="url(#grid)"/>
  <rect class="scan" width="{width}" height="60" fill="url(#beam)"/>
</g>
<rect x="1" y="1" width="{w}" height="{h}" rx="8" fill="none" stroke="{LINE}" stroke-width="1.5"/>
<rect class="trace" x="1" y="1" width="{w}" height="{h}" rx="8" fill="none" stroke="{RED}" stroke-width="1.8" pathLength="100"/>
{title}
{body}
</svg>
"""


def title_bar(text, width):
    return (
        f'<circle class="pulse" cx="24" cy="27" r="4" fill="{RED}"/>'
        f'<text x="38" y="32" fill="{TEXT}" font-size="14" font-weight="700">{html.escape(text)}'
        f'<tspan class="blink" fill="{RED}">_</tspan></text>'
        f'<path d="M20 46H{width - 20}" stroke="{LINE}"/>'
    )


def render_header(username):
    name = html.escape(username)
    css = f"""
  .glitch-r {{ animation: gr 3.2s steps(1) infinite; }}
  .glitch-c {{ animation: gc 3.2s steps(1) infinite; }}
  .type {{ animation: type 2.4s steps(36) .4s both; }}
  @keyframes gr {{ 0%,100% {{ transform: translate(-2px,0); }} 86% {{ transform: translate(-9px,2px); }} 90% {{ transform: translate(5px,-2px); }} 94% {{ transform: translate(-2px,0); }} }}
  @keyframes gc {{ 0%,100% {{ transform: translate(2px,0); }} 86% {{ transform: translate(8px,-2px); }} 90% {{ transform: translate(-6px,2px); }} 94% {{ transform: translate(2px,0); }} }}
  @keyframes type {{ from {{ width: 0; }} to {{ width: 600px; }} }}
"""
    big = f'x="425" y="92" text-anchor="middle" font-size="52" font-weight="800"'
    body = f"""<text class="glitch-r" {big} fill="{RED}" opacity=".85">{name}</text>
<text class="glitch-c" {big} fill="{CYAN}" opacity=".7">{name}</text>
<text {big} fill="#ffffff">{name}</text>
<clipPath id="typing"><rect class="type" x="125" y="112" width="600" height="28"/></clipPath>
<text clip-path="url(#typing)" x="425" y="131" text-anchor="middle" font-size="15" fill="{MUTED}"><tspan fill="{RED}">$</tspan> fullstack developer // linux tinkerer<tspan class="blink" fill="{RED}"> █</tspan></text>"""
    return frame(850, 170, f"{username}, Fullstack Developer", "", body, css)


def render_stats(username, user):
    contrib = user["contributionsCollection"]
    rows = [
        ("Stars earned", sum(r["stargazerCount"] for r in user["repositories"]["nodes"])),
        ("Commits (1y)", contrib["totalCommitContributions"] + contrib["restrictedContributionsCount"]),
        ("Pull requests", user["pullRequests"]["totalCount"]),
        ("Issues", user["issues"]["totalCount"]),
        ("Contributions (1y)", contrib["contributionCalendar"]["totalContributions"]),
    ]
    body = []
    for i, (label, value) in enumerate(rows):
        y = 76 + i * 30
        body.append(
            f'<g class="in" style="animation-delay:{.2 + i * .15:.2f}s">'
            f'<text x="24" y="{y}" font-size="13" fill="{TEXT}"><tspan fill="{RED}">&gt; </tspan>{label}</text>'
            f'<path d="M210 {y - 4}H360" stroke="{MUTED}" stroke-opacity=".4" stroke-dasharray="2 5"/>'
            f'<text x="436" y="{y}" font-size="16" font-weight="800" text-anchor="end" fill="{CYAN}">{value:,}</text>'
            f"</g>"
        )
    return frame(460, 220, f"{username} GitHub stats", title_bar(f"{username}@github:~/stats", 460), "\n".join(body))


def render_languages(user):
    totals, colors = {}, {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            totals[name] = totals.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or CYAN

    grand = sum(totals.values()) or 1
    # Top 8, skipping anything that would display as 0.0%
    top = [
        (n, s) for n, s in sorted(totals.items(), key=lambda x: x[1], reverse=True)
        if s / grand >= 0.0005
    ][:8]
    shown = sum(s for _, s in top) or 1

    x = 24.0
    segments, legend = [], []
    for i, (name, size) in enumerate(top):
        seg = size / shown * 412
        color = colors[name]
        segments.append(f'<rect x="{x:.1f}" y="62" width="{seg:.1f}" height="10" fill="{color}"/>')
        x += seg

        lx, ly = 24 + (i % 2) * 216, 106 + (i // 2) * 29
        legend.append(
            f'<g class="in" style="animation-delay:{.4 + i * .12:.2f}s">'
            f'<rect x="{lx}" y="{ly - 9}" width="8" height="8" fill="{color}"/>'
            f'<text x="{lx + 17}" y="{ly}" font-size="13" fill="{TEXT}">{html.escape(name)}</text>'
            f'<text x="{lx + 190}" y="{ly}" font-size="13" text-anchor="end" fill="{MUTED}">{size / shown * 100:.1f}%</text>'
            f"</g>"
        )

    css = """
  .grow { animation: grow 1.6s cubic-bezier(.2,.8,.2,1) .2s both; }
  .shine { animation: shine 3.5s ease-in-out 2s infinite both; }
  @keyframes grow { from { width: 0; } to { width: 412px; } }
  @keyframes shine { from { transform: translateX(-60px); } 60%, to { transform: translateX(460px); } }
"""
    body = f"""<clipPath id="bar"><rect class="grow" x="24" y="62" width="412" height="10" rx="2"/></clipPath>
<rect x="24" y="62" width="412" height="10" rx="2" fill="{PANEL}"/>
<g clip-path="url(#bar)">{"".join(segments)}<rect class="shine" x="0" y="62" width="34" height="10" fill="#ffffff" opacity=".45" transform="translate(-60 0)"/></g>
{"".join(legend)}"""
    return frame(460, 220, "Top languages", title_bar("top_languages.log", 460), body, css)


def render_heading(word, number):
    """Animated section divider, used in place of a plain Markdown heading."""
    text = word.upper()
    css = """
  .glitch-r { animation: gr 3.6s steps(1) infinite; }
  .glitch-c { animation: gc 3.6s steps(1) infinite; }
  .flow { animation: flow 1.2s linear infinite; }
  @keyframes gr { 0%,100% { transform: translate(-1.5px,0); } 84% { transform: translate(-6px,1px); } 89% { transform: translate(4px,-1px); } 94% { transform: translate(-1.5px,0); } }
  @keyframes gc { 0%,100% { transform: translate(1.5px,0); } 84% { transform: translate(6px,-1px); } 89% { transform: translate(-4px,1px); } 94% { transform: translate(1.5px,0); } }
  @keyframes flow { to { transform: translateX(24px); } }
"""
    style = 'x="62" y="33" font-size="22" font-weight="800" letter-spacing="5"'
    start = 82 + len(text) * 19
    slashes = "".join(f"M{x} 32l10-16" for x in range(start - 24, 750, 24))
    body = f"""<path d="M1 1H40L26 51H1Z" fill="{RED}"/>
<text class="glitch-r" {style} fill="{RED}">{text}</text>
<text class="glitch-c" {style} fill="{CYAN}" opacity=".8">{text}</text>
<text {style} fill="#ffffff">{text}</text>
<clipPath id="lane"><rect x="{start}" y="10" width="{750 - start}" height="30"/></clipPath>
<g clip-path="url(#lane)"><path class="flow" d="{slashes}" stroke="{RED}" stroke-width="2" stroke-opacity=".55"/></g>
<text x="826" y="31" text-anchor="end" font-size="13" fill="{MUTED}">// {number:02d}<tspan class="blink" fill="{RED}">_</tspan></text>"""
    return frame(850, 52, word, "", body, css)


def write_all(username, user):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cards = {
        "header.svg": render_header(username),
        "stats.svg": render_stats(username, user),
        "top-langs.svg": render_languages(user),
        "heading-stack.svg": render_heading("Stack", 1),
        "heading-socials.svg": render_heading("Socials", 2),
        "heading-stats.svg": render_heading("Stats", 3),
    }
    for filename, svg in cards.items():
        (OUT_DIR / filename).write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    login = os.environ["GITHUB_USERNAME"]
    write_all(login, fetch_user(login, os.environ["GITHUB_TOKEN"]))
