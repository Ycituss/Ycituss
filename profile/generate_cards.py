#!/usr/bin/env python3
"""Generate GitHub profile cards from GitHub API. No third-party deps.

Env:
  GITHUB_TOKEN / GH_TOKEN  - token used for GraphQL calls
  CARDS_OUT_DIR            - output directory (default: script directory)
"""
from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
if not TOKEN:
    raise SystemExit("GITHUB_TOKEN / GH_TOKEN required")

API = "https://api.github.com"
USER = "Ycituss"
YEAR = "2026"
OUT = Path(os.environ.get("CARDS_OUT_DIR") or Path(__file__).resolve().parent)

QUERY = """
query {
  user(login: "Ycituss") {
    login
    name
    avatarUrl
    bio
    followers { totalCount }
    following { totalCount }
    contributionsCollection(from: "2026-01-01T00:00:00Z") {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(ownerAffiliations: OWNER, first: 100, orderBy: {field: UPDATED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        description
        createdAt
        updatedAt
        stargazers { totalCount }
        forks { totalCount }
        isFork
        primaryLanguage { name color }
        languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def graphql(query: str) -> dict:
    req = urllib.request.Request(
        API + "/graphql",
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + TOKEN,
            "Content-Type": "application/json",
            "User-Agent": "profile-cards-generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        payload = json.loads(r.read().decode("utf-8"))
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    return payload["data"]


def esc(text: str) -> str:
    return (str(text).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


data = graphql(QUERY)["user"]
cc = data["contributionsCollection"]
cal = cc["contributionCalendar"]
repos = data["repositories"]["nodes"]

metrics = [
    ("Commits", cc["totalCommitContributions"]),
    ("Contributions", cal["totalContributions"]),
    ("Stars", sum(r["stargazers"]["totalCount"] for r in repos)),
    ("Repos", data["repositories"]["totalCount"]),
    ("Followers", data["followers"]["totalCount"]),
    ("Following", data["following"]["totalCount"]),
]
new_repos = sum(1 for r in repos if r["createdAt"] >= "2026-01-01")
issues = cc["totalIssueContributions"]
prs = cc["totalPullRequestContributions"]

# ---------- Card 1: 2026 stats ----------
W, H = 880, 300
parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
    '<defs>',
    '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">',
    '<stop offset="0%" stop-color="#1b1f2a"/>',
    '<stop offset="55%" stop-color="#23283a"/>',
    '<stop offset="100%" stop-color="#2d2140"/>',
    '</linearGradient>',
    '<linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">',
    '<stop offset="0%" stop-color="#f97316"/>',
    '<stop offset="100%" stop-color="#fb923c"/>',
    '</linearGradient>',
    '</defs>',
    f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="url(#bg)" stroke="#3a3f52"/>',
    '<rect x="0.5" y="0.5" width="6" height="299" rx="3" fill="url(#accent)"/>',
    f'<text x="30" y="46" fill="#fafafa" font-family="Segoe UI,Ubuntu,sans-serif" font-size="21" font-weight="700">{YEAR} in review</text>',
    f'<text x="30" y="70" fill="#a1a1aa" font-family="Segoe UI,Ubuntu,sans-serif" font-size="12">@{esc(data["login"])} · GitHub activity overview</text>',
]
# 6 metric tiles in 2 rows x 3 cols
cols, rows = 3, 2
tw, th = 264, 84
for i, (label, value) in enumerate(metrics):
    col, row = i % cols, i // cols
    x = 30 + col * (tw + 6)
    y = 90 + row * (th + 8)
    parts += [
        f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="9" fill="#ffffff" fill-opacity="0.055" stroke="#ffffff" stroke-opacity="0.08"/>',
        f'<text x="{x+18}" y="{y+34}" fill="#fafafa" font-family="Segoe UI,Ubuntu,sans-serif" font-size="28" font-weight="700">{value}</text>',
        f'<text x="{x+18}" y="{y+58}" fill="#a1a1aa" font-family="Segoe UI,Ubuntu,sans-serif" font-size="12">{label}</text>',
    ]
parts += [
    f'<text x="30" y="{H-26}" fill="#71717a" font-family="Segoe UI,Ubuntu,sans-serif" font-size="11">'
    f'Overview · all-time stars &amp; repos / {YEAR} commit &amp; contribution counts</text>',
    '</svg>',
]
stats_svg = "\n".join(parts) + "\n"

# ---------- Card 2: contribution heatmap ----------
days = [d for w in cal["weeks"] for d in w["contributionDays"]]
cell, gap = 11, 3
grid_w = 53 * (cell + gap)
W2 = grid_w + 60
H2 = 190
levels = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W2}" height="{H2}" viewBox="0 0 {W2} {H2}">',
    f'<rect x="0.5" y="0.5" width="{W2-1}" height="{H2-1}" rx="14" fill="#0d1117" stroke="#30363d"/>',
    f'<text x="20" y="32" fill="#e6edf3" font-family="Segoe UI,Ubuntu,sans-serif" font-size="15" font-weight="600">{YEAR} contribution activity</text>',
    f'<text x="20" y="52" fill="#8b949e" font-family="Segoe UI,Ubuntu,sans-serif" font-size="11">{cal["totalContributions"]} contributions in the last year</text>',
]
start_x, start_y = 20, 70
for wi, w in enumerate(cal["weeks"]):
    for di, d in enumerate(w["contributionDays"]):
        n = d["contributionCount"]
        level = 0 if n == 0 else min(4, 1 + n // 3)
        x = start_x + wi * (cell + gap)
        y = start_y + di * (cell + gap)
        title = esc(d["date"])
        parts.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{levels[level]}"><title>{title}: {n}</title></rect>')
legend_y = start_y + 7 * (cell + gap) + 8
parts.append(f'<text x="{start_x}" y="{legend_y+10}" fill="#8b949e" font-family="Segoe UI,Ubuntu,sans-serif" font-size="10">Less</text>')
for i, c in enumerate(levels):
    parts.append(f'<rect x="{start_x+38+i*14}" y="{legend_y}" width="10" height="10" rx="2" fill="{c}"/>')
parts.append(f'<text x="{start_x+38+5*14+4}" y="{legend_y+10}" fill="#8b949e" font-family="Segoe UI,Ubuntu,sans-serif" font-size="10">More</text>')
parts.append('</svg>')
heatmap_svg = "\n".join(parts) + "\n"

# ---------- Card 3: top languages ----------
langs: dict[str, dict] = {}
for repo in repos:
    for edge in repo["languages"]["edges"]:
        node = edge["node"]
        entry = langs.setdefault(node["name"], {"size": 0, "color": node.get("color") or "#858585"})
        entry["size"] += edge["size"]
top = sorted(langs.items(), key=lambda kv: -kv[1]["size"])[:8]
total_size = sum(v["size"] for _, v in top) or 1
row_h, W3 = 34, 640
H3 = 58 + len(top) * row_h
parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W3}" height="{H3}" viewBox="0 0 {W3} {H3}">',
    f'<rect x="0.5" y="0.5" width="{W3-1}" height="{H3-1}" rx="14" fill="#ffffff" stroke="#e4e4e7"/>',
    '<text x="22" y="34" fill="#27272a" font-family="Segoe UI,Ubuntu,sans-serif" font-size="15" font-weight="600">Top languages</text>',
    '<text x="22" y="51" fill="#a1a1aa" font-family="Segoe UI,Ubuntu,sans-serif" font-size="10">by bytes of code across all repositories</text>',
]
for i, (name, info) in enumerate(top):
    y = 62 + i * row_h
    pct = info["size"] / total_size * 100
    color = esc(info["color"])
    parts += [
        f'<text x="22" y="{y+16}" fill="#3f3f46" font-family="Segoe UI,Ubuntu,sans-serif" font-size="12">{esc(name)}</text>',
        f'<rect x="170" y="{y+4}" width="360" height="14" rx="7" fill="#f4f4f5"/>',
        f'<rect x="170" y="{y+4}" width="{max(6, 360*pct/100):.1f}" height="14" rx="7" fill="{color}"/>',
        f'<text x="544" y="{y+16}" fill="#71717a" font-family="Segoe UI,Ubuntu,sans-serif" font-size="11">{pct:.1f}%</text>',
    ]
parts.append('</svg>')
langs_svg = "\n".join(parts) + "\n"

# ---------- Card 4: recent repositories ----------
recent = [r for r in repos if not r["isFork"]][:5]
W4, row4 = 820, 52
H4 = 64 + len(recent) * row4
parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W4}" height="{H4}" viewBox="0 0 {W4} {H4}">',
    f'<rect x="0.5" y="0.5" width="{W4-1}" height="{H4-1}" rx="14" fill="#ffffff" stroke="#e4e4e7"/>',
    '<text x="22" y="34" fill="#27272a" font-family="Segoe UI,Ubuntu,sans-serif" font-size="15" font-weight="600">Recently updated repositories</text>',
]
for i, r in enumerate(recent):
    y = 50 + i * row4
    lang = r["primaryLanguage"] or {}
    lname = esc(lang.get("name") or "—")
    lcolor = esc(lang.get("color") or "#a1a1aa")
    desc = esc((r["description"] or "")[:58])
    parts += [
        f'<circle cx="30" cy="{y+18}" r="5" fill="{lcolor}"/>',
        f'<text x="44" y="{y+22}" fill="#27272a" font-family="Segoe UI,Ubuntu,sans-serif" font-size="13" font-weight="600">{esc(r["name"])}</text>',
        f'<text x="250" y="{y+22}" fill="#71717a" font-family="Segoe UI,Ubuntu,sans-serif" font-size="11">{desc}</text>',
        f'<text x="{W4-130}" y="{y+22}" fill="#52525b" font-family="Segoe UI,Ubuntu,sans-serif" font-size="11">★ {r["stargazers"]["totalCount"]}</text>',
        f'<text x="{W4-70}" y="{y+22}" fill="#a1a1aa" font-family="Segoe UI,Ubuntu,sans-serif" font-size="10">{r["updatedAt"][:10]}</text>',
        f'<line x1="22" y1="{y+38}" x2="{W4-22}" y2="{y+38}" stroke="#f4f4f5"/>',
    ]
parts.append('</svg>')
repos_svg = "\n".join(parts) + "\n"

OUT.mkdir(parents=True, exist_ok=True)
files = {
    "stats.svg": stats_svg,
    "heatmap.svg": heatmap_svg,
    "top-langs.svg": langs_svg,
    "recent-repos.svg": repos_svg,
}
for name, content in files.items():
    (OUT / name).write_text(content, encoding="utf-8")
    print(f"{name}: {len(content)} bytes")
print("metrics:", metrics, "| new repos 2026:", new_repos, "| issues:", issues, "| prs:", prs)
