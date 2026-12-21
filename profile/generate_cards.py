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
from pathlib import Path

TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
if not TOKEN:
    raise SystemExit("GITHUB_TOKEN / GH_TOKEN required")

API = "https://api.github.com"
USER = "Ycituss"
YEAR = "2026"
OUT = Path(os.environ.get("CARDS_OUT_DIR") or Path(__file__).resolve().parent)

# Unified dark theme
BG = "#0d1117"
BG2 = "#161b22"
BORDER = "#30363d"
FG = "#e6edf3"
FG2 = "#8b949e"
FG3 = "#6e7681"
ACCENT = "#f97316"
FONT = "Segoe UI,Ubuntu,sans-serif"

QUERY = """
query {
  user(login: "Ycituss") {
    login
    name
    followers { totalCount }
    following { totalCount }
    contributionsCollection(from: "2026-01-01T00:00:00Z") {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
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


def text(x, y, value, size=12, color=FG, weight="400", anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{FONT}" '
            f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>')


def frame(w, h):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
            f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="14" fill="{BG}" stroke="{BORDER}"/>\n'
            f'<rect x="0.5" y="14" width="4" height="{h-28}" rx="2" fill="{ACCENT}"/>\n')


def header(title, subtitle, x=28):
    return (text(x, 38, title, size=16, color=FG, weight="600")
            + text(x, 58, subtitle, size=11, color=FG2))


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
W, H = 880, 330
p = [frame(W, H), header(f"{YEAR} in review", f"@{data['login']}  ·  GitHub activity overview")]
tw, th = 264, 72
for i, (label, value) in enumerate(metrics):
    col, row = i % 3, i // 3
    x = 28 + col * (tw + 8)
    y = 76 + row * (th + 8)
    p += [
        f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="9" fill="{BG2}" stroke="{BORDER}"/>',
        text(x + 16, y + 38, value, size=27, color=FG, weight="700"),
        text(x + 16, y + 60, label, size=11, color=FG2),
    ]
extra = [
    ("New repos", new_repos),
    ("Issues", issues),
    ("Pull requests", prs),
]
for i, (label, value) in enumerate(extra):
    x = 28 + i * (tw + 8)
    y = 244
    p += [
        f'<rect x="{x}" y="{y}" width="{tw}" height="52" rx="9" fill="{BG2}" stroke="{BORDER}"/>',
        text(x + 16, y + 34, label, size=12, color=FG2),
        text(x + tw - 16, y + 34, value, size=20, color=ACCENT, weight="700", anchor="end"),
    ]
p.append(text(28, H - 16, "All-time stars / repos  ·  2026 commit & contribution counts", size=10, color=FG3))
p.append('</svg>')
stats_svg = "\n".join(p) + "\n"

# ---------- Card 2: contribution heatmap ----------
cell, gap = 11, 3
grid_w = 53 * (cell + gap)
W2 = grid_w + 56
H2 = 196
levels = [BG2, "#0e4429", "#006d32", "#26a641", "#39d353"]
p = [frame(W2, H2), header(f"{YEAR} contribution activity", f"{cal['totalContributions']} contributions in the last year")]
start_x, start_y = 28, 74
for w_i, w in enumerate(cal["weeks"]):
    for d_i, d in enumerate(w["contributionDays"]):
        n = d["contributionCount"]
        level = 0 if n == 0 else min(4, 1 + n // 3)
        x = start_x + w_i * (cell + gap)
        y = start_y + d_i * (cell + gap)
        p.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{levels[level]}"><title>{esc(d["date"])}: {n}</title></rect>')
legend_y = start_y + 7 * (cell + gap) + 8
p.append(text(start_x, legend_y + 10, "Less", size=10, color=FG2))
for i, c in enumerate(levels):
    p.append(f'<rect x="{start_x+38+i*14}" y="{legend_y}" width="10" height="10" rx="2" fill="{c}"/>')
p.append(text(start_x + 38 + 5 * 14 + 4, legend_y + 10, "More", size=10, color=FG2))
p.append('</svg>')
heatmap_svg = "\n".join(p) + "\n"

# ---------- Card 3: top languages ----------
langs: dict[str, dict] = {}
for repo in repos:
    for edge in repo["languages"]["edges"]:
        node = edge["node"]
        entry = langs.setdefault(node["name"], {"size": 0, "color": node.get("color") or FG3})
        entry["size"] += edge["size"]
top = sorted(langs.items(), key=lambda kv: -kv[1]["size"])[:8]
total_size = sum(v["size"] for _, v in top) or 1
row_h, W3 = 36, 720
H3 = 70 + len(top) * row_h
p = [frame(W3, H3), header("Top languages", "by bytes of code across all repositories")]
for i, (name, info) in enumerate(top):
    y = 74 + i * row_h
    pct = info["size"] / total_size * 100
    color = esc(info["color"])
    p += [
        text(28, y + 18, name, size=12, color=FG),
        f'<rect x="190" y="{y+5}" width="380" height="14" rx="7" fill="{BG2}" stroke="{BORDER}"/>',
        f'<rect x="190" y="{y+5}" width="{max(6, 380*pct/100):.1f}" height="14" rx="7" fill="{color}"/>',
        text(586, y + 18, f"{pct:.1f}%", size=11, color=FG2),
    ]
p.append('</svg>')
langs_svg = "\n".join(p) + "\n"

# ---------- Card 4: recent repositories ----------
recent = [r for r in repos if not r["isFork"]][:5]
W4, row4 = 860, 56
H4 = 72 + len(recent) * row4
p = [frame(W4, H4), header("Recently updated repositories", "my active projects, newest first")]
for i, r in enumerate(recent):
    y = 76 + i * row4
    lang = r["primaryLanguage"] or {}
    lcolor = esc(lang.get("color") or FG3)
    raw_desc = (r["description"] or "").strip()
    # Keep only short, neutral descriptions; drop work-related wording
    if any(w in raw_desc for w in ("产品图", "生成工具", "打印", "打单", "耗材", "客户", "AI")):
        raw_desc = ""
    desc = esc(raw_desc[:52]) if raw_desc else ""
    p += [
        f'<circle cx="36" cy="{y+16}" r="5" fill="{lcolor}"/>',
        text(52, y + 20, r["name"], size=13, color=FG, weight="600"),
        text(260, y + 20, desc, size=11, color=FG2),
        text(W4 - 150, y + 20, f"★ {r['stargazers']['totalCount']}", size=11, color=FG2),
        text(W4 - 28, y + 20, r["updatedAt"][:10], size=10, color=FG3, anchor="end"),
        f'<line x1="28" y1="{y+38}" x2="{W4-28}" y2="{y+38}" stroke="{BORDER}"/>',
    ]
p.append('</svg>')
repos_svg = "\n".join(p) + "\n"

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
