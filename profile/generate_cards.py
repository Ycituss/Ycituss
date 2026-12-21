#!/usr/bin/env python3
"""Generate GitHub profile stats cards from GitHub API. No third-party deps.

Env:
  GITHUB_TOKEN / GH_TOKEN  - token used for GraphQL calls
  CARDS_OUT_DIR            - output directory (default: script directory)
"""
from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
if not TOKEN:
    raise SystemExit("GITHUB_TOKEN / GH_TOKEN required")

API = "https://api.github.com"
USER = "Ycituss"
OUT = Path(os.environ.get("CARDS_OUT_DIR") or Path(__file__).resolve().parent)

QUERY = """
query {
  user(login: "Ycituss") {
    login
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
    }
    repositories(ownerAffiliations: OWNER, first: 100) {
      totalCount
      nodes {
        stargazers { totalCount }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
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
    return (text.replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace('"', "&quot;"))


data = graphql(QUERY)["user"]
stats = data["contributionsCollection"]
stars = sum(n["stargazers"]["totalCount"] for n in data["repositories"]["nodes"])
metrics = [
    ("Commits", stats["totalCommitContributions"]),
    ("Stars", stars),
    ("Followers", data["followers"]["totalCount"]),
    ("Repos", data["repositories"]["totalCount"]),
]
login = esc(data["login"])

stats_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="500" height="128" viewBox="0 0 500 128">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#e96443"/>
      <stop offset="100%" stop-color="#904e95"/>
    </linearGradient>
  </defs>
  <rect x="0.5" y="0.5" width="499" height="127" rx="6" fill="url(#bg)" stroke="#d4d4d4"/>
  <text x="20" y="30" fill="#fff" font-family="Segoe UI,Ubuntu,sans-serif" font-size="14" font-weight="600">{login}'s GitHub stats (last year)</text>
'''
for i, (label, value) in enumerate(metrics):
    x = 20 + i * 120
    stats_svg += (f'  <text x="{x}" y="78" fill="#fff" font-family="Segoe UI,Ubuntu,sans-serif" '
                  f'font-size="26" font-weight="700">{value}</text>\n')
    stats_svg += (f'  <text x="{x}" y="102" fill="#f0e6ee" font-family="Segoe UI,Ubuntu,sans-serif" '
                  f'font-size="12">{label}</text>\n')
stats_svg += "</svg>\n"

langs: dict[str, dict] = {}
for repo in data["repositories"]["nodes"]:
    for edge in repo["languages"]["edges"]:
        node = edge["node"]
        entry = langs.setdefault(node["name"], {"size": 0, "color": node.get("color") or "#858585"})
        entry["size"] += edge["size"]

top = sorted(langs.items(), key=lambda kv: -kv[1]["size"])[:7]
total_size = sum(v["size"] for _, v in top) or 1
row_h = 30
langs_svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="420" height="{38 + len(top) * row_h}" '
             f'viewBox="0 0 420 {38 + len(top) * row_h}">\n')
langs_svg += (f'  <rect x="0.5" y="0.5" width="419" height="{37 + len(top) * row_h}" rx="6" '
              'fill="#fffefe" stroke="#e4e2e2"/>\n')
langs_svg += ('  <text x="16" y="26" fill="#2f80ed" font-family="Segoe UI,Ubuntu,sans-serif" '
              'font-size="14" font-weight="600">Top languages</text>\n')
for i, (name, info) in enumerate(top):
    y = 38 + i * row_h
    pct = info["size"] / total_size * 100
    color = esc(info["color"])
    langs_svg += (f'  <text x="16" y="{y + 14}" fill="#434d58" font-family="Segoe UI,Ubuntu,sans-serif" '
                  f'font-size="12">{esc(name)}</text>\n')
    langs_svg += f'  <rect x="110" y="{y + 4}" width="200" height="12" rx="6" fill="#eee"/>\n'
    langs_svg += (f'  <rect x="110" y="{y + 4}" width="{max(4, 200 * pct / 100):.1f}" height="12" '
                  f'rx="6" fill="{color}"/>\n')
    langs_svg += (f'  <text x="320" y="{y + 14}" fill="#858585" font-family="Segoe UI,Ubuntu,sans-serif" '
                  f'font-size="11">{pct:.1f}%</text>\n')
langs_svg += "</svg>\n"

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "stats.svg").write_text(stats_svg, encoding="utf-8")
(OUT / "top-langs.svg").write_text(langs_svg, encoding="utf-8")
print("metrics:", metrics)
print("top languages:", [(name, round(v["size"] / total_size * 100, 1)) for name, v in top])
print(f"Generated -> {OUT}")
