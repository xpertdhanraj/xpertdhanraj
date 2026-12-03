#!/usr/bin/env python3
"""
Generates animated SVG profile cards for Dhanraj Kumar.
Supports STATIC=1 env var for final-frame rendering and prefers-reduced-motion.
"""

import base64
import datetime
import html
import io
import json
import math
import os
import random
import re
import urllib.request
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from PIL import Image

# ---------------------------------------------------------------------------
# Configuration & Constants
# ---------------------------------------------------------------------------
USERNAME = "xpertdhanraj"
DISPLAY_NAME = "Dhanraj Kumar"
ROLE = "Full Stack Developer"
LOCATION = "Sukkur, Pakistan"
EDUCATION = "Sukkur IBA University · BS Computer Science (2023–2027)"
CURRENT_STATUS = "7th Semester · Learning Deep Learning"
EMAIL = "dhanrajarshi1@gmail.com"
PROFILE_LINKS = {
    "github": "https://github.com/xpertdhanraj",
    "linkedin": "https://www.linkedin.com/in/dhanraj-kumar-952ab02b7/",
    "leetcode": "https://leetcode.com/u/xpert_dhanraj/",
    "hackerrank": "https://www.hackerrank.com/profile/dhanrajarshi1",
    "email": "mailto:dhanrajarshi1@gmail.com",
}
STATIC = os.environ.get("STATIC", "0") == "1"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")

ROOT_DIR = Path(__file__).resolve().parent
CARDS_DIR = ROOT_DIR / "cards"
FONTS_DIR = ROOT_DIR / ".font_cache"
ICONS_PATH = ROOT_DIR / "icons.json"

CARDS_DIR.mkdir(parents=True, exist_ok=True)
FONTS_DIR.mkdir(parents=True, exist_ok=True)

with open(ICONS_PATH, "r", encoding="utf-8") as f:
    ICONS = json.load(f)

# Color System
BG_CARD = "#0F1012"
BORDER_CARD = "#26292E"
TEXT_MAIN = "#F3EEE6"
TEXT_MUTED = "#A29C94"
TANGERINE = "#FF8A3D"
BUTTER = "#FFD45C"
SAGE = "#8FD694"
BLUSH = "#FF9EB1"
HEAT_SCALE = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]
ICONS["portfolio"] = {
    "color": TANGERINE,
    "path": "M19 19H5V5h7V3H5C3.9 3 3 3.9 3 5v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2v-7h-2v7zm-5-16v2h3.59l-9.83 9.83 1.41 1.41L19 6.41V10h2V3h-7z",
}

# Fontsource CDN WOFF files
FONT_URLS = {
    "bricolage-500": "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.1.0/files/bricolage-grotesque-latin-500-normal.woff",
    "bricolage-700": "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.1.0/files/bricolage-grotesque-latin-700-normal.woff",
    "bricolage-800": "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.1.0/files/bricolage-grotesque-latin-800-normal.woff",
    "fragment-400": "https://cdn.jsdelivr.net/npm/@fontsource/fragment-mono@5.1.0/files/fragment-mono-latin-400-normal.woff",
}

# ---------------------------------------------------------------------------
# Font Management & HMTX Measurement
# ---------------------------------------------------------------------------
LOADED_FONTS = {}


def ensure_fonts():
    for key, url in FONT_URLS.items():
        dest = FONTS_DIR / f"{key}.woff"
        if not dest.exists():
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                dest.write_bytes(resp.read())
        LOADED_FONTS[key] = TTFont(str(dest))


def measure_text(text: str, font_key: str, font_size: float) -> float:
    """Measure exact advance width in pixels from the font's hmtx table."""
    tt = LOADED_FONTS[font_key]
    upem = tt["head"].unitsPerEm
    cmap = tt.getBestCmap() or {}
    hmtx = tt["hmtx"]
    total_units = 0
    for ch in text:
        gid = cmap.get(ord(ch))
        if gid and gid in hmtx.metrics:
            total_units += hmtx.metrics[gid][0]
        else:
            total_units += upem * 0.55
    return (total_units / upem) * font_size


def subset_font_data_uri(font_key: str, chars: str) -> str:
    """Subset a WOFF font to the exact characters used and return a base64 data URI."""
    tt = TTFont(str(FONTS_DIR / f"{font_key}.woff"))
    opts = Options()
    opts.flavor = "woff"
    opts.layout_features = ["*"]
    subsetter = Subsetter(options=opts)
    unique_chars = "".join(sorted(set(chars + " ")))
    subsetter.populate(text=unique_chars)
    subsetter.subset(tt)
    buf = io.BytesIO()
    tt.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:font/woff;base64,{b64}"


def build_font_faces(char_map: dict[str, str]) -> str:
    """Build @font-face CSS declarations for a card's used character sets."""
    rules = []
    meta = {
        "bricolage-500": ("'Bricolage Grotesque'", 500),
        "bricolage-700": ("'Bricolage Grotesque'", 700),
        "bricolage-800": ("'Bricolage Grotesque'", 800),
        "fragment-400": ("'Fragment Mono'", 400),
    }
    for fkey, text in char_map.items():
        if not text:
            continue
        family, weight = meta[fkey]
        uri = subset_font_data_uri(fkey, text)
        rules.append(
            f"@font-face{{font-family:{family};font-weight:{weight};font-style:normal;"
            f"src:url('{uri}') format('woff');}}"
        )
    return "\n".join(rules)


def esc(text: str) -> str:
    """Escape XML entities including &."""
    return html.escape(str(text), quote=True)


def darken_hex(hex_color: str, factor: float = 0.65) -> str:
    """Darken very light brand colors so they remain crisp on glossy cream balls."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    if luma > 185:
        r = int(r * factor)
        g = int(g * factor)
        b = int(b * factor)
    return f"#{r:02X}{g:02X}{b:02X}"


# ---------------------------------------------------------------------------
# Data Fetching (GitHub GraphQL + Achievements Scraper + Avatar)
# ---------------------------------------------------------------------------
def fetch_github_data() -> dict:
    fallback = {
        "is_sample": True,
        "name": "Dhanraj Kumar",
        "login": USERNAME,
        "followers": 0,
        "stars": 0,
        "repos_count": 0,
        "contributed_to": 0,
        "commits": 0,
        "prs": 0,
        "issues": 0,
        "years": 0,
        "total_contributions": 0,
        "languages": [],
        "weeks": [],
        "achievements": [],
        "top_repos": [
            {
                "name": "Derm-ra",
                "desc": "AI-assisted, risk-aware skin lesion triage research prototype.",
                "lang": "Python",
                "lang_color": "#3776AB",
                "tech": ["python", "pytorch", "opencv"],
                "url": f"https://github.com/{USERNAME}",
            },
            {
                "name": "Full Stack Development",
                "desc": "Building web applications and learning modern full-stack technologies.",
                "lang": "TypeScript",
                "lang_color": "#3178C6",
                "tech": ["typescript", "nextdotjs", "postgresql"],
                "url": f"https://github.com/{USERNAME}",
            },
            {
                "name": "Deep Learning",
                "desc": "Currently learning neural networks and practical machine learning concepts.",
                "lang": "JavaScript",
                "lang_color": "#F7DF1E",
                "tech": ["nodedotjs", "n8n", "docker"],
                "url": f"https://github.com/{USERNAME}",
            },
            {
                "name": "Programming",
                "desc": "Working with Python, C++, Java, HTML, CSS, and data structures.",
                "lang": "C++",
                "lang_color": "#00599C",
                "tech": ["cplusplus", "python", "git"],
                "url": f"https://github.com/{USERNAME}",
            },
        ],
    }

    # No fabricated contribution history: use an empty calendar until live
    # GitHub GraphQL data is available through GITHUB_TOKEN.
    fallback["weeks"] = []

    if not GITHUB_TOKEN:
        return fallback

    query = """
    query($login: String!) {
      user(login: $login) {
        name
        login
        createdAt
        followers { totalCount }
        repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, PULL_REQUEST, ISSUE]) { totalCount }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: STARGAZERS, direction: DESC}) {
          totalCount
          nodes {
            name
            description
            url
            stargazerCount
            primaryLanguage { name color }
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name color }
              }
            }
          }
        }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    try:
        payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"Bearer {GITHUB_TOKEN}",
                "Content-Type": "application/json",
                "User-Agent": "ProfileCardGenerator",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        user = raw["data"]["user"]
        if not user:
            return fallback

        created_year = int(user["createdAt"][:4])
        years = max(1, datetime.date.today().year - created_year + 1)
        repos = user["repositories"]["nodes"]
        total_stars = sum(r["stargazerCount"] for r in repos)

        lang_bytes = {}
        lang_colors = {}
        for r in repos:
            for edge in r["languages"]["edges"]:
                lname = edge["node"]["name"]
                lang_bytes[lname] = lang_bytes.get(lname, 0) + edge["size"]
                lang_colors[lname] = edge["node"]["color"] or TANGERINE

        total_bytes = sum(lang_bytes.values()) or 1
        sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:5]
        languages = [
            {
                "name": k,
                "color": lang_colors.get(k, TANGERINE),
                "pct": round((v / total_bytes) * 100, 1),
            }
            for k, v in sorted_langs
        ] or fallback["languages"]

        cal = user["contributionsCollection"]["contributionCalendar"]
        live_weeks = []
        for w in cal["weeks"]:
            live_weeks.append(
                [
                    {"date": d["date"], "count": d["contributionCount"]}
                    for d in w["contributionDays"]
                ]
            )

        # Scrape achievements
        achievements = scrape_achievements(USERNAME) or fallback["achievements"]

        # Map top repos if available
        top_repos = []
        tech_sets = [
            ["python", "pytorch", "fastapi"],
            ["typescript", "react", "nodedotjs"],
            ["javascript", "nextdotjs", "mongodb"],
            ["cplusplus", "python", "docker"],
        ]
        for idx, r in enumerate(repos[:4]):
            plang = (r.get("primaryLanguage") or {}).get("name") or "Python"
            pcol = (r.get("primaryLanguage") or {}).get("color") or "#3776AB"
            desc = r.get("description") or "Full-stack & deep learning engineering project built for scale."
            top_repos.append(
                {
                    "name": r["name"],
                    "desc": desc,
                    "lang": plang,
                    "lang_color": pcol,
                    "tech": tech_sets[idx % len(tech_sets)],
                    "url": r["url"],
                }
            )
        while len(top_repos) < 4:
            top_repos.append(fallback["top_repos"][len(top_repos)])

        return {
            "is_sample": False,
            "name": user.get("name") or "Dhanraj Kumar",
            "login": user["login"],
            "followers": user["followers"]["totalCount"],
            "stars": total_stars,
            "repos_count": user["repositories"]["totalCount"],
            "contributed_to": user["repositoriesContributedTo"]["totalCount"],
            "commits": user["contributionsCollection"]["totalCommitContributions"],
            "prs": user["contributionsCollection"]["totalPullRequestContributions"],
            "issues": user["contributionsCollection"]["totalIssueContributions"],
            "years": years,
            "total_contributions": cal["totalContributions"],
            "languages": languages,
            "weeks": live_weeks,
            "achievements": achievements,
            "top_repos": top_repos,
        }
    except Exception:
        return fallback


def scrape_achievements(username: str) -> list:
    try:
        url = f"https://github.com/{username}?tab=achievements"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            page = resp.read().decode("utf-8", errors="ignore")
        matches = re.findall(r'alt="Achievement:\s*([^"]+)"', page)
        if not matches:
            return []
        items = []
        seen = set()
        for m in matches:
            clean = m.strip()
            if clean in seen:
                continue
            seen.add(clean)
            tier_match = re.search(r"x(\d+)", page[page.find(clean) : page.find(clean) + 250])
            tier = f"x{tier_match.group(1)}" if tier_match else ""
            items.append({"name": clean, "tier": tier, "desc": "GitHub Achievement"})
        return items[:6]
    except Exception:
        return []


def fetch_avatar_image() -> tuple[Image.Image, str]:
    """Fetch GitHub avatar, returning (PIL Image, base64 PNG data URI)."""
    url = f"https://avatars.githubusercontent.com/{USERNAME}?s=320"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read()
        img = Image.open(io.BytesIO(raw)).convert("RGB").resize((240, 240))
    except Exception:
        # Procedural geometric fallback avatar in brand palette
        img = Image.new("RGB", (240, 240), (22, 24, 29))
        px = img.load()
        for y in range(240):
            for x in range(240):
                dx, dy = x - 120, y - 120
                dist = math.hypot(dx, dy)
                if dist < 52:
                    px[x, y] = (255, 138, 61)
                elif dist < 85:
                    px[x, y] = (255, 212, 92) if (x + y) % 16 < 8 else (143, 214, 148)
                else:
                    px[x, y] = (28, 30, 34)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return img, f"data:image/png;base64,{b64}"


# ---------------------------------------------------------------------------
# Card Wrapper Helper
# ---------------------------------------------------------------------------
def wrap_svg(width: int, height: int, css: str, defs: str, body: str, chars: dict[str, str]) -> str:
    font_css = build_font_faces(chars)
    reduced_motion = (
        "@media (prefers-reduced-motion: reduce) { *, *::before, *::after { "
        "animation: none !important; transition: none !important; } }\n"
    )
    if STATIC:
        reduced_motion += "*, *::before, *::after { animation: none !important; }\n"

    full_css = f"{font_css}\n{reduced_motion}\n{css}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none">\n'
        f"<defs>\n{defs}\n</defs>\n"
        f"<style>\n{full_css}\n</style>\n"
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="18" '
        f'fill="{BG_CARD}" stroke="{BORDER_CARD}" stroke-width="1"/>\n'
        f"{body}\n"
        f"</svg>\n"
    )


def heat_color(count: int, max_count: int) -> str:
    if count <= 0:
        return HEAT_SCALE[0]
    ratio = count / max(1, max_count)
    if ratio < 0.2:
        return HEAT_SCALE[1]
    if ratio < 0.4:
        return HEAT_SCALE[2]
    if ratio < 0.65:
        return HEAT_SCALE[3]
    if ratio < 0.85:
        return HEAT_SCALE[4]
    return HEAT_SCALE[5]


# ---------------------------------------------------------------------------
# Card 01: Header
# ---------------------------------------------------------------------------
def render_card_01(data: dict, avatar_img: Image.Image, avatar_uri: str):
    W, H = 1280, 420
    cx, cy = 225, 210
    r_avatar = 104

    # Sample ~450 circular tiles from avatar
    rng = random.Random(101)
    tiles = []
    step = 10
    for y in range(-r_avatar, r_avatar, step):
        for x in range(-r_avatar, r_avatar, step):
            if math.hypot(x + step / 2, y + step / 2) <= r_avatar - 2:
                px_x = int(((x + r_avatar) / (2 * r_avatar)) * 239)
                px_y = int(((y + r_avatar) / (2 * r_avatar)) * 239)
                rgb = avatar_img.getpixel((px_x, px_y))
                col = f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
                dx = rng.randint(-190, 190)
                dy = rng.randint(-190, 190)
                rot = rng.randint(-240, 240)
                tiles.append((cx + x, cy + y, step - 1, col, dx, dy, rot))

    tile_svg = []
    for i, (tx, ty, sz, col, dx, dy, rot) in enumerate(tiles):
        if STATIC:
            tile_svg.append(f'<rect x="{tx}" y="{ty}" width="{sz}" height="{sz}" rx="2" fill="{col}" opacity="0"/>')
        else:
            tile_svg.append(
                f'<rect class="av-tile" x="{tx}" y="{ty}" width="{sz}" height="{sz}" rx="2" fill="{col}" '
                f'style="--dx:{dx}px;--dy:{dy}px;--r:{rot}deg;transform-origin:{tx+sz/2}px {ty+sz/2}px;"/>'
            )

    # 52 radial bars for weekly contributions
    weeks = data["weeks"][-52:]
    week_totals = [sum(d["count"] for d in w) for w in weeks]
    while len(week_totals) < 52:
        week_totals.insert(0, 0)
    max_wk = max(week_totals) or 1
    radial_bars = []
    for i, val in enumerate(week_totals):
        ang = (i / 52.0) * 2 * math.pi - math.pi / 2
        bar_len = 10 + (val / max_wk) * 26
        r1 = 128
        r2 = r1 + bar_len
        x1, y1 = cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)
        x2, y2 = cx + r2 * math.cos(ang), cy + r2 * math.sin(ang)
        col = heat_color(val, max_wk)
        radial_bars.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{col}" stroke-width="3.6" stroke-linecap="round"/>'
        )

    # 8 orbiting tech logos on dashed circle (r=172)
    orbit_keys = ["python", "react", "typescript", "pytorch", "nodedotjs", "docker", "fastapi", "postgresql"]
    orbit_items = []
    for idx, k in enumerate(orbit_keys):
        deg = idx * 45
        rad = math.radians(deg)
        ox = cx + 172 * math.cos(rad)
        oy = cy + 172 * math.sin(rad)
        ico = ICONS[k]
        orbit_items.append(
            f'<g transform="translate({ox:.1f},{oy:.1f})">'
            f'<circle r="15" fill="#181A1F" stroke="{BORDER_CARD}" stroke-width="1.2"/>'
            f'<g transform="translate(-8,-8) scale(0.667)"><path d="{ico["path"]}" fill="{ico["color"]}"/></g>'
            f"</g>"
        )

    # Right column typography & metrics
    rx = 460
    prompt_txt = "~/github $ whoami"
    name_txt = data["name"]
    roles = [
        "FULL STACK DEVELOPER",
        "COMPUTER SCIENCE STUDENT",
        "LEARNING DEEP LEARNING",
        "AI RESEARCH ENTHUSIAST",
    ]
    loc_txt = "Sukkur, Pakistan"
    edu_txt = "Sukkur IBA University · BS CS (2023–2027)"
    learn_txt = "Currently in 7th semester · Learning Deep Learning"

    stats = [
        ("FOLLOWERS", str(data["followers"]), TANGERINE),
        ("STARS", str(data["stars"]), BUTTER),
        ("REPOS", str(data["repos_count"]), SAGE),
        ("YEARLY CONTRIBS", str(data["total_contributions"]), BLUSH),
    ]

    # Measure role widths for cursor placement
    role_spans = []
    for idx, r_str in enumerate(roles):
        w_px = measure_text(r_str, "fragment-400", 20)
        cls = "role-static" if STATIC else f"role-item role-{idx}"
        if STATIC and idx > 0:
            continue
        role_spans.append(
            f'<g class="{cls}">'
            f'<text x="{rx}" y="172" font-family="Fragment Mono" font-size="20" fill="{TANGERINE}">{esc(r_str)}</text>'
            f'<rect class="cursor-blink" x="{rx + w_px + 6:.1f}" y="155" width="11" height="21" rx="2" fill="{TANGERINE}"/>'
            f"</g>"
        )

    stat_boxes = []
    sx = rx
    for label, val, accent in stats:
        bw = 175
        stat_boxes.append(
            f'<g transform="translate({sx}, 306)">'
            f'<rect width="{bw}" height="68" rx="12" fill="#15171B" stroke="{BORDER_CARD}" stroke-width="1"/>'
            f'<text x="16" y="25" font-family="Fragment Mono" font-size="11" fill="{TEXT_MUTED}">{esc(label)}</text>'
            f'<text x="16" y="53" font-family="Bricolage Grotesque" font-weight="700" font-size="26" fill="{accent}">{esc(val)}</text>'
            f"</g>"
        )
        sx += bw + 14

    sample_tag = ""
    if data["is_sample"]:
        sample_tag = (
            f'<rect x="{W - 148}" y="20" width="124" height="24" rx="12" fill="#1E2025" stroke="{BORDER_CARD}"/>'
            f'<text x="{W - 86}" y="36" text-anchor="middle" font-family="Fragment Mono" font-size="11" fill="{TEXT_MUTED}">LIVE DATA PENDING</text>'
        )

    defs = f"""
    <clipPath id="avatarClip"><circle cx="{cx}" cy="{cy}" r="{r_avatar}"/></clipPath>
    <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}"/>
      <stop offset="50%" stop-color="{BUTTER}"/>
      <stop offset="100%" stop-color="{SAGE}"/>
    </linearGradient>
    <linearGradient id="scanGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """

    css = f"""
    @keyframes spinRing {{ to {{ transform: rotate(360deg); }} }}
    @keyframes spinOrbit {{ to {{ transform: rotate(-360deg); }} }}
    @keyframes tileLoop {{
      0%, 6% {{ transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.3); opacity: 0; }}
      20%, 30% {{ transform: translate(0, 0) rotate(0deg) scale(1); opacity: 1; }}
      36%, 78% {{ transform: translate(0, 0) rotate(0deg) scale(1); opacity: 0; }}
      88% {{ transform: translate(0, 0) rotate(0deg) scale(1); opacity: 1; }}
      98%, 100% {{ transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.3); opacity: 0; }}
    }}
    @keyframes photoFade {{
      0%, 26% {{ opacity: 0; }}
      34%, 78% {{ opacity: 1; }}
      86%, 100% {{ opacity: 0; }}
    }}
    @keyframes scanSweep {{
      0%, 35% {{ transform: translateX(-140px); opacity: 0; }}
      42% {{ opacity: 1; }}
      58% {{ transform: translateX(140px); opacity: 1; }}
      62%, 100% {{ transform: translateX(140px); opacity: 0; }}
    }}
    @keyframes cursorBlink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    @keyframes role0 {{ 0%, 22% {{ opacity: 1; }} 25%, 100% {{ opacity: 0; }} }}
    @keyframes role1 {{ 0%, 24% {{ opacity: 0; }} 25%, 47% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    @keyframes role2 {{ 0%, 49% {{ opacity: 0; }} 50%, 72% {{ opacity: 1; }} 75%, 100% {{ opacity: 0; }} }}
    @keyframes role3 {{ 0%, 74% {{ opacity: 0; }} 75%, 97% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}

    .spin-ring {{ transform-origin: {cx}px {cy}px; animation: spinRing 10s linear infinite; }}
    .orbit-group {{ transform-origin: {cx}px {cy}px; animation: spinOrbit 28s linear infinite; }}
    .av-tile {{ animation: tileLoop 14s cubic-bezier(0.22, 1, 0.36, 1) infinite; }}
    .av-photo {{ opacity: {1 if STATIC else 0}; animation: photoFade 14s ease-in-out infinite; }}
    .scan-bar {{ opacity: 0; animation: scanSweep 14s ease-in-out infinite; }}
    .cursor-blink {{ animation: cursorBlink 0.9s steps(1) infinite; }}
    .role-0 {{ animation: role0 12s infinite; }}
    .role-1 {{ opacity: 0; animation: role1 12s infinite; }}
    .role-2 {{ opacity: 0; animation: role2 12s infinite; }}
    .role-3 {{ opacity: 0; animation: role3 12s infinite; }}
    """

    body = f"""
    {sample_tag}
    <!-- Radial 52-week contribution halo -->
    <g>{"".join(radial_bars)}</g>
    <!-- Orbiting dashed ring + 8 tech icons -->
    <circle cx="{cx}" cy="{cy}" r="172" stroke="{BORDER_CARD}" stroke-width="1.2" stroke-dasharray="4 6"/>
    <g class="orbit-group">{"".join(orbit_items)}</g>
    <!-- Spinning gradient ring -->
    <circle class="spin-ring" cx="{cx}" cy="{cy}" r="{r_avatar + 9}" stroke="url(#ringGrad)" stroke-width="3.5"/>
    <!-- Avatar assembly + photo + scan -->
    <g clip-path="url(#avatarClip)">
      <rect x="{cx - r_avatar}" y="{cy - r_avatar}" width="{r_avatar * 2}" height="{r_avatar * 2}" fill="#17191E"/>
      {"".join(tile_svg)}
      <image class="av-photo" href="{avatar_uri}" x="{cx - r_avatar}" y="{cy - r_avatar}" width="{r_avatar * 2}" height="{r_avatar * 2}"/>
      <rect class="scan-bar" x="{cx - 35}" y="{cy - r_avatar}" width="70" height="{r_avatar * 2}" fill="url(#scanGrad)"/>
    </g>
    <!-- Status bubble -->
    <g transform="translate({cx + 58}, {cy + 78})">
      <rect width="106" height="28" rx="14" fill="#181A20" stroke="{BORDER_CARD}" stroke-width="1.2"/>
      <circle cx="15" cy="14" r="4.5" fill="{SAGE}"/>
      <text x="26" y="18" font-family="Fragment Mono" font-size="11" fill="{TEXT_MAIN}">7th Sem CS</text>
    </g>

    <!-- Right Info Column -->
    <text x="{rx}" y="62" font-family="Fragment Mono" font-size="15" fill="{SAGE}">{esc(prompt_txt)}</text>
    <text x="{rx}" y="132" font-family="Bricolage Grotesque" font-weight="800" font-size="70" fill="{TEXT_MAIN}">{esc(name_txt)}</text>
    {"".join(role_spans)}

    <!-- Location, College & Learning lines with drawn icons -->
    <g transform="translate({rx}, 202)">
      <path d="M8 1C4.7 1 2 3.7 2 7c0 4.5 6 10 6 10s6-5.5 6-10c0-3.3-2.7-6-6-6zm0 8.2a2.2 2.2 0 1 1 0-4.4 2.2 2.2 0 0 1 0 4.4z" fill="{BLUSH}"/>
      <text x="24" y="13" font-family="Fragment Mono" font-size="14" fill="{TEXT_MUTED}">{esc(loc_txt)}</text>
    </g>
    <g transform="translate({rx}, 232)">
      <path d="M9 2L1 6l8 4 6.5-3.25V12H17V6L9 2zm-4.5 6.4V12c0 1.7 2 3 4.5 3s4.5-1.3 4.5-3V8.4L9 10.6 4.5 8.4z" fill="{BUTTER}"/>
      <text x="24" y="13" font-family="Fragment Mono" font-size="14" fill="{TEXT_MUTED}">{esc(edu_txt)}</text>
    </g>
    <g transform="translate({rx}, 262)">
      <path d="M9 1a6 6 0 0 0-3.5 10.8V14h7v-2.2A6 6 0 0 0 9 1zm-2 14.5h4V17H7v-1.5z" fill="{SAGE}"/>
      <text x="24" y="13" font-family="Fragment Mono" font-size="14" fill="{TEXT_MAIN}">{esc(learn_txt)}</text>
    </g>

    {"".join(stat_boxes)}
    """

    chars = {
        "bricolage-700": "".join(s[1] for s in stats),
        "bricolage-800": name_txt,
        "fragment-400": prompt_txt + "".join(roles) + loc_txt + edu_txt + learn_txt + "7th Sem CS LIVE DATA PENDING" + "".join(s[0] for s in stats),
    }
    (CARDS_DIR / "01-header.svg").write_text(wrap_svg(W, H, css, defs, body, chars), encoding="utf-8")


# ---------------------------------------------------------------------------
# Card 02: About as a Chat App
# ---------------------------------------------------------------------------
def render_card_02(avatar_uri: str):
    W, H = 1280, 560
    messages = [
        ("left", "Hey Dhanraj! What's your current engineering focus?"),
        ("right", "I am a Full Stack Developer and currently learning Deep Learning."),
        ("left", "Where are you currently studying?"),
        ("right", "I am studying BS Computer Science at Sukkur IBA University (2023–2027), in Sukkur, Pakistan."),
        ("left", "What stack do you reach for when shipping products?"),
        ("right", "I work with Python, C++, Java, HTML, CSS, and am expanding my full-stack and deep-learning skills."),
        ("left", "What drives you outside classes?"),
        ("right", "I enjoy learning software development, exploring AI, and building academic projects such as Derm-ra."),
    ]

    bubble_elements = []
    y_cursor = 88
    all_text = "Dhanraj Kumar · Full Stack Developer"

    for idx, (side, msg) in enumerate(messages):
        all_text += msg
        w_text = measure_text(msg, "bricolage-500", 15.5)
        bw = min(780, max(260, w_text + 44))
        bh = 44
        bx = 36 if side == "left" else W - 36 - bw
        fill = "#1C1F26" if side == "left" else TANGERINE
        tcol = TEXT_MAIN if side == "left" else "#0F1012"

        t_start = idx * 2.2
        if STATIC:
            bubble_elements.append(
                f'<g><rect x="{bx}" y="{y_cursor}" width="{bw:.1f}" height="{bh}" rx="16" fill="{fill}"/>'
                f'<text x="{bx + 20}" y="{y_cursor + 27}" font-family="Bricolage Grotesque" font-weight="500" font-size="15.5" fill="{tcol}">{esc(msg)}</text></g>'
            )
        else:
            tx = 36 if side == "left" else W - 104
            bubble_elements.append(
                f'<g class="typing-{idx}" opacity="0">'
                f'<rect x="{tx}" y="{y_cursor + 4}" width="68" height="36" rx="18" fill="#1C1F26"/>'
                f'<circle class="dot1" cx="{tx + 20}" cy="{y_cursor + 22}" r="4" fill="{TEXT_MUTED}"/>'
                f'<circle class="dot2" cx="{tx + 34}" cy="{y_cursor + 22}" r="4" fill="{TEXT_MUTED}"/>'
                f'<circle class="dot3" cx="{tx + 48}" cy="{y_cursor + 22}" r="4" fill="{TEXT_MUTED}"/>'
                f"</g>"
                f'<g class="msg-{idx}" opacity="0">'
                f'<rect x="{bx}" y="{y_cursor}" width="{bw:.1f}" height="{bh}" rx="16" fill="{fill}"/>'
                f'<text x="{bx + 20}" y="{y_cursor + 27}" font-family="Bricolage Grotesque" font-weight="500" font-size="15.5" fill="{tcol}">{esc(msg)}</text>'
                f"</g>"
            )
        y_cursor += 56

    keyframes = [
        "@keyframes dotBounce { 0%, 60%, 100% { transform: translateY(0); } 30% { transform: translateY(-4px); } }",
        ".dot1 { animation: dotBounce 1s infinite 0s; }",
        ".dot2 { animation: dotBounce 1s infinite 0.15s; }",
        ".dot3 { animation: dotBounce 1s infinite 0.3s; }",
    ]
    for idx in range(len(messages)):
        p_type_start = (idx * 2.2 / 22.0) * 100
        p_msg_show = ((idx * 2.2 + 0.85) / 22.0) * 100
        keyframes.append(
            f"@keyframes typ{idx} {{ 0%, {p_type_start:.1f}% {{ opacity: 0; }} "
            f"{p_type_start + 0.5:.1f}%, {p_msg_show - 0.5:.1f}% {{ opacity: 1; }} "
            f"{p_msg_show:.1f}%, 100% {{ opacity: 0; }} }}"
        )
        keyframes.append(
            f"@keyframes pop{idx} {{ 0%, {p_msg_show - 0.5:.1f}% {{ opacity: 0; transform: translateY(6px); }} "
            f"{p_msg_show + 1.0:.1f}%, 94% {{ opacity: 1; transform: translateY(0); }} "
            f"99%, 100% {{ opacity: 0; }} }}"
        )
        keyframes.append(f".typing-{idx} {{ animation: typ{idx} 22s linear infinite; }}")
        keyframes.append(f".msg-{idx} {{ animation: pop{idx} 22s ease-out infinite; }}")

    defs = '<clipPath id="miniAvClip"><circle cx="46" cy="36" r="18"/></clipPath>'
    body = f"""
    <rect x="1" y="1" width="{W - 2}" height="70" rx="17" fill="#14161A"/>
    <line x1="1" y1="71" x2="{W - 1}" y2="71" stroke="{BORDER_CARD}" stroke-width="1"/>
    <g clip-path="url(#miniAvClip)">
      <image href="{avatar_uri}" x="28" y="18" width="36" height="36"/>
    </g>
    <circle cx="59" cy="49" r="5" fill="{SAGE}" stroke="#14161A" stroke-width="2"/>
    <text x="76" y="33" font-family="Bricolage Grotesque" font-weight="700" font-size="16" fill="{TEXT_MAIN}">Dhanraj Kumar</text>
    <text x="76" y="52" font-family="Fragment Mono" font-size="12" fill="{SAGE}">online · usually replies in a commit</text>
    {"".join(bubble_elements)}
    """

    chars = {
        "bricolage-500": all_text,
        "bricolage-700": "Dhanraj Kumar",
        "fragment-400": "online · usually replies in a commit",
    }
    (CARDS_DIR / "02-about.svg").write_text(
        wrap_svg(W, H, "\n".join(keyframes), defs, body, chars), encoding="utf-8"
    )


# ---------------------------------------------------------------------------
# Card 03: Tech Stack (36 Tools on 3 Tilted 3D Rings)
# ---------------------------------------------------------------------------
def render_card_03():
    W, H = 1280, 420
    rings = [
        {
            "title": "LANGUAGES & CORE",
            "color": TANGERINE,
            "cx": 230,
            "cy": 225,
            "rx": 170,
            "ry": 56,
            "tilt": -14,
            "dir": 1,
            "dur": 22,
            "tools": [
                "python", "typescript", "javascript", "cplusplus", "html5", "css3",
                "gnubash", "graphql", "sqlite", "git", "linux", "github"
            ],
        },
        {
            "title": "DEEP LEARNING & AI",
            "color": BUTTER,
            "cx": 640,
            "cy": 225,
            "rx": 175,
            "ry": 58,
            "tilt": 12,
            "dir": -1,
            "dur": 25,
            "tools": [
                "pytorch", "tensorflow", "keras", "opencv", "numpy", "pandas",
                "scikitlearn", "jupyter", "huggingface", "python", "fastapi", "esp32"
            ],
        },
        {
            "title": "FULL STACK & CLOUD",
            "color": SAGE,
            "cx": 1050,
            "cy": 225,
            "rx": 170,
            "ry": 56,
            "tilt": -12,
            "dir": 1,
            "dur": 24,
            "tools": [
                "react", "nextdotjs", "nodedotjs", "express", "tailwindcss", "vite",
                "postgresql", "mongodb", "redis", "docker", "firebase", "n8n"
            ],
        },
    ]

    defs = """
    <radialGradient id="creamBall" cx="35%" cy="30%" r="68%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="55%" stop-color="#F5EFE6"/>
      <stop offset="88%" stop-color="#CFC6B8"/>
      <stop offset="100%" stop-color="#B7AD9E"/>
    </radialGradient>
    <filter id="ballShadow" x="-30%" y="-30%" width="160%" height="160%">
      <feDropShadow dx="0" dy="6" stdDeviation="4" flood-color="#000000" flood-opacity="0.55"/>
    </filter>
    """

    ring_groups = []
    title_chars = ""

    for r_idx, ring in enumerate(rings):
        title_chars += ring["title"]
        cx, cy = ring["cx"], ring["cy"]
        rx, ry = ring["rx"], ring["ry"]
        tilt_rad = math.radians(ring["tilt"])
        steps = 36

        back_items = []
        front_items = []

        for t_idx, tool_key in enumerate(ring["tools"]):
            ico = ICONS[tool_key]
            brand_col = darken_hex(ico["color"])
            base_phase = (t_idx / len(ring["tools"])) * 2 * math.pi

            trans_vals = []
            scale_vals = []
            op_front = []
            op_back = []

            for s in range(steps + 1):
                theta = base_phase + ring["dir"] * (s / steps) * 2 * math.pi
                lx = rx * math.cos(theta)
                ly = ry * math.sin(theta)
                # Apply tilt rotation
                px = cx + lx * math.cos(tilt_rad) - ly * math.sin(tilt_rad)
                py = cy + lx * math.sin(tilt_rad) + ly * math.cos(tilt_rad)
                depth = math.sin(theta)  # -1 (back) to +1 (front)
                sc = 0.72 + 0.34 * ((depth + 1) / 2)
                op = 0.45 + 0.55 * ((depth + 1) / 2)

                trans_vals.append(f"{px:.1f} {py:.1f}")
                scale_vals.append(f"{sc:.2f}")
                if depth >= 0:
                    op_front.append(f"{op:.2f}")
                    op_back.append("0")
                else:
                    op_front.append("0")
                    op_back.append(f"{op:.2f}")

            init_pos = trans_vals[0].split()
            init_sc = scale_vals[0]
            init_op_f = op_front[0]
            init_op_b = op_back[0]

            ball_graphic = (
                f'<circle r="21" fill="url(#creamBall)" stroke="#9E9486" stroke-width="0.8" filter="url(#ballShadow)"/>'
                f'<ellipse cx="-6" cy="-8" rx="7" ry="4" transform="rotate(-25 -6 -8)" fill="#FFFFFF" opacity="0.75"/>'
                f'<g transform="translate(-10,-10) scale(0.833)"><path d="{ico["path"]}" fill="{brand_col}"/></g>'
            )

            if STATIC:
                target = front_items if float(init_op_f) > 0 else back_items
                target.append(
                    f'<g transform="translate({init_pos[0]},{init_pos[1]}) scale({init_sc})" '
                    f'opacity="{max(float(init_op_f), float(init_op_b)):.2f}">{ball_graphic}</g>'
                )
            else:
                dur = f"{ring['dur']}s"
                back_items.append(
                    f'<g opacity="{init_op_b}">'
                    f'<animateTransform attributeName="transform" type="translate" values="{";".join(trans_vals)}" dur="{dur}" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="{";".join(op_back)}" dur="{dur}" repeatCount="indefinite" calcMode="discrete"/>'
                    f'<g><animateTransform attributeName="transform" type="scale" values="{";".join(scale_vals)}" dur="{dur}" repeatCount="indefinite"/>{ball_graphic}</g>'
                    f"</g>"
                )
                front_items.append(
                    f'<g opacity="{init_op_f}">'
                    f'<animateTransform attributeName="transform" type="translate" values="{";".join(trans_vals)}" dur="{dur}" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="{";".join(op_front)}" dur="{dur}" repeatCount="indefinite" calcMode="discrete"/>'
                    f'<g><animateTransform attributeName="transform" type="scale" values="{";".join(scale_vals)}" dur="{dur}" repeatCount="indefinite"/>{ball_graphic}</g>'
                    f"</g>"
                )

        ring_groups.append(
            f'<text x="{cx}" y="58" text-anchor="middle" font-family="Fragment Mono" font-size="13" fill="{ring["color"]}">{esc(ring["title"])}</text>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" transform="rotate({ring["tilt"]} {cx} {cy})" '
            f'stroke="{BORDER_CARD}" stroke-width="1.2" stroke-dasharray="3 5"/>'
            f'<g>{"".join(back_items)}</g>'
            f'<circle cx="{cx}" cy="{cy}" r="28" fill="#181A20" stroke="{ring["color"]}" stroke-width="1.5"/>'
            f'<circle cx="{cx}" cy="{cy}" r="10" fill="{ring["color"]}" opacity="0.85"/>'
            f'<g>{"".join(front_items)}</g>'
        )

    body = (
        f'<text x="36" y="34" font-family="Fragment Mono" font-size="12" fill="{TEXT_MUTED}">3D ORBITAL TECH MATRIX · 36 TOOLS</text>'
        + "".join(ring_groups)
    )
    chars = {"fragment-400": "3D ORBITAL TECH MATRIX · 36 TOOLS" + title_chars}
    (CARDS_DIR / "03-tech-stack.svg").write_text(wrap_svg(W, H, "", defs, body, chars), encoding="utf-8")


# ---------------------------------------------------------------------------
# Card 04a & 04b: Half Cards (Stats Isometric Bars + Rank Coin & 3D Donut)
# ---------------------------------------------------------------------------
def render_card_04(data: dict):
    # --- 04a: GitHub Stats (630x340) ---
    W, H = 630, 340
    metrics = [
        ("Commits", data["commits"], TANGERINE),
        ("Stars", data["stars"], BUTTER),
        ("PRs", data["prs"], SAGE),
        ("Issues", data["issues"], BLUSH),
        ("Repos", data["repos_count"], "#E59866"),
    ]
    max_log = max(math.log10(m[1] + 1) for m in metrics) or 1

    # Compute Rank
    score = data["commits"] * 0.5 + data["stars"] * 3 + data["prs"] * 4 + data["followers"] * 2
    if score >= 1200:
        rank = "S"
    elif score >= 800:
        rank = "A+"
    elif score >= 500:
        rank = "A"
    elif score >= 300:
        rank = "A-"
    elif score >= 150:
        rank = "B+"
    else:
        rank = "B"

    bars_svg = []
    floor_y = 268
    for i, (lbl, val, col) in enumerate(metrics):
        bx = 44 + i * 74
        bh = max(24, (math.log10(val + 1) / max_log) * 155)
        top_y = floor_y - bh
        w_bar = 36
        iso_dx, iso_dy = 14, -9

        # Front face, right face, top diamond
        front = f"M{bx},{floor_y} L{bx},{top_y:.1f} L{bx+w_bar},{top_y:.1f} L{bx+w_bar},{floor_y} Z"
        right = f"M{bx+w_bar},{floor_y} L{bx+w_bar},{top_y:.1f} L{bx+w_bar+iso_dx},{top_y+iso_dy:.1f} L{bx+w_bar+iso_dx},{floor_y+iso_dy} Z"
        top = f"M{bx},{top_y:.1f} L{bx+iso_dx},{top_y+iso_dy:.1f} L{bx+w_bar+iso_dx},{top_y+iso_dy:.1f} L{bx+w_bar},{top_y:.1f} Z"

        bars_svg.append(
            f'<g class="iso-bar" style="animation-delay:{i*0.12}s">'
            f'<path d="{front}" fill="{col}"/>'
            f'<path d="{right}" fill="{darken_hex(col, 0.72)}"/>'
            f'<path d="{top}" fill="#FFF5E6" opacity="0.45"/>'
            f'<path d="{top}" fill="{col}" opacity="0.7"/>'
            f'<text x="{bx + w_bar/2 + 6:.1f}" y="{top_y - 15:.1f}" text-anchor="middle" '
            f'font-family="Bricolage Grotesque" font-weight="700" font-size="14" fill="{TEXT_MAIN}">{val}</text>'
            f'<text x="{bx + w_bar/2}" y="{floor_y + 22}" text-anchor="middle" '
            f'font-family="Fragment Mono" font-size="11" fill="{TEXT_MUTED}">{esc(lbl)}</text>'
            f"</g>"
        )

    defs_a = f"""
    <linearGradient id="goldCoin" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFF0A8"/>
      <stop offset="45%" stop-color="{BUTTER}"/>
      <stop offset="100%" stop-color="#C88A1E"/>
    </linearGradient>
    """
    css_a = """
    @keyframes coinFlip {
      0%, 75% { transform: scaleX(1); }
      85% { transform: scaleX(0.08); }
      95%, 100% { transform: scaleX(1); }
    }
    .gold-coin { transform-origin: 515px 175px; animation: coinFlip 6s ease-in-out infinite; }
    """
    body_a = f"""
    <text x="28" y="38" font-family="Bricolage Grotesque" font-weight="700" font-size="20" fill="{TEXT_MAIN}">GitHub Stats</text>
    <text x="28" y="58" font-family="Fragment Mono" font-size="12" fill="{TEXT_MUTED}">LOG-SCALED ISOMETRIC METRICS</text>
    <line x1="28" y1="{floor_y}" x2="415" y2="{floor_y}" stroke="{BORDER_CARD}" stroke-width="1.5"/>
    {"".join(bars_svg)}

    <!-- Gold 3D Rank Coin -->
    <g class="gold-coin">
      <circle cx="521" cy="179" r="64" fill="#8C5E10"/>
      <circle cx="515" cy="175" r="64" fill="url(#goldCoin)" stroke="#FFF3B8" stroke-width="2.5"/>
      <circle cx="515" cy="175" r="53" fill="none" stroke="#9E6D14" stroke-width="1.5" stroke-dasharray="4 3"/>
      <text x="515" y="191" text-anchor="middle" font-family="Bricolage Grotesque" font-weight="800" font-size="48" fill="#2A1C04">{esc(rank)}</text>
      <text x="515" y="213" text-anchor="middle" font-family="Fragment Mono" font-size="10" fill="#4A3208">DEV RANK</text>
    </g>
    """
    chars_a = {
        "bricolage-700": "GitHub Stats" + "".join(str(m[1]) for m in metrics),
        "bricolage-800": rank,
        "fragment-400": "LOG-SCALED ISOMETRIC METRICS DEV RANK" + "".join(m[0] for m in metrics),
    }
    (CARDS_DIR / "04a-stats.svg").write_text(wrap_svg(W, H, css_a, defs_a, body_a, chars_a), encoding="utf-8")

    # --- 04b: Most Used Languages 3D Donut (630x340) ---
    langs = data["languages"]
    palette = [TANGERINE, BUTTER, SAGE, BLUSH, "#D98A5F"]
    cx, cy = 195, 182
    rx, ry = 122, 68
    irx, iry = 62, 34
    depth = 22

    slices_svg = []
    legend_svg = []
    start_ang = -math.pi * 0.75

    for i, lg in enumerate(langs):
        col = palette[i % len(palette)]
        sweep = (lg["pct"] / 100.0) * 2 * math.pi
        end_ang = start_ang + sweep

        # Outer arc points
        x1, y1 = cx + rx * math.cos(start_ang), cy + ry * math.sin(start_ang)
        x2, y2 = cx + rx * math.cos(end_ang), cy + ry * math.sin(end_ang)
        ix1, iy1 = cx + irx * math.cos(start_ang), cy + iry * math.sin(start_ang)
        ix2, iy2 = cx + irx * math.cos(end_ang), cy + iry * math.sin(end_ang)
        large = 1 if sweep > math.pi else 0

        top_path = (
            f"M {x1:.1f} {y1:.1f} A {rx} {ry} 0 {large} 1 {x2:.1f} {y2:.1f} "
            f"L {ix2:.1f} {iy2:.1f} A {irx} {iry} 0 {large} 0 {ix1:.1f} {iy1:.1f} Z"
        )
        wall_path = (
            f"M {x1:.1f} {y1:.1f} A {rx} {ry} 0 {large} 1 {x2:.1f} {y2:.1f} "
            f"L {x2:.1f} {y2 + depth:.1f} A {rx} {ry} 0 {large} 0 {x1:.1f} {y1 + depth:.1f} Z"
        )
        lift_cls = "top-slice" if i == 0 else ""
        slices_svg.append(
            f'<g class="{lift_cls}">'
            f'<path d="{wall_path}" fill="{darken_hex(col, 0.65)}"/>'
            f'<path d="{top_path}" fill="{col}" stroke="{BG_CARD}" stroke-width="1.5"/>'
            f"</g>"
        )

        ly = 102 + i * 42
        legend_svg.append(
            f'<g transform="translate(365, {ly})">'
            f'<rect width="14" height="14" rx="4" fill="{col}"/>'
            f'<text x="24" y="12" font-family="Bricolage Grotesque" font-weight="700" font-size="14" fill="{TEXT_MAIN}">{esc(lg["name"])}</text>'
            f'<text x="225" y="12" text-anchor="end" font-family="Fragment Mono" font-size="13" fill="{TEXT_MUTED}">{lg["pct"]:.1f}%</text>'
            f"</g>"
        )
        start_ang = end_ang

    css_b = """
    @keyframes sliceLift {
      0%, 25%, 100% { transform: translateY(0); }
      50%, 75% { transform: translateY(-12px); }
    }
    .top-slice { animation: sliceLift 5s ease-in-out infinite; }
    """
    body_b = f"""
    <text x="28" y="38" font-family="Bricolage Grotesque" font-weight="700" font-size="20" fill="{TEXT_MAIN}">Most Used Languages</text>
    <text x="28" y="58" font-family="Fragment Mono" font-size="12" fill="{TEXT_MUTED}">3D EXTRUDED CODEBASE DISTRIBUTION</text>
    {"".join(slices_svg)}
    {"".join(legend_svg)}
    """
    chars_b = {
        "bricolage-700": "Most Used Languages" + "".join(l["name"] for l in langs),
        "fragment-400": "3D EXTRUDED CODEBASE DISTRIBUTION" + "".join(f"{l['pct']:.1f}%" for l in langs),
    }
    (CARDS_DIR / "04b-languages.svg").write_text(wrap_svg(W, H, css_b, "", body_b, chars_b), encoding="utf-8")


# ---------------------------------------------------------------------------
# Card 05: Streak Card
# ---------------------------------------------------------------------------
def render_card_05(data: dict):
    W, H = 1280, 220
    all_days = [d for w in data["weeks"] for d in w]
    total_contribs = data["total_contributions"]

    # Compute longest & current streaks
    longest = 0
    longest_range = ("N/A", "N/A")
    cur_run = 0
    run_start = ""
    for d in all_days:
        if d["count"] > 0:
            if cur_run == 0:
                run_start = d["date"]
            cur_run += 1
            if cur_run >= longest:
                longest = cur_run
                longest_range = (run_start, d["date"])
        else:
            cur_run = 0

    # Current streak from end
    current = 0
    cur_start = all_days[-1]["date"] if all_days else ""
    cur_end = cur_start
    for d in reversed(all_days):
        if d["count"] > 0:
            current += 1
            cur_start = d["date"]
        elif current > 0:
            break

    first_date = all_days[0]["date"] if all_days else "2026-01-01"
    last_date = all_days[-1]["date"] if all_days else "2026-12-01"

    css = """
    @keyframes flameFlicker {
      0%, 100% { transform: scale(1) rotate(-2deg); }
      50% { transform: scale(1.1) rotate(3deg); }
    }
    .flame-anim { transform-origin: 640px 52px; animation: flameFlicker 1.4s ease-in-out infinite; }
    """
    body = f"""
    <!-- Left: Total Contributions -->
    <text x="215" y="68" text-anchor="middle" font-family="Fragment Mono" font-size="13" fill="{TEXT_MUTED}">TOTAL CONTRIBUTIONS</text>
    <text x="215" y="132" text-anchor="middle" font-family="Bricolage Grotesque" font-weight="800" font-size="54" fill="{TEXT_MAIN}">{total_contribs:,}</text>
    <text x="215" y="168" text-anchor="middle" font-family="Fragment Mono" font-size="12" fill="{SAGE}">{first_date} → {last_date}</text>

    <line x1="426" y1="32" x2="426" y2="188" stroke="{BORDER_CARD}" stroke-width="1"/>

    <!-- Center: Current Streak with Flame & Progress Ring -->
    <circle cx="640" cy="110" r="76" stroke="#1E2128" stroke-width="8"/>
    <circle cx="640" cy="110" r="76" stroke="{TANGERINE}" stroke-width="8" stroke-dasharray="360 478" stroke-linecap="round" transform="rotate(-90 640 110)"/>
    <path class="flame-anim" d="M640 28c-5 8-12 13-12 22a12 12 0 0 0 24 0c0-5-3-9-6-13-1 3-3 5-5 5 1-5 0-10-1-14z" fill="{BUTTER}"/>
    <text x="640" y="124" text-anchor="middle" font-family="Bricolage Grotesque" font-weight="800" font-size="44" fill="{TANGERINE}">{current}</text>
    <text x="640" y="148" text-anchor="middle" font-family="Fragment Mono" font-size="11" fill="{TEXT_MAIN}">CURRENT STREAK</text>
    <text x="640" y="204" text-anchor="middle" font-family="Fragment Mono" font-size="12" fill="{TEXT_MUTED}">{cur_start} → {cur_end}</text>

    <line x1="854" y1="32" x2="854" y2="188" stroke="{BORDER_CARD}" stroke-width="1"/>

    <!-- Right: Longest Streak -->
    <text x="1065" y="68" text-anchor="middle" font-family="Fragment Mono" font-size="13" fill="{TEXT_MUTED}">LONGEST STREAK</text>
    <text x="1065" y="132" text-anchor="middle" font-family="Bricolage Grotesque" font-weight="800" font-size="54" fill="{BUTTER}">{longest}d</text>
    <text x="1065" y="168" text-anchor="middle" font-family="Fragment Mono" font-size="12" fill="{TEXT_MUTED}">{longest_range[0]} → {longest_range[1]}</text>
    """
    chars = {
        "bricolage-800": f"{total_contribs:,}{current}{longest}d",
        "fragment-400": f"TOTAL CONTRIBUTIONS CURRENT STREAK LONGEST STREAK {first_date}{last_date}{cur_start}{cur_end}{longest_range[0]}{longest_range[1]}→",
    }
    (CARDS_DIR / "05-streak.svg").write_text(wrap_svg(W, H, css, "", body, chars), encoding="utf-8")


# ---------------------------------------------------------------------------
# Card 06: Contribution Tetris (53x7 Grid + Gantry Crane + Light Sweep)
# ---------------------------------------------------------------------------
def render_card_06(data: dict):
    W, H = 1280, 310
    weeks = data["weeks"][-53:]
    while len(weeks) < 53:
        weeks.insert(0, [{"date": "2026-01-01", "count": 0} for _ in range(7)])

    max_day = max((d["count"] for w in weeks for d in w), default=1) or 1
    grid_x, grid_y = 76, 98
    cell_sz, gap = 17, 4
    step = cell_sz + gap

    # Find busiest day
    busiest = (0, 0, 0, "")
    for wi, w in enumerate(weeks):
        for di, d in enumerate(w):
            if d["count"] > busiest[2]:
                busiest = (wi, di, d["count"], d["date"])

    cells_svg = []
    month_labels = []
    last_month = ""

    for wi, w in enumerate(weeks):
        col_x = grid_x + wi * step
        m_str = w[0]["date"][5:7]
        m_names = {"01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr", "05": "May", "06": "Jun",
                   "07": "Jul", "08": "Aug", "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec"}
        if m_str != last_month and wi < 51:
            last_month = m_str
            month_labels.append(
                f'<text x="{col_x}" y="86" font-family="Fragment Mono" font-size="11" fill="{TEXT_MUTED}">{m_names.get(m_str, "")}</text>'
            )

        for di, d in enumerate(w):
            cy = grid_y + di * step
            col = heat_color(d["count"], max_day)
            is_today = (wi == len(weeks) - 1 and di == len(w) - 1)
            cls = "today-cell" if is_today else "tetris-cell"
            delay = (wi * 0.085) + (di * 0.012)
            cells_svg.append(
                f'<rect class="{cls}" x="{col_x}" y="{cy}" width="{cell_sz}" height="{cell_sz}" rx="3.5" '
                f'fill="{col}" style="animation-delay:{delay:.3f}s"/>'
            )

    # Gantry crane synced across 53 columns
    end_x = grid_x + 52 * step + cell_sz / 2
    start_x = grid_x + cell_sz / 2
    bx_tip = grid_x + busiest[0] * step + cell_sz / 2
    by_tip = grid_y + busiest[1] * step

    defs = f"""
    <linearGradient id="tetrisSweep" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="gridClip">
      <rect x="{grid_x}" y="{grid_y}" width="{53 * step}" height="{7 * step}" rx="4"/>
    </clipPath>
    """

    css = f"""
    @keyframes tetrisDrop {{
      0% {{ opacity: 0; transform: translateY(-48px); }}
      8% {{ opacity: 1; transform: translateY(3px); }}
      12%, 82% {{ opacity: 1; transform: translateY(0); }}
      90% {{ opacity: 1; transform: scale(1.22); }}
      96%, 100% {{ opacity: 0; transform: scale(0.1); }}
    }}
    @keyframes craneMove {{
      0% {{ transform: translateX({start_x}px); }}
      35% {{ transform: translateX({end_x}px); }}
      85% {{ transform: translateX({end_x}px); }}
      100% {{ transform: translateX({start_x}px); }}
    }}
    @keyframes todayPulse {{
      0%, 100% {{ stroke: {TANGERINE}; stroke-width: 2; }}
      50% {{ stroke: #FFFFFF; stroke-width: 3; }}
    }}
    @keyframes gridLightSweep {{
      0%, 40% {{ transform: translateX(-160px); opacity: 0; }}
      48% {{ opacity: 1; }}
      72% {{ transform: translateX({53 * step + 160}px); opacity: 1; }}
      78%, 100% {{ opacity: 0; }}
    }}
    .tetris-cell {{ transform-box: fill-box; transform-origin: center; animation: tetrisDrop 16s cubic-bezier(0.34, 1.56, 0.64, 1) infinite; }}
    .today-cell {{ animation: todayPulse 1.6s ease-in-out infinite; }}
    .crane-trolley {{ transform: translateX({end_x if STATIC else start_x}px); animation: craneMove 16s linear infinite; }}
    .light-sweep {{ opacity: 0; animation: gridLightSweep 16s ease-in-out infinite; }}
    """

    weekdays = [("Mon", 1), ("Wed", 3), ("Fri", 5)]
    wd_svg = [
        f'<text x="36" y="{grid_y + idx * step + 13}" font-family="Fragment Mono" font-size="11" fill="{TEXT_MUTED}">{lbl}</text>'
        for lbl, idx in weekdays
    ]

    legend_items = [
        f'<rect x="{1070 + i * 22}" y="268" width="15" height="15" rx="3" fill="{c}"/>'
        for i, c in enumerate(HEAT_SCALE)
    ]

    body = f"""
    <text x="36" y="36" font-family="Bricolage Grotesque" font-weight="700" font-size="20" fill="{TEXT_MAIN}">Contribution Tetris</text>
    <text x="242" y="36" font-family="Fragment Mono" font-size="12" fill="{TANGERINE}">53×7 ANNUAL BUILD</text>

    <!-- Gantry Rail & Crane -->
    <line x1="{grid_x - 10}" y1="54" x2="{grid_x + 53 * step + 10}" y2="54" stroke="{BORDER_CARD}" stroke-width="3"/>
    <g class="crane-trolley">
      <rect x="-14" y="46" width="28" height="14" rx="4" fill="{BUTTER}"/>
      <line x1="0" y1="60" x2="0" y2="74" stroke="{TEXT_MUTED}" stroke-width="2"/>
      <path d="M-7 74 L0 69 L7 74" stroke="{BUTTER}" stroke-width="2" fill="none"/>
      <rect x="-6" y="74" width="12" height="10" rx="2" fill="{TANGERINE}"/>
    </g>

    {"".join(month_labels)}
    {"".join(wd_svg)}
    <g>{"".join(cells_svg)}</g>
    <g clip-path="url(#gridClip)">
      <rect class="light-sweep" x="{grid_x}" y="{grid_y}" width="110" height="{7 * step}" fill="url(#tetrisSweep)"/>
    </g>

    <!-- Busiest Day Tooltip -->
    <g transform="translate({min(W - 180, max(80, bx_tip - 68)):.1f}, {max(58, by_tip - 32):.1f})">
      <rect width="136" height="24" rx="6" fill="#1E222A" stroke="{BUTTER}" stroke-width="1"/>
      <text x="68" y="16" text-anchor="middle" font-family="Fragment Mono" font-size="11" fill="{BUTTER}">Peak: {busiest[2]} commits</text>
    </g>

    <!-- Less to More Legend -->
    <text x="1032" y="280" font-family="Fragment Mono" font-size="11" fill="{TEXT_MUTED}">Less</text>
    {"".join(legend_items)}
    <text x="1208" y="280" font-family="Fragment Mono" font-size="11" fill="{TEXT_MUTED}">More</text>
    """
    chars = {
        "bricolage-700": "Contribution Tetris",
        "fragment-400": f"53×7 ANNUAL BUILD JanFebMarAprMayJunJulAugSepOctNovDec MonWedFri LessMore Peak: {busiest[2]} commits",
    }
    (CARDS_DIR / "06-tetris.svg").write_text(wrap_svg(W, H, css, defs, body, chars), encoding="utf-8")


# ---------------------------------------------------------------------------
# Card 07: Contribution Activity (Last 60 Days 3D Extruded Ribbon)
# ---------------------------------------------------------------------------
def render_card_07(data: dict):
    W, H = 1280, 320
    all_days = [d for w in data["weeks"] for d in w][-60:]
    while len(all_days) < 60:
        all_days.insert(0, {"date": "2026-10-01", "count": 0})

    max_c = max((d["count"] for d in all_days), default=1) or 1
    peak_idx = max(range(len(all_days)), key=lambda i: all_days[i]["count"])
    peak_val = all_days[peak_idx]["count"]

    base_x, base_y = 70, 255
    step_x = 18.8
    iso_dx, iso_dy = 22, -16

    # Isometric floor grid lines
    floor_lines = []
    for g in range(5):
        gy = base_y - g * 35
        floor_lines.append(
            f'<line x1="{base_x}" y1="{gy}" x2="{base_x + 59 * step_x}" y2="{gy}" stroke="#1B1D22" stroke-width="1"/>'
        )

    pts_front = []
    pts_back = []
    for i, d in enumerate(all_days):
        h_px = 10 + (d["count"] / max_c) * 145
        fx = base_x + i * step_x
        fy = base_y - h_px
        pts_front.append((fx, fy, d["count"]))
        pts_back.append((fx + iso_dx, fy + iso_dy))

    # Roof quads shaded butter -> tangerine by height
    roof_quads = []
    for i in range(len(pts_front) - 1):
        x1, y1, c1 = pts_front[i]
        x2, y2, c2 = pts_front[i + 1]
        bx1, by1 = pts_back[i]
        bx2, by2 = pts_back[i + 1]
        ratio = ((c1 + c2) / 2) / max_c
        qcol = TANGERINE if ratio > 0.55 else BUTTER
        quad = f"M{x1:.1f},{y1:.1f} L{bx1:.1f},{by1:.1f} L{bx2:.1f},{by2:.1f} L{x2:.1f},{y2:.1f} Z"
        roof_quads.append(f'<path d="{quad}" fill="{qcol}" stroke="{BG_CARD}" stroke-width="0.6"/>')

    # Front face polygon
    front_poly = (
        f"M{pts_front[0][0]:.1f},{base_y} "
        + " ".join(f"L{x:.1f},{y:.1f}" for x, y, _ in pts_front)
        + f" L{pts_front[-1][0]:.1f},{base_y} Z"
    )
    ridge_path = f"M{pts_front[0][0]:.1f},{pts_front[0][1]:.1f} " + " ".join(
        f"L{x:.1f},{y:.1f}" for x, y, _ in pts_front[1:]
    )

    px_peak, py_peak, _ = pts_front[peak_idx]

    defs = f"""
    <linearGradient id="ribbonFront" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="#1E1815" stop-opacity="0.45"/>
    </linearGradient>
    """
    css = """
    @keyframes ribbonRise {
      0% { transform: scaleY(0.05); opacity: 0.2; }
      100% { transform: scaleY(1); opacity: 1; }
    }
    .ribbon-mesh { transform-origin: 640px 255px; animation: ribbonRise 1.4s cubic-bezier(0.22, 1, 0.36, 1) forwards; }
    """

    rider = ""
    if not STATIC:
        rider = (
            f'<circle r="6" fill="#FFFFFF" stroke="{TANGERINE}" stroke-width="3">'
            f'<animateMotion dur="7s" repeatCount="indefinite" path="{ridge_path}"/>'
            f"</circle>"
        )

    body = f"""
    <text x="36" y="38" font-family="Bricolage Grotesque" font-weight="700" font-size="20" fill="{TEXT_MAIN}">Contribution Activity</text>
    <text x="255" y="38" font-family="Fragment Mono" font-size="12" fill="{SAGE}">LAST 60 DAYS · 3D EXTRUDED RIBBON</text>
    {"".join(floor_lines)}
    <g class="ribbon-mesh">
      <path d="{front_poly}" fill="url(#ribbonFront)"/>
      {"".join(roof_quads)}
      {rider}
    </g>
    <!-- Peak Tag -->
    <g transform="translate({min(W - 160, max(50, px_peak - 55)):.1f}, {max(46, py_peak - 42):.1f})">
      <rect width="128" height="24" rx="12" fill="#1A1D24" stroke="{TANGERINE}" stroke-width="1.2"/>
      <text x="64" y="16" text-anchor="middle" font-family="Fragment Mono" font-size="11" fill="{TANGERINE}">Peak: {peak_val} / day</text>
    </g>
    """
    chars = {
        "bricolage-700": "Contribution Activity",
        "fragment-400": f"LAST 60 DAYS · 3D EXTRUDED RIBBON Peak: {peak_val} / day",
    }
    (CARDS_DIR / "07-activity.svg").write_text(wrap_svg(W, H, css, defs, body, chars), encoding="utf-8")


# ---------------------------------------------------------------------------
# Card 08: Trophy Cabinet (7 Auto-Ranked 3D Metal Trophies)
# ---------------------------------------------------------------------------
def render_card_08(data: dict):
    W, H = 1280, 310
    specs = [
        ("COMMITS", data["commits"], (200, 500, 1000)),
        ("STARS", data["stars"], (10, 50, 150)),
        ("PULL REQS", data["prs"], (10, 30, 80)),
        ("REPOS", data["repos_count"], (10, 25, 50)),
        ("FOLLOWERS", data["followers"], (15, 40, 100)),
        ("ISSUES", data["issues"], (5, 20, 50)),
        ("TENURE", data["years"], (1, 3, 5)),
    ]

    defs = """
    <linearGradient id="metalGold" x1="0%" y1="0%" x2="100%" y2="0%" spreadMethod="reflect">
      <stop offset="0%" stop-color="#B87A14"/>
      <stop offset="35%" stop-color="#FFE680"/>
      <stop offset="50%" stop-color="#FFF9D6"/>
      <stop offset="65%" stop-color="#FFD45C"/>
      <stop offset="100%" stop-color="#9E650C"/>
      <animate attributeName="x1" values="0%;100%" dur="4s" repeatCount="indefinite"/>
      <animate attributeName="x2" values="100%;200%" dur="4s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="metalSilver" x1="0%" y1="0%" x2="100%" y2="0%" spreadMethod="reflect">
      <stop offset="0%" stop-color="#7D8491"/>
      <stop offset="40%" stop-color="#E6ECF5"/>
      <stop offset="50%" stop-color="#FFFFFF"/>
      <stop offset="60%" stop-color="#C8D0DC"/>
      <stop offset="100%" stop-color="#6B7280"/>
      <animate attributeName="x1" values="0%;100%" dur="4.5s" repeatCount="indefinite"/>
      <animate attributeName="x2" values="100%;200%" dur="4.5s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="metalBronze" x1="0%" y1="0%" x2="100%" y2="0%" spreadMethod="reflect">
      <stop offset="0%" stop-color="#7A4424"/>
      <stop offset="40%" stop-color="#E6A173"/>
      <stop offset="50%" stop-color="#FFD2B3"/>
      <stop offset="60%" stop-color="#C77D4E"/>
      <stop offset="100%" stop-color="#66361A"/>
      <animate attributeName="x1" values="0%;100%" dur="5s" repeatCount="indefinite"/>
      <animate attributeName="x2" values="100%;200%" dur="5s" repeatCount="indefinite"/>
    </linearGradient>
    <radialGradient id="spotBeam" cx="50%" cy="0%" r="100%">
      <stop offset="0%" stop-color="#FFF5D6" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#FFF5D6" stop-opacity="0"/>
    </radialGradient>
    """

    css = """
    @keyframes trophyFloat {
      0%, 100% { transform: translateY(0); }
      50% { transform: translateY(-7px); }
    }
    .trophy-cup { animation: trophyFloat 3.4s ease-in-out infinite; }
    """

    trophies_svg = []
    all_chars = "Trophy Cabinet GOLD SILVER BRONZE"
    for i, (label, val, (t_b, t_s, t_g)) in enumerate(specs):
        cx = 104 + i * 178
        if val >= t_g:
            tier, grad, target, accent = "GOLD", "url(#metalGold)", t_g, BUTTER
        elif val >= t_s:
            tier, grad, target, accent = "SILVER", "url(#metalSilver)", t_g, "#D1D5DB"
        else:
            tier, grad, target, accent = "BRONZE", "url(#metalBronze)", t_s, TANGERINE

        pct = min(1.0, val / max(1, target))
        all_chars += f"{label}{val}"

        trophies_svg.append(
            f'<g transform="translate({cx}, 0)">'
            # Spotlight beam
            f'<polygon points="-18,52 18,52 54,230 -54,230" fill="url(#spotBeam)"/>'
            # Floating 3D Trophy Cup
            f'<g class="trophy-cup" style="animation-delay:{i * 0.25}s">'
            f'<path d="M-24 92 H24 L18 136 C16 148 -16 148 -18 136 Z" fill="{grad}"/>'
            f'<path d="M-24 100 C-36 100 -36 122 -21 124" fill="none" stroke="{grad}" stroke-width="4"/>'
            f'<path d="M24 100 C36 100 36 122 21 124" fill="none" stroke="{grad}" stroke-width="4"/>'
            f'<rect x="-6" y="145" width="12" height="18" fill="{grad}"/>'
            f'<rect x="-18" y="163" width="36" height="8" rx="3" fill="{grad}"/>'
            f'<text x="0" y="124" text-anchor="middle" font-family="Bricolage Grotesque" font-weight="800" font-size="13" fill="#1C1408">{tier[0]}</text>'
            f"</g>"
            # 3D Pedestal
            f'<ellipse cx="0" cy="204" rx="42" ry="12" fill="#262A33"/>'
            f'<rect x="-42" y="204" width="84" height="22" fill="#191C22"/>'
            f'<ellipse cx="0" cy="226" rx="42" ry="12" fill="#14161B"/>'
            # Labels & Progress Bar
            f'<text x="0" y="254" text-anchor="middle" font-family="Fragment Mono" font-size="11" fill="{accent}">{tier} · {val}</text>'
            f'<text x="0" y="271" text-anchor="middle" font-family="Bricolage Grotesque" font-weight="700" font-size="13" fill="{TEXT_MAIN}">{esc(label)}</text>'
            f'<rect x="-46" y="280" width="92" height="6" rx="3" fill="#1E2128"/>'
            f'<rect x="-46" y="280" width="{92 * pct:.1f}" height="6" rx="3" fill="{accent}"/>'
            f"</g>"
        )

    body = (
        f'<text x="36" y="38" font-family="Bricolage Grotesque" font-weight="700" font-size="20" fill="{TEXT_MAIN}">Trophy Cabinet</text>'
        + "".join(trophies_svg)
    )
    chars = {"bricolage-700": all_chars, "bricolage-800": "GSB", "fragment-400": all_chars}
    (CARDS_DIR / "08-trophies.svg").write_text(wrap_svg(W, H, css, defs, body, chars), encoding="utf-8")


# ---------------------------------------------------------------------------
# Card 09: GitHub Achievements (Hexagon Badges + Original Glyphs + Tier Chips)
# ---------------------------------------------------------------------------
def render_card_09(data: dict):
    W, H = 1280, 250
    achs = data["achievements"][:6]
    accents = [TANGERINE, BUTTER, SAGE, BLUSH, TANGERINE, SAGE]
    glyphs = [
        "M-12 6 L0 -12 L12 6 L4 6 L4 14 L-4 14 L-4 6 Z",
        "M-10 -8 L10 -8 L2 2 L10 12 L-10 12 L-2 2 Z",
        "M-4 -14 L8 -2 L0 -2 L6 14 L-8 0 L0 0 Z",
        "M-10 0 A6 6 0 1 1 0 -6 A6 6 0 1 1 10 0 L0 12 Z",
        "M0 -14 L4 -4 L14 -4 L6 3 L9 13 L0 7 L-9 13 L-6 3 L-14 -4 L-4 -4 Z",
        "M-12 -10 H12 V4 C12 11 0 15 0 15 C0 15 -12 11 -12 4 Z",
    ]

    css = """
    @keyframes hexSpinFlip {
      0%, 72%, 100% { transform: scaleX(1) rotate(0deg); }
      82% { transform: scaleX(0.1) rotate(8deg); }
      92% { transform: scaleX(1) rotate(0deg); }
    }
    .hex-badge { animation: hexSpinFlip 7s ease-in-out infinite; }
    """

    badges_svg = []
    all_chars = "GitHub Achievements"
    for i, item in enumerate(achs):
        cx = 120 + i * 208
        cy = 132
        col = accents[i % len(accents)]
        r = 52
        pts = " ".join(
            f"{cx + r * math.cos(math.radians(60 * k - 30)):.1f},{cy + r * math.sin(math.radians(60 * k - 30)):.1f}"
            for k in range(6)
        )
        tier_chip = ""
        if item["tier"]:
            all_chars += item["tier"]
            tier_chip = (
                f'<rect x="{cx + 22}" y="{cy + 26}" width="32" height="20" rx="10" fill="{col}"/>'
                f'<text x="{cx + 38}" y="{cy + 40}" text-anchor="middle" font-family="Fragment Mono" font-size="11" fill="#0F1012">{esc(item["tier"])}</text>'
            )

        all_chars += item["name"]
        badges_svg.append(
            f'<g class="hex-badge" style="transform-origin:{cx}px {cy}px;animation-delay:{i * 0.45}s">'
            f'<polygon points="{pts}" fill="#171A21" stroke="{col}" stroke-width="2.5"/>'
            f'<g transform="translate({cx},{cy})"><path d="{glyphs[i % len(glyphs)]}" fill="{col}"/></g>'
            f"{tier_chip}"
            f'<text x="{cx}" y="214" text-anchor="middle" font-family="Bricolage Grotesque" font-weight="700" font-size="14" fill="{TEXT_MAIN}">{esc(item["name"])}</text>'
            f"</g>"
        )

    body = (
        f'<text x="36" y="38" font-family="Bricolage Grotesque" font-weight="700" font-size="20" fill="{TEXT_MAIN}">GitHub Achievements</text>'
        + "".join(badges_svg)
    )
    chars = {"bricolage-700": all_chars, "fragment-400": "x2x3"}
    (CARDS_DIR / "09-achievements.svg").write_text(wrap_svg(W, H, css, "", body, chars), encoding="utf-8")


# ---------------------------------------------------------------------------
# Card 10: Competitive Programming (4 Solid-Color Cards)
# ---------------------------------------------------------------------------
def render_card_10():
    W, H = 1280, 240
    platforms = [
        ("LeetCode", "leetcode", TANGERINE, "Profile linked", "DSA practice", 0.0),
        ("HackerRank", "hackerrank", BUTTER, "Profile linked", "Python & SQL practice", 0.0),
        ("CodeChef", "codechef", BLUSH, "Add profile", "Profile URL not provided", 0.0),
        ("GeeksforGeeks", "geeksforgeeks", SAGE, "Add profile", "Profile URL not provided", 0.0),
    ]

    defs = """
    <linearGradient id="cardShine" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """
    css = """
    @keyframes cpFloat {
      0%, 100% { transform: translateY(0); }
      50% { transform: translateY(-5px); }
    }
    .cp-card { animation: cpFloat 4s ease-in-out infinite; }
    """

    cards_svg = []
    all_chars = ""
    cw = 294
    for i, (name, icon_key, bg, stat, sub, pct) in enumerate(platforms):
        x = 24 + i * (cw + 18)
        y = 22
        ch = H - 44
        ico = ICONS[icon_key]
        all_chars += name + stat + sub

        cards_svg.append(
            f'<g class="cp-card" transform="translate({x},{y})" style="animation-delay:{i * 0.3}s">'
            f'<rect width="{cw}" height="{ch}" rx="16" fill="{bg}"/>'
            # Big faded logo watermark
            f'<g transform="translate({cw - 115}, {ch - 115}) scale(4.5)" opacity="0.13">'
            f'<path d="{ico["path"]}" fill="#0F1012"/>'
            f"</g>"
            # Shine overlay
            f'<rect width="{cw}" height="{ch}" rx="16" fill="url(#cardShine)"/>'
            f'<text x="22" y="42" font-family="Bricolage Grotesque" font-weight="800" font-size="22" fill="#0F1012">{esc(name)}</text>'
            f'<text x="22" y="96" font-family="Bricolage Grotesque" font-weight="800" font-size="28" fill="#0F1012">{esc(stat)}</text>'
            f'<text x="22" y="124" font-family="Fragment Mono" font-size="12" fill="#1F2228">{esc(sub)}</text>'
            f'<rect x="22" y="152" width="{cw - 44}" height="8" rx="4" fill="#0F1012" opacity="0.22"/>'
            f'<rect x="22" y="152" width="{(cw - 44) * pct:.1f}" height="8" rx="4" fill="#0F1012"/>'
            f"</g>"
        )

    chars = {"bricolage-800": all_chars, "fragment-400": all_chars}
    (CARDS_DIR / "10-competitive.svg").write_text(wrap_svg(W, H, css, defs, "".join(cards_svg), chars), encoding="utf-8")


# ---------------------------------------------------------------------------
# Card 11: Four Pinned-Repo Style Project Cards
# ---------------------------------------------------------------------------
def render_card_11(data: dict):
    W, H = 1280, 265
    repos = data["top_repos"][:4]
    bgs = [TANGERINE, BLUSH, SAGE, BUTTER]
    cw = 294

    cards_svg = []
    all_chars = "Public"

    for i, repo in enumerate(repos):
        x = 24 + i * (cw + 18)
        y = 22
        ch = H - 44
        bg = bgs[i % len(bgs)]
        all_chars += repo["name"] + repo["desc"] + repo["lang"]

        # Wrap description into two clean lines
        words = repo["desc"].split()
        line1, line2 = "", ""
        for w in words:
            if len(line1 + " " + w) <= 34:
                line1 = (line1 + " " + w).strip()
            elif len(line2 + " " + w) <= 34:
                line2 = (line2 + " " + w).strip()

        tech_chips = []
        tx = 148
        for tk in repo["tech"][:3]:
            ico = ICONS.get(tk, ICONS["python"])
            tech_chips.append(
                f'<g transform="translate({tx}, 168)">'
                f'<circle cx="13" cy="13" r="13" fill="#0F1012"/>'
                f'<g transform="translate(6,6) scale(0.58)"><path d="{ico["path"]}" fill="{bg}"/></g>'
                f"</g>"
            )
            tx += 32

        cards_svg.append(
            f'<a href="{esc(repo["url"])}" target="_blank">'
            f'<g transform="translate({x},{y})">'
            f'<rect width="{cw}" height="{ch}" rx="16" fill="{bg}"/>'
            f'<text x="20" y="40" font-family="Bricolage Grotesque" font-weight="800" font-size="19" fill="#0F1012">{esc(repo["name"])}</text>'
            f'<rect x="{cw - 74}" y="22" width="54" height="22" rx="11" fill="#0F1012" opacity="0.16"/>'
            f'<text x="{cw - 47}" y="37" text-anchor="middle" font-family="Fragment Mono" font-size="11" fill="#0F1012">Public</text>'
            f'<text x="20" y="78" font-family="Bricolage Grotesque" font-weight="500" font-size="14" fill="#181A1F">{esc(line1)}</text>'
            f'<text x="20" y="100" font-family="Bricolage Grotesque" font-weight="500" font-size="14" fill="#181A1F">{esc(line2)}</text>'
            # Language pill
            f'<rect x="20" y="168" width="114" height="26" rx="13" fill="#0F1012"/>'
            f'<circle cx="34" cy="181" r="4.5" fill="{bg}"/>'
            f'<text x="46" y="185" font-family="Fragment Mono" font-size="12" fill="{TEXT_MAIN}">{esc(repo["lang"])}</text>'
            f"{''.join(tech_chips)}"
            f"</g></a>"
        )

    chars = {"bricolage-500": all_chars, "bricolage-800": all_chars, "fragment-400": all_chars}
    (CARDS_DIR / "11-projects.svg").write_text(wrap_svg(W, H, "", "", "".join(cards_svg), chars), encoding="utf-8")


def render_card_11b():
    W, H = 1280, 518
    card_w, card_h, gap_x, gap_y = 398, 228, 18, 18
    projects = [
        {
            "category": "FULL STACK",
            "column": 0,
            "row": 0,
            "name": "taskflow-kanban",
            "description": "Kanban board with Node.js + Express REST API and drag-and-drop frontend",
            "tech": "Node.js · Express",
            "url": f"https://github.com/{USERNAME}/taskflow-kanban",
            "color": TANGERINE,
        },
        {
            "category": "FULL STACK",
            "column": 0,
            "row": 1,
            "name": "linksnip-url-shortener",
            "description": "URL shortener with click analytics, Flask + SQLite",
            "tech": "Flask · SQLite",
            "url": f"https://github.com/{USERNAME}/linksnip-url-shortener",
            "color": BLUSH,
        },
        {
            "category": "MACHINE LEARNING",
            "column": 1,
            "row": 0,
            "name": "digit-recognizer",
            "description": "Draw a digit and an ML model predicts it, scikit-learn + Flask",
            "tech": "scikit-learn · Flask",
            "url": f"https://github.com/{USERNAME}/digit-recognizer",
            "color": SAGE,
        },
        {
            "category": "MACHINE LEARNING",
            "column": 1,
            "row": 1,
            "name": "breast-cancer-predictor",
            "description": "ML classification with model comparison, tuning and a Flask app",
            "tech": "Python · Flask",
            "url": f"https://github.com/{USERNAME}/breast-cancer-predictor",
            "color": BUTTER,
        },
        {
            "category": "DATA SCIENCE",
            "column": 2,
            "row": 0,
            "name": "sales-insights-analysis",
            "description": "Sales data cleaning, KPIs and an HTML report with pandas",
            "tech": "pandas · Matplotlib",
            "url": f"https://github.com/{USERNAME}/sales-insights-analysis",
            "color": TANGERINE,
        },
        {
            "category": "DATA SCIENCE",
            "column": 2,
            "row": 1,
            "name": "customer-segmentation",
            "description": "RFM analysis and K-Means customer segments",
            "tech": "scikit-learn · K-Means",
            "url": f"https://github.com/{USERNAME}/customer-segmentation",
            "color": BLUSH,
        },
    ]

    def wrap_description(text: str, max_width: float) -> list[str]:
        lines, line = [], ""
        for word in text.split():
            candidate = f"{line} {word}".strip()
            if line and measure_text(candidate, "bricolage-500", 14) > max_width:
                lines.append(line)
                line = word
            else:
                line = candidate
        if line:
            lines.append(line)
        return lines

    cards_svg = []
    names = "".join(project["name"] for project in projects)
    descriptions = "".join(project["description"] for project in projects)
    categories = "".join(project["category"] for project in projects) + "Public"
    tech_labels = "".join(project["tech"] for project in projects)

    for project in projects:
        x = 24 + project["column"] * (card_w + gap_x)
        y = 22 + project["row"] * (card_h + gap_y)
        color = project["color"]
        category_w = measure_text(project["category"], "fragment-400", 11) + 18
        tech_w = measure_text(project["tech"], "fragment-400", 12) + 40
        description_lines = wrap_description(project["description"], card_w - 40)
        description_svg = "".join(
            f'<text x="20" y="{113 + i * 19}" font-family="Bricolage Grotesque" '
            f'font-weight="500" font-size="14" fill="#181A1F">{esc(line)}</text>'
            for i, line in enumerate(description_lines)
        )
        cards_svg.append(
            f'<a href="{esc(project["url"])}" target="_blank" rel="noopener">'
            f'<g transform="translate({x},{y})">'
            f'<rect width="{card_w}" height="{card_h}" rx="16" fill="{color}"/>'
            f'<rect x="20" y="18" width="{category_w:.1f}" height="22" rx="11" fill="#0F1012" opacity="0.14"/>'
            f'<text x="29" y="33" font-family="Fragment Mono" font-size="10" fill="#0F1012">{esc(project["category"])}</text>'
            f'<rect x="{card_w - 74}" y="18" width="54" height="22" rx="11" fill="#0F1012" opacity="0.16"/>'
            f'<text x="{card_w - 47}" y="33" text-anchor="middle" font-family="Fragment Mono" font-size="11" fill="#0F1012">Public</text>'
            f'<text x="20" y="78" font-family="Bricolage Grotesque" font-weight="800" font-size="19" fill="#0F1012">{esc(project["name"])}</text>'
            f'{description_svg}'
            f'<rect x="20" y="181" width="{tech_w:.1f}" height="26" rx="13" fill="#0F1012"/>'
            f'<circle cx="34" cy="194" r="4.5" fill="{color}"/>'
            f'<text x="46" y="198" font-family="Fragment Mono" font-size="12" fill="{TEXT_MAIN}">{esc(project["tech"])}</text>'
            f"</g></a>"
        )

    chars = {
        "bricolage-500": descriptions,
        "bricolage-800": names,
        "fragment-400": categories + tech_labels,
    }
    (CARDS_DIR / "11b-more-projects.svg").write_text(
        wrap_svg(W, H, "", "", "".join(cards_svg), chars), encoding="utf-8"
    )


# ---------------------------------------------------------------------------
# Card 12 & 13: Eight Link Buttons + Monospace Footer
# ---------------------------------------------------------------------------
def render_card_12_and_13():
    buttons = [
        ("12-btn-github.svg", "GitHub", "github", TANGERINE),
        ("12-btn-linkedin.svg", "LinkedIn", "linkedin", BUTTER),
        ("12-btn-email.svg", "Email", "gmail", BLUSH),
        ("12-btn-leetcode.svg", "LeetCode", "leetcode", TANGERINE),
        ("12-btn-codechef.svg", "CodeChef", "codechef", SAGE),
        ("12-btn-gfg.svg", "GFG", "geeksforgeeks", SAGE),
        ("12-btn-hackerrank.svg", "HackerRank", "hackerrank", BUTTER),
        ("12-btn-portfolio.svg", "Portfolio", "portfolio", TANGERINE),
    ]

    for fname, label, ikey, accent in buttons:
        W, H = 172, 64
        ico = ICONS[ikey]
        css = """
        @keyframes glowLine {
          0%, 100% { opacity: 0.45; }
          50% { opacity: 1; }
        }
        .glow-bar { animation: glowLine 2.4s ease-in-out infinite; }
        """
        body = (
            f'<g transform="translate(22, 20) scale(0.95)"><path d="{ico["path"]}" fill="{accent}"/></g>'
            f'<text x="54" y="37" font-family="Bricolage Grotesque" font-weight="700" font-size="15" fill="{TEXT_MAIN}">{esc(label)}</text>'
            f'<rect class="glow-bar" x="20" y="54" width="{W - 40}" height="3" rx="1.5" fill="{accent}"/>'
        )
        chars = {"bricolage-700": label}
        (CARDS_DIR / fname).write_text(wrap_svg(W, H, css, "", body, chars), encoding="utf-8")

    # Card 13: Footer
    W, H = 1280, 74
    msg = "Thanks for stopping by — let's build something that scales."
    w_msg = measure_text(msg, "fragment-400", 18)
    start_x = (W - w_msg) / 2

    defs = f"""
    <clipPath id="typeReveal">
      <rect x="{start_x:.1f}" y="18" width="{0 if not STATIC else w_msg + 16:.1f}" height="38">
        <animate attributeName="width" values="0;{w_msg + 16:.1f};{w_msg + 16:.1f};0" keyTimes="0;0.45;0.9;1" dur="9s" repeatCount="indefinite"/>
      </rect>
    </clipPath>
    """
    css = """
    @keyframes blinkFoot { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
    .foot-cursor { animation: blinkFoot 0.8s steps(1) infinite; }
    """
    body = (
        f'<g clip-path="url(#typeReveal)">'
        f'<text x="{start_x:.1f}" y="43" font-family="Fragment Mono" font-size="18" fill="{TEXT_MAIN}">{esc(msg)}</text>'
        f"</g>"
        f'<rect class="foot-cursor" x="{start_x + w_msg + 6:.1f}" y="27" width="10" height="20" rx="2" fill="{TANGERINE}"/>'
    )
    chars = {"fragment-400": msg}
    (CARDS_DIR / "13-footer.svg").write_text(wrap_svg(W, H, css, defs, body, chars), encoding="utf-8")


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
def main():
    ensure_fonts()
    data = fetch_github_data()
    avatar_img, avatar_uri = fetch_avatar_image()

    render_card_01(data, avatar_img, avatar_uri)
    render_card_02(avatar_uri)
    render_card_03()
    render_card_04(data)
    render_card_05(data)
    render_card_06(data)
    render_card_07(data)
    render_card_08(data)
    render_card_09(data)
    render_card_10()
    render_card_11(data)
    render_card_11b()
    render_card_12_and_13()
    print(f"Generated 22 SVG cards in {CARDS_DIR} (STATIC={STATIC}, sample={data['is_sample']})")


if __name__ == "__main__":
    main()
