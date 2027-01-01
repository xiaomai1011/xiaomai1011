#!/usr/bin/env python3
"""Generate the Steins Gate themed GitHub profile SVG assets.

The generator intentionally depends only on the Python 3 standard library.
Private repositories are filtered out before any public statistic, language
distribution, or project card is derived.
"""

from __future__ import annotations

import argparse
import base64
import datetime
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[1]
SVG_NS = "http://www.w3.org/2000/svg"
GRAPHQL_URL = "https://api.github.com/graphql"
TOKENS_API_URL = "https://tokens.ci/api/users/{username}"
DEFAULT_USERNAME = "xiaomai1011"
DEFAULT_OUTPUT_DIR = "dist/assets"
DEFAULT_PORTRAIT = "src/assets/kurisu_amadeus_256.png"

AMBER = "#ff9f1c"
MINT = "#38d9a9"

NUM_SEGS = 8
IDLE_TAIL = 10
SNAKE_DURATION = 14.0

LEVEL_COLORS = ["#1d1a16", "#5c3b14", "#a86214", "#ff9f1c", "#ffe09e"]

CAMPUS_COPY_TERMS = (
    "校园",
    "学院",
    "大学",
    "宿舍",
    "教务",
    "学习通",
    "雨课堂",
    "MOOC",
    "Canvas",
    "校区",
)

SEG_SPECS = [
    ("#38d9a9", 11.4, -0.2),
    ("#ffe09e", 10.6, 0.2),
    ("#ffcb69", 10.0, 0.5),
    ("#ffae34", 9.4, 0.8),
    ("#ff9f1c", 8.8, 1.1),
    ("#d97c14", 8.0, 1.5),
    ("#a85c10", 7.0, 2.0),
    ("#78400c", 5.8, 2.6),
]

PIXEL_PALETTE = {
    "1": "#2a3244",
    "2": "#8a9eb8",
    "3": "#c6d8ec",
    "4": "#eef8ff",
    "5": "#166534",
    "6": "#22c55e",
    "7": "#86efac",
    "8": "#b47424",
    "9": "#f5b841",
    "0": "#fef08a",
    "C": "#78142a",
    "c": "#b01e3a",
    "T": "#e42248",
    "p": "#fc849a",
    "b": "#f89eaa",
    "w": "#ffffff",
}

PHONEWAVE_PALETTE = {
    "a": "#ff9f1c",
    "g": "#ffe09e",
    "m": "#38d9a9",
    "d": "#6b5335",
    "k": "#221a12",
}
PHONEWAVE_SPRITE = [
    "..............",
    ".dddddddddddd.",
    ".dggggggggggd.",
    ".dgkkkkkkkkad.",
    ".dgkmmmmmkmad.",
    ".dgkmgggmkmad.",
    ".dgkmgggmkmad.",
    ".dgkmmmmmkmad.",
    ".dgkkkkkkkkad.",
    ".dggggggggggd.",
    ".dd........dd.",
    "..............",
]

METAL_UPA = [
    "................",
    ".....111111.....",
    "...1134443311...",
    "..134433333221..",
    ".13433333332221.",
    ".13331133113221.",
    "1333314331432221",
    "1333333333332221",
    "133b33111133b221",
    ".13333333333221.",
    ".12333333332221.",
    "..122333332221..",
    "...1122222211...",
    "..122111111221..",
    "..111......111..",
    "................",
]

GEL_BANANA = [
    "................",
    "..........55....",
    ".........5675...",
    ".........5665...",
    "........56765...",
    ".......56765....",
    "......56765.....",
    ".....567665.....",
    "....567665......",
    "...567665.......",
    "..567665........",
    "..56665.........",
    "..5555..........",
    "....6..7........",
    "......6.........",
    "................",
]

LABMEM_PIN = [
    ".....888888.....",
    "...8890009988...",
    "..890099999988..",
    ".890988TT889988.",
    ".8998TTTTTT8998.",
    "8908TT0000TT8988",
    "8998TT0TT0TT8988",
    "8998TT0TT0TT8988",
    "8998TT0000TT8988",
    "8998TTTTTTTT8988",
    ".8998TTTTTT8998.",
    ".899988TT889988.",
    "..889999999888..",
    "...8899999888...",
    ".....888888.....",
    "................",
]

DR_PEPPER = [
    "................",
    "....11111111....",
    "...1344443321...",
    "...1CCCCCCCC1...",
    "...1CccppccC1...",
    "...1CccwwccC1...",
    "...1CcwCCwcC1...",
    "...1CccwwccC1...",
    "...1CccppccC1...",
    "...1CccccccC1...",
    "...1CccwwccC1...",
    "...1CccccccC1...",
    "...1CCCCCCCC1...",
    "...1233332221...",
    "....11111111....",
    "................",
]

CARD_SPECS = [
    {
        "slot": 1,
        "name": "StudyNext",
        "worldline": "1.048596",
        "subtitle": "nerv-base",
        "desc": [
            "多平台聚合的本地优先桌面学习工作台，",
            "统一资料、任务与日程，支持本地数据与 .ics 订阅。",
        ],
        "tech_line": "TypeScript · Go",
        "wave": "M2,14 Q26,11 48,9 T86,5 T110,3",
        "wave_delay": "0s",
    },
    {
        "slot": 2,
        "name": "GZIST-NetKeeper",
        "worldline": "0.571024",
        "subtitle": "Popular",
        "desc": [
            "网络自动登录与保活工具，",
            "掉线自动重连、开机自启、后台静默运行。",
        ],
        "tech_line": "Go",
        "wave": "M2,12 Q24,6 50,9 T86,4 T110,6",
        "wave_delay": "0.8s",
    },
    {
        "slot": 3,
        "name": "VibeDeck",
        "worldline": "1.130205",
        "subtitle": "nerv-base",
        "desc": [
            "把 GitHub 与本地项目整理成一张",
            "每天都能扫一眼的项目甲板 · Go + MyGo。",
        ],
        "tech_line": "Go · TypeScript",
        "wave": "M2,15 Q26,12 52,8 T84,7 T110,4",
        "wave_delay": "1.5s",
    },
    {
        "slot": 4,
        "name": "GZIST-Hotspot",
        "worldline": "0.409420",
        "subtitle": None,
        "desc": [
            "有线转热点一键开关与防断网工具，",
            "网卡自适应 + Wi-Fi Direct 排障手册。",
        ],
        "tech_line": "Go · PowerShell",
        "wave": "M2,13 Q22,11 46,11 T82,7 T110,5",
        "wave_delay": "2.1s",
    },
]

EXTRA_PUBLIC_REPOS = (
    ("nerv-base", "StudyNext"),
    ("nerv-base", "VibeDeck"),
)

_EXTRA_REPO_ALIAS_QUERY = "\n".join(
    f'  extraRepo{index}: repository(owner: "{owner}", name: "{name}") {{ ...RepoFields }}'
    for index, (owner, name) in enumerate(EXTRA_PUBLIC_REPOS)
)

PROFILE_QUERY = """
query Profile($login: String!) {
  user(login: $login) {
    login
    name
    bio
    followers {
      totalCount
    }
    repositories(first: 100, privacy: PUBLIC, orderBy: {field: UPDATED_AT, direction: DESC}, ownerAffiliations: OWNER) {
      totalCount
      nodes {
        ...RepoFields
      }
    }
    contributionsCollection {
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
__EXTRA_REPO_ALIASES__
}

fragment RepoFields on Repository {
  name
  nameWithOwner
  description
  isPrivate
  isFork
  isArchived
  stargazerCount
  forkCount
  updatedAt
  url
  primaryLanguage {
    name
    color
  }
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
""".strip().replace("__EXTRA_REPO_ALIASES__", _EXTRA_REPO_ALIAS_QUERY)


def _xml_safe(value: object) -> str:
    text = "" if value is None else str(value)
    return "".join(
        ch for ch in text if ch in "\t\n\r" or ord(ch) >= 0x20
    )


def _text(value: object) -> str:
    return escape(_xml_safe(value))


def _attr(value: object) -> str:
    return (
        _xml_safe(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def safe_int(value: object, default: int = 0) -> int:
    try:
        if value is None or isinstance(value, bool):
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def estimate_text_width(
    text: object,
    font_size: float,
    mono: bool = False,
    bold: bool = False,
) -> float:
    value = _xml_safe(text)
    if not value:
        return 0.0
    if mono:
        width = len(value) * font_size * 0.62
    else:
        width = 0.0
        for ch in value:
            code = ord(ch)
            if ch == " ":
                factor = 0.34
            elif ch in "ilI.,'!|:;`":
                factor = 0.32
            elif ch in "mwMW@":
                factor = 0.88
            elif code >= 0x2E80 or ch in "★·—…“”‘’→▼■":
                factor = 1.0
            elif ch.isupper():
                factor = 0.68
            elif ch.isdigit():
                factor = 0.58
            else:
                factor = 0.56
            width += factor * font_size
    if bold:
        width *= 1.05
    return width


def ellipsize_text(
    text: object,
    max_width: float,
    font_size: float,
    mono: bool = False,
    bold: bool = False,
) -> str:
    value = _xml_safe(text)
    if estimate_text_width(value, font_size, mono, bold) <= max_width:
        return value
    ellipsis = "…"
    trimmed = value
    while trimmed and estimate_text_width(
        trimmed + ellipsis, font_size, mono, bold
    ) > max_width:
        trimmed = trimmed[:-1]
    if not trimmed:
        return ellipsis
    return trimmed.rstrip() + ellipsis


_CJK_RE = re.compile(r"[\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef]")


def _wrap_tokens(text: str) -> list[str]:
    tokens: list[str] = []
    buf = ""
    for ch in text:
        if _CJK_RE.match(ch):
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(ch)
        elif ch == " ":
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(" ")
        else:
            buf += ch
    if buf:
        tokens.append(buf)
    return tokens


def wrap_two_lines(
    text: object,
    max_width: float,
    font_size: float,
    mono: bool = False,
) -> list[str]:
    normalized = re.sub(r"\s+", " ", _xml_safe(text)).strip()
    if not normalized:
        return ["", ""]
    tokens = _wrap_tokens(normalized)
    lines: list[str] = []
    current = ""

    def flush() -> None:
        nonlocal current
        if current.strip():
            lines.append(current.rstrip())
        current = ""

    for token in tokens:
        if token == " ":
            if current and not current.endswith(" "):
                if estimate_text_width(current + " ", font_size, mono) <= max_width:
                    current += " "
            continue
        candidate = current + token
        if estimate_text_width(candidate, font_size, mono) <= max_width:
            current = candidate
            continue
        if current:
            flush()
        if estimate_text_width(token, font_size, mono) <= max_width:
            current = token
        else:
            piece = ""
            for ch in token:
                if estimate_text_width(piece + ch, font_size, mono) <= max_width:
                    piece += ch
                else:
                    if piece:
                        lines.append(piece)
                        piece = ""
                    piece = ch
            current = piece
    flush()

    if not lines:
        return ["", ""]
    if len(lines) == 1:
        line = lines[0]
        if estimate_text_width(line, font_size, mono) > max_width * 0.42:
            tokens = _wrap_tokens(line)
            if len(tokens) >= 2:
                total_width = estimate_text_width(line, font_size, mono)
                best_index = None
                best_diff = float("inf")
                acc = ""
                for index, token in enumerate(tokens[:-1]):
                    acc += token
                    width = estimate_text_width(acc, font_size, mono)
                    if width <= max_width:
                        diff = abs(width - total_width / 2.0)
                        if diff < best_diff:
                            best_diff = diff
                            best_index = index
                if best_index is not None:
                    first = "".join(tokens[: best_index + 1]).rstrip()
                    second = "".join(tokens[best_index + 1 :]).strip()
                    if first and second:
                        return [first, second]
            split = len(line) // 2
            first = line[:split].rstrip()
            second = line[split:].lstrip()
            if (
                first
                and second
                and estimate_text_width(first, font_size, mono) <= max_width
                and estimate_text_width(second, font_size, mono) <= max_width
            ):
                return [first, second]
        return [line, ""]
    if len(lines) > 2:
        second = ellipsize_text(lines[1], max_width, font_size, mono)
        return [lines[0], second]
    return lines[:2]


def sprite_to_svg_rects(
    rows: list[str],
    scale: float = 2,
    ox: float = 0,
    oy: float = 0,
    palette: dict[str, str] | None = None,
) -> str:
    def num(value: float) -> str:
        text = f"{value:.2f}".rstrip("0").rstrip(".")
        return text or "0"

    colors = PIXEL_PALETTE if palette is None else palette
    out: list[str] = []
    for y, row in enumerate(rows):
        x = 0
        row_len = len(row)
        while x < row_len:
            ch = row[x]
            color = colors.get(ch)
            if color is None:
                x += 1
                continue
            x2 = x + 1
            while x2 < row_len and row[x2] == ch:
                x2 += 1
            rx = ox + x * scale
            ry = oy + y * scale
            rw = (x2 - x) * scale
            rh = scale
            out.append(
                f'<rect x="{num(rx)}" y="{num(ry)}" width="{num(rw)}" height="{num(rh)}" fill="{color}"/>'
            )
            x = x2
    return "".join(out)


def _is_public_repository(repo: object) -> bool:
    return isinstance(repo, dict) and not bool(repo.get("isPrivate", False))


def _extra_repositories_from(container: object) -> list[dict]:
    if not isinstance(container, dict):
        return []
    extras: list[dict] = []
    for key, value in container.items():
        if not isinstance(key, str) or key == "extraRepositories":
            continue
        if key.startswith("extraRepo"):
            if isinstance(value, dict):
                extras.append(value)
            elif isinstance(value, list):
                extras.extend(
                    item for item in value if isinstance(item, dict)
                )
    if "extraRepositories" in container:
        collection = container.get("extraRepositories")
        if isinstance(collection, dict):
            if any(
                field in collection
                for field in ("name", "nameWithOwner", "url", "isPrivate")
            ):
                extras.append(collection)
            elif isinstance(collection.get("nodes"), list):
                extras.extend(
                    item
                    for item in collection["nodes"]
                    if isinstance(item, dict)
                )
            else:
                for value in collection.values():
                    if isinstance(value, dict):
                        extras.append(value)
                    elif isinstance(value, list):
                        extras.extend(
                            item for item in value if isinstance(item, dict)
                        )
        elif isinstance(collection, list):
            extras.extend(
                item for item in collection if isinstance(item, dict)
            )
    return extras


def _repo_identity_keys(repo: dict) -> tuple[str, ...]:
    keys: list[str] = []
    name_with_owner = repo.get("nameWithOwner")
    if isinstance(name_with_owner, str) and name_with_owner.strip():
        normalized = name_with_owner.strip().casefold()
        keys.append("nameWithOwner:" + normalized)
        if "/" in normalized:
            keys.append("name:" + normalized.rsplit("/", 1)[-1])
    url = repo.get("url")
    if isinstance(url, str) and url.strip():
        normalized_url = url.strip().rstrip("/").casefold()
        if normalized_url.endswith(".git"):
            normalized_url = normalized_url[:-4]
        keys.append("url:" + normalized_url)
    name = repo.get("name")
    if isinstance(name, str) and name.strip():
        keys.append("name:" + name.strip().casefold())
    return tuple(dict.fromkeys(keys))


def _dedupe_public_repositories(repos: list[object]) -> list[dict]:
    deduped: list[dict] = []
    seen_keys: set[str] = set()
    for repo in repos:
        if not _is_public_repository(repo):
            continue
        assert isinstance(repo, dict)
        keys = _repo_identity_keys(repo)
        if keys and any(key in seen_keys for key in keys):
            continue
        if keys:
            seen_keys.update(keys)
        deduped.append(repo)
    return deduped


def _merge_extra_repositories(user: dict, extras: list[dict]) -> dict:
    merged_user = dict(user)
    repositories = user.get("repositories")
    repositories_copy = (
        dict(repositories) if isinstance(repositories, dict) else {}
    )
    nodes = repositories_copy.get("nodes")
    candidates: list[object] = list(nodes) if isinstance(nodes, list) else []
    candidates.extend(extras)
    repositories_copy["nodes"] = _dedupe_public_repositories(candidates)
    merged_user["repositories"] = repositories_copy
    return merged_user


def extract_user(payload: object) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Input JSON must be an object")
    data = payload.get("data")
    if isinstance(data, dict) and isinstance(data.get("user"), dict):
        return _merge_extra_repositories(
            data["user"], _extra_repositories_from(data)
        )
    if isinstance(payload.get("user"), dict):
        return _merge_extra_repositories(
            payload["user"], _extra_repositories_from(payload)
        )
    if "repositories" in payload and "contributionsCollection" in payload:
        return _merge_extra_repositories(
            payload, _extra_repositories_from(payload)
        )
    errors = payload.get("errors")
    if isinstance(errors, list) and errors:
        messages = []
        for item in errors:
            if isinstance(item, dict):
                messages.append(str(item.get("message", item)))
            else:
                messages.append(str(item))
        raise ValueError("GraphQL returned errors: " + "; ".join(messages))
    raise ValueError("Input JSON does not contain a GitHub user object")


def fetch_profile_data(username: str, token: str) -> dict:
    body = json.dumps(
        {"query": PROFILE_QUERY, "variables": {"login": username}}
    ).encode("utf-8")
    request = urllib.request.Request(
        GRAPHQL_URL,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "xiaomai1011-profile-generator",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", errors="replace")
        except Exception:
            detail = ""
        if len(detail) > 500:
            detail = detail[:500]
        raise RuntimeError(
            f"GitHub GraphQL request failed with HTTP {exc.code}: {detail}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"GitHub GraphQL request failed: {exc.reason}") from exc
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("GitHub GraphQL returned invalid JSON") from exc


def fetch_tokens_data(
    username: str,
    retries: int = 4,
    timeout: float = 15,
) -> dict | None:
    url = TOKENS_API_URL.format(username=urllib.parse.quote(username, safe=""))
    attempts = max(1, int(retries))
    last_error: object = None
    for attempt in range(attempts):
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0",
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read().decode("utf-8")
            payload = json.loads(raw)
            if not isinstance(payload, dict):
                raise ValueError("tokens.ci returned a non-object payload")
            return payload
        except (urllib.error.URLError, OSError, ValueError) as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(attempt + 1)
    print(
        f"Warning: tokens.ci sync failed after {attempts} attempts "
        f"({last_error}); rendering SYNC STANDBY.",
        file=sys.stderr,
    )
    return None


def load_tokens_payload(tokens_json: str) -> dict | None:
    try:
        with Path(tokens_json).open("r", encoding="utf-8-sig") as handle:
            payload = json.load(handle)
    except (OSError, ValueError) as exc:
        print(
            f"Warning: could not read tokens.ci payload from {tokens_json} "
            f"({exc}); rendering SYNC STANDBY.",
            file=sys.stderr,
        )
        return None
    if not isinstance(payload, dict):
        print(
            f"Warning: tokens.ci payload in {tokens_json} is not an object; "
            "rendering SYNC STANDBY.",
            file=sys.stderr,
        )
        return None
    return payload


def format_compact_tokens(n: float) -> str:
    value = float(n)
    if value >= 1e9:
        return f"{value / 1e9:.1f}B"
    if value >= 1e6:
        return f"{value / 1e6:.1f}M"
    if value >= 1e3:
        return f"{value / 1e3:.1f}K"
    return str(int(value))


def format_compact_cost(c: float) -> str:
    value = float(c)
    if value >= 1e3:
        return f"${value / 1e3:.1f}K"
    if value >= 100:
        return f"${value:.0f}"
    return f"${value:.1f}"


def _tokens_number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    return float(value) if math.isfinite(value) else 0.0


def _tokens_date(value: object) -> datetime.date | None:
    if not isinstance(value, str) or len(value) < 10:
        return None
    try:
        return datetime.date.fromisoformat(value[:10])
    except ValueError:
        return None


def build_tokens_metrics(tokens_payload: object) -> dict:
    metrics = {
        "available": False,
        "total_tokens": 0,
        "total_cost": 0.0,
        "rank": None,
        "active_days": 0,
        "sessions": 0,
        "today_tokens": 0,
        "today_cost": 0.0,
        "pulse_30d": [0] * 30,
    }
    if not isinstance(tokens_payload, dict):
        return metrics

    stats = tokens_payload.get("stats")
    stats = stats if isinstance(stats, dict) else {}
    user = tokens_payload.get("user")
    user = user if isinstance(user, dict) else {}
    range_info = tokens_payload.get("dateRange")
    range_info = range_info if isinstance(range_info, dict) else {}

    contributions: list[dict] = []
    raw_contributions = tokens_payload.get("contributions")
    if isinstance(raw_contributions, list):
        contributions = [
            item
            for item in raw_contributions
            if isinstance(item, dict) and isinstance(item.get("date"), str)
        ]
    contributions.sort(key=lambda item: item["date"])

    end_date = _tokens_date(range_info.get("end"))
    if end_date is None and contributions:
        end_date = _tokens_date(contributions[-1]["date"])
    if end_date is None:
        end_date = datetime.datetime.now(datetime.timezone.utc).date()

    by_date: dict[str, dict] = {}
    for item in contributions:
        day = _tokens_date(item["date"])
        if day is not None:
            by_date[day.isoformat()] = item

    today_record = by_date.get(end_date.isoformat())
    if today_record is None and contributions:
        today_record = contributions[-1]
    today_totals = today_record.get("totals") if today_record else None
    today_totals = today_totals if isinstance(today_totals, dict) else {}

    pulse: list[int] = []
    for offset in range(29, -1, -1):
        day_key = (end_date - datetime.timedelta(days=offset)).isoformat()
        record = by_date.get(day_key)
        totals = record.get("totals") if record else None
        totals = totals if isinstance(totals, dict) else {}
        pulse.append(safe_int(totals.get("tokens"), 0))

    rank = user.get("rank")
    if isinstance(rank, bool) or not isinstance(rank, (int, float)):
        rank = None
    else:
        rank = int(rank)

    metrics.update(
        {
            "available": True,
            "total_tokens": safe_int(stats.get("totalTokens"), 0),
            "total_cost": _tokens_number(stats.get("totalCost")),
            "rank": rank,
            "active_days": safe_int(stats.get("activeDays"), 0),
            "sessions": safe_int(stats.get("sessionCount"), 0),
            "today_tokens": safe_int(today_totals.get("tokens"), 0),
            "today_cost": _tokens_number(today_totals.get("cost")),
            "pulse_30d": pulse,
        }
    )
    return metrics


def public_repos_from_user(user: dict) -> list[dict]:
    repositories = user.get("repositories") or {}
    nodes = repositories.get("nodes") if isinstance(repositories, dict) else []
    candidates: list[object] = []
    if isinstance(nodes, list):
        candidates.extend(nodes)
    candidates.extend(_extra_repositories_from(user))
    return _dedupe_public_repositories(candidates)


def repo_languages(repo: dict) -> list[tuple[str, int]]:
    totals: dict[str, int] = {}
    languages = repo.get("languages") or {}
    edges = languages.get("edges") if isinstance(languages, dict) else []
    if isinstance(edges, list):
        for edge in edges:
            if not isinstance(edge, dict):
                continue
            node = edge.get("node") or {}
            if not isinstance(node, dict):
                continue
            name = node.get("name")
            size = safe_int(edge.get("size"), 0)
            if name and size > 0:
                totals[str(name)] = totals.get(str(name), 0) + size
    if not totals:
        primary = repo.get("primaryLanguage") or {}
        if isinstance(primary, dict) and primary.get("name"):
            totals[str(primary["name"])] = 1
    return sorted(totals.items(), key=lambda item: (-item[1], item[0]))


def primary_language(repo: dict, languages: list[tuple[str, int]]) -> str:
    primary = repo.get("primaryLanguage") or {}
    if isinstance(primary, dict) and primary.get("name"):
        return str(primary["name"])
    return languages[0][0] if languages else "PUBLIC"


def abbrev_language(name: str) -> str:
    mapping = {
        "JavaScript": "JS",
        "PowerShell": "PS",
        "TypeScript": "TS",
        "Python": "Py",
        "Batchfile": "BAT",
        "VBScript": "VBS",
    }
    short = mapping.get(name, name)
    if len(short) > 12:
        short = short[:11] + "…"
    return short


def hamilton_percentages(sizes: list[int]) -> list[int]:
    total = sum(sizes)
    if total <= 0:
        return [0 for _ in sizes]
    raw = [size * 100.0 / total for size in sizes]
    floors = [int(math.floor(value)) for value in raw]
    remaining = max(0, 100 - sum(floors))
    order = sorted(
        range(len(sizes)),
        key=lambda index: (raw[index] - floors[index], sizes[index], -index),
        reverse=True,
    )
    for index in order[:remaining]:
        floors[index] += 1
    return floors


def build_language_slots(public_repos: list[dict]) -> list[dict]:
    language_bytes: dict[str, int] = {}
    for repo in public_repos:
        if bool(repo.get("isFork", False)):
            continue
        for name, size in repo_languages(repo):
            language_bytes[name] = language_bytes.get(name, 0) + size

    ranked = sorted(language_bytes.items(), key=lambda item: (-item[1], item[0]))
    if not ranked:
        buckets = [
            {"name": "No Data", "size": 0},
            {"name": "No Data", "size": 0},
            {"name": "Other", "size": 0},
        ]
    else:
        buckets = [{"name": name, "size": size} for name, size in ranked[:2]]
        while len(buckets) < 2:
            buckets.append({"name": "Other", "size": 0})
        rest = ranked[2:]
        if rest:
            third_name = " / ".join(abbrev_language(name) for name, _ in rest[:3])
        else:
            third_name = "Other"
        buckets.append(
            {"name": third_name, "size": sum(size for _, size in rest)}
        )

    percentages = hamilton_percentages([bucket["size"] for bucket in buckets])
    for bucket, pct in zip(buckets, percentages):
        bucket["pct"] = pct
        filled = max(1, int(round(pct / 10.0))) if pct > 0 else 0
        bucket["filled"] = min(10, filled)
        bucket["label"] = ellipsize_text(bucket["name"], 90, 11.0, mono=True)
    return buckets


def _language_line(repo: dict, languages: list[tuple[str, int]]) -> str:
    primary = primary_language(repo, languages)
    for name, _ in languages:
        if name != primary:
            return f"{primary} · {name}"
    return primary


def _public_description(value: object) -> str:
    text = _xml_safe(value).strip()
    if not text:
        return "新世界线正在收束，等待下一台未来道具启动。"
    if any(term in text for term in CAMPUS_COPY_TERMS):
        return "开源项目，持续迭代中，欢迎在 GitHub 查看源码与更新。"
    return text


def _build_card_view(spec: dict, repo: dict | None, matched: bool) -> dict:
    if repo is None:
        return {
            "slot": spec["slot"],
            "worldline": spec["worldline"],
            "name": f"Future Gadget {spec['slot']:02d}",
            "subtitle": None,
            "stars": 0,
            "description": ["新世界线正在收束，", "等待下一台未来道具启动。"],
            "tech": "PUBLIC · OPEN SOURCE",
            "wave": spec["wave"],
            "wave_delay": spec["wave_delay"],
        }

    stars = max(0, safe_int(repo.get("stargazerCount", repo.get("stars", 0)), 0))
    raw_name = str(repo.get("name") or spec["name"])
    display_name = ellipsize_text(raw_name, 250, 14.5, mono=False, bold=True)
    languages = repo_languages(repo)
    if matched:
        subtitle = spec.get("subtitle")
        tech = str(spec.get("tech_line") or _language_line(repo, languages))
        description = list(spec["desc"])
    else:
        subtitle = None
        tech = _language_line(repo, languages)
        raw_description = _public_description(repo.get("description"))
        description = wrap_two_lines(raw_description, 390, 11.4, mono=False)

    return {
        "slot": spec["slot"],
        "worldline": spec["worldline"],
        "name": display_name,
        "subtitle": subtitle,
        "stars": stars,
        "description": description,
        "tech": ellipsize_text(tech, 350, 10.0, mono=True),
        "wave": spec["wave"],
        "wave_delay": spec["wave_delay"],
    }


def select_card_views(
    public_repos: list[dict],
    username: str = DEFAULT_USERNAME,
) -> list[dict]:
    ordered = sorted(
        public_repos,
        key=lambda repo: str(repo.get("updatedAt") or ""),
        reverse=True,
    )
    self_name = str(username or "").casefold()
    used_ids: set[int] = set()
    assigned: dict[int, dict] = {}
    matched_flags = [False] * len(CARD_SPECS)

    for index, spec in enumerate(CARD_SPECS):
        for candidate in ordered:
            if id(candidate) in used_ids:
                continue
            if candidate.get("name") == spec["name"]:
                assigned[index] = candidate
                matched_flags[index] = True
                used_ids.add(id(candidate))
                break

    for index, spec in enumerate(CARD_SPECS):
        if index in assigned:
            continue
        for candidate in ordered:
            if id(candidate) in used_ids:
                continue
            if str(candidate.get("name") or "").casefold() == spec["name"].casefold():
                assigned[index] = candidate
                matched_flags[index] = True
                used_ids.add(id(candidate))
                break

    fallback_predicates = [
        lambda repo: not bool(repo.get("isFork", False))
        and not bool(repo.get("isArchived", False)),
        lambda repo: not bool(repo.get("isFork", False)),
        lambda repo: True,
    ]

    for index in range(len(CARD_SPECS)):
        if index in assigned:
            continue
        for predicate in fallback_predicates:
            candidates = [
                candidate
                for candidate in ordered
                if id(candidate) not in used_ids and predicate(candidate)
            ]
            non_self = [
                candidate
                for candidate in candidates
                if str(candidate.get("name") or "").casefold() != self_name
            ]
            pool = non_self or candidates
            if pool:
                assigned[index] = pool[0]
                used_ids.add(id(pool[0]))
                break

    return [
        _build_card_view(spec, assigned.get(index), matched_flags[index])
        for index, spec in enumerate(CARD_SPECS)
    ]


def calendar_days(user: dict) -> tuple[dict, list[dict]]:
    contributions = user.get("contributionsCollection") or {}
    calendar = contributions.get("contributionCalendar") or {}
    if not isinstance(calendar, dict):
        calendar = {}
    days: list[dict] = []
    weeks = calendar.get("weeks") or []
    if isinstance(weeks, list):
        for week in weeks:
            if not isinstance(week, dict):
                continue
            contribution_days = week.get("contributionDays") or []
            if not isinstance(contribution_days, list):
                continue
            for day in contribution_days:
                if not isinstance(day, dict):
                    continue
                days.append(
                    {
                        "date": day.get("date"),
                        "contributionCount": max(
                            0, safe_int(day.get("contributionCount"), 0)
                        ),
                    }
                )
    return calendar, days


def build_metrics(user: dict, public_repos: list[dict]) -> dict:
    followers_obj = user.get("followers")
    if isinstance(followers_obj, dict):
        followers = max(0, safe_int(followers_obj.get("totalCount"), 0))
    else:
        followers = max(0, safe_int(followers_obj, 0))

    calendar, days = calendar_days(user)
    summed = sum(day["contributionCount"] for day in days)
    total_contrib = max(0, safe_int(calendar.get("totalContributions"), summed))
    best_streak = 0
    run = 0
    for day in days:
        if day["contributionCount"] > 0:
            run += 1
            best_streak = max(best_streak, run)
        else:
            run = 0

    last30 = [day["contributionCount"] for day in days[-30:]]
    if len(last30) < 30:
        last30 = [0] * (30 - len(last30)) + last30
    elif len(last30) > 30:
        last30 = last30[-30:]

    pub_stars = sum(
        max(0, safe_int(repo.get("stargazerCount", repo.get("stars", 0)), 0))
        for repo in public_repos
    )

    return {
        "followers": followers,
        "public_repo_total": len(public_repos),
        "public_stars": pub_stars,
        "total_contributions": total_contrib,
        "best_streak": best_streak,
        "days": days,
        "last30": last30,
    }


def grid_from_weeks(
    weeks: list[dict] | None,
    num_cols: int = 52,
    rows: int = 7,
) -> list[list[int]]:
    source = list(weeks or [])
    if len(source) > num_cols:
        source = source[-num_cols:]
    elif len(source) < num_cols:
        source = [{"contributionDays": []} for _ in range(num_cols - len(source))] + source

    grid = [[0] * num_cols for _ in range(rows)]
    for c, week in enumerate(source):
        if not isinstance(week, dict):
            continue
        contribution_days = week.get("contributionDays") or []
        if not isinstance(contribution_days, list):
            continue
        for r, day in enumerate(contribution_days[:rows]):
            if isinstance(day, dict):
                grid[r][c] = max(0, safe_int(day.get("contributionCount"), 0))
    return grid


def snake_grid_from_user(user: dict) -> list[list[int]]:
    contributions = user.get("contributionsCollection") or {}
    calendar = contributions.get("contributionCalendar") or {}
    weeks = calendar.get("weeks") if isinstance(calendar, dict) else []
    if not isinstance(weeks, list):
        weeks = []
    return grid_from_weeks(weeks, 52, 7)


def build_snake_plan(grid: list[list[int]]) -> dict:
    rows = 7
    if not grid:
        grid = [[0] for _ in range(rows)]
    num_cols = max((len(row) for row in grid if isinstance(row, list)), default=0)
    if num_cols <= 0:
        grid = [[0] for _ in range(rows)]
        num_cols = 1

    normalized = [[0] * num_cols for _ in range(rows)]
    for r in range(rows):
        row = grid[r] if r < len(grid) and isinstance(grid[r], list) else []
        for c in range(min(num_cols, len(row))):
            normalized[r][c] = max(0, safe_int(row[c], 0))

    col_groups: dict[int, list[int]] = {}
    targets: list[tuple[int, int]] = []
    for c in range(num_cols):
        for r in range(rows):
            if normalized[r][c] > 0:
                targets.append((c, r))
                col_groups.setdefault(c, []).append(r)

    start_row = min(col_groups[min(col_groups)]) if col_groups else 3
    board_path: list[tuple[int, int]] = [(0, start_row)]
    cur_c, cur_r = 0, start_row

    def move_to(tc: int, tr: int, horiz_first: bool = True) -> None:
        nonlocal cur_c, cur_r
        if horiz_first:
            while cur_c != tc:
                cur_c += 1 if tc > cur_c else -1
                board_path.append((cur_c, cur_r))
            while cur_r != tr:
                cur_r += 1 if tr > cur_r else -1
                board_path.append((cur_c, cur_r))
        else:
            while cur_r != tr:
                cur_r += 1 if tr > cur_r else -1
                board_path.append((cur_c, cur_r))
            while cur_c != tc:
                cur_c += 1 if tc > cur_c else -1
                board_path.append((cur_c, cur_r))

    prev_dir = "UP"
    for c in sorted(col_groups.keys()):
        active_rows = sorted(col_groups[c])
        if prev_dir == "UP":
            entry_r = active_rows[0]
            move_to(c, entry_r, horiz_first=not (entry_r <= cur_r))
            for r in active_rows[1:]:
                move_to(c, r, horiz_first=False)
            prev_dir = "DOWN"
        else:
            entry_r = active_rows[-1]
            move_to(c, entry_r, horiz_first=not (entry_r >= cur_r))
            for r in reversed(active_rows[:-1]):
                move_to(c, r, horiz_first=False)
            prev_dir = "UP"

    while cur_c < num_cols - 1:
        cur_c += 1
        board_path.append((cur_c, cur_r))

    assert len(board_path) == len(set(board_path)), "Snake path self-intersected!"

    prefix = [(-NUM_SEGS + i, start_row) for i in range(NUM_SEGS)]
    suffix = [(num_cols + i, cur_r) for i in range(NUM_SEGS)]
    full_path = prefix + board_path + suffix
    max_t = len(full_path) - NUM_SEGS
    total_t = max_t + IDLE_TAIL

    head_pts = [full_path[t + (NUM_SEGS - 1)] for t in range(max_t + 1)]
    eaten_t: dict[tuple[int, int], int] = {}
    for t, pos in enumerate(head_pts):
        c, r = pos
        if (
            0 <= c < num_cols
            and 0 <= r < rows
            and normalized[r][c] > 0
            and (c, r) not in eaten_t
        ):
            eaten_t[(c, r)] = t

    assert len(eaten_t) == len(targets), (
        f"Missed targets: {len(eaten_t)} != {len(targets)}"
    )

    first_eat_t = min(eaten_t.values()) if eaten_t else 0
    start_offset_t = max(0, first_eat_t - 10)
    delay_s = (
        -(start_offset_t / total_t) * SNAKE_DURATION if start_offset_t > 0 else 0.0
    )

    return {
        "grid": normalized,
        "num_cols": num_cols,
        "targets": targets,
        "col_groups": col_groups,
        "board_path": board_path,
        "full_path": full_path,
        "eaten_t": eaten_t,
        "max_t": max_t,
        "total_t": total_t,
        "delay_s": delay_s,
        "start_row": start_row,
        "end_row": cur_r,
    }


def count_to_level(count: int) -> int:
    if count <= 0:
        return 0
    if count == 1:
        return 1
    if count <= 3:
        return 2
    if count <= 6:
        return 3
    return 4


def _led(cx: float, cy: float, color: str, cls: str, r: float = 2.4) -> str:
    return (
        f'<circle class="{cls}" cx="{cx}" cy="{cy}" r="{r}" '
        f'fill="{color}" filter="url(#ledGlow)"/>'
    )


def _wrap_svg(
    width: int,
    height: int,
    body: str,
    *,
    defs: str = "",
    style: str = "",
    label: str = "",
) -> str:
    title = f"<title>{_text(label)}</title>\n" if label else ""
    defs_block = f"<defs>\n{defs}\n</defs>\n" if defs else ""
    style_block = f"<style>\n{style.strip()}\n</style>\n" if style else ""
    return (
        f'<svg xmlns="{SVG_NS}" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" '
        f'aria-label="{_attr(label or "Profile")}">\n'
        f"{title}{defs_block}{style_block}{body}\n</svg>\n"
    )


def _common_led_style() -> str:
    return """
.led-mint { animation: ledPulse 2.2s ease-in-out infinite; }
.led-amber { animation: ledPulse 2.5s ease-in-out infinite 0.5s; }
@keyframes ledPulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }
""".strip()


def _common_led_filter() -> str:
    return """
<filter id="ledGlow" x="-150%" y="-150%" width="400%" height="400%">
  <feGaussianBlur stdDeviation="1.8" result="blur"/>
  <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
""".strip()


def _nixie_group(digits: list[str], cls: str, color: str) -> str:
    parts: list[str] = []
    for index, ch in enumerate(digits):
        tx = 332 + index * 64
        if ch == ".":
            parts.append(
                f'<circle cx="{tx + 28}" cy="84" r="3.6" fill="{color}"/>'
            )
        else:
            parts.append(
                f'<text x="{tx + 28}" y="91" text-anchor="middle">{ch}</text>'
            )
    return (
        f'<g class="{cls}" fill="{color}" filter="url(#nxGlow)" '
        f'font-family="Courier New,monospace" font-size="34" font-weight="700">'
        f"{''.join(parts)}</g>"
    )


def build_top_svg(
    username: str,
    metrics: dict,
    portrait_bytes: bytes,
    language_slots: list[dict],
) -> str:
    portrait_b64 = base64.b64encode(portrait_bytes).decode("ascii")
    followers = metrics["followers"]
    pub_stars = metrics["public_stars"]
    pub_repo_total = metrics["public_repo_total"]
    safe_user = _text(ellipsize_text(username, 300, 30, mono=False, bold=True))

    dialogue_line = f"信号正常。欢迎来到 {username} 的实验室……"
    if estimate_text_width(dialogue_line, 9.6, mono=False) > 246:
        fitted_user = ellipsize_text(username, 120, 9.6, mono=False)
        dialogue_line = f"信号正常。欢迎来到 {fitted_user} 的实验室……"

    title_prefix = "Hi, I'm "
    name_x = 332.0 + estimate_text_width(title_prefix, 30, mono=False, bold=True)

    tube_parts: list[str] = []
    for index in range(8):
        tx = 332 + index * 64
        tube_parts.append(
            f'<rect x="{tx}" y="48" width="56" height="70" rx="12" '
            f'fill="url(#tubeBg)" stroke="url(#tubeRim)" stroke-width="1"/>'
            f'<rect x="{tx + 4}" y="52" width="48" height="62" rx="9" '
            f'fill="url(#tubeMesh)" opacity="0.32"/>'
            f'<ellipse cx="{tx + 28}" cy="82" rx="18" ry="21" fill="#ff8c1a" opacity="0.14"/>'
            f'<path d="M{tx + 11},56 Q{tx + 8},82 {tx + 12},110" fill="none" '
            f'stroke="#fff6e5" stroke-opacity="0.16" stroke-width="2" stroke-linecap="round"/>'
            f'<line x1="{tx + 14}" y1="116" x2="{tx + 42}" y2="116" '
            f'stroke="#6d5130" stroke-width="2" stroke-linecap="round"/>'
        )

    language_rows: list[str] = []
    bar_grads = ["barA", "barB", "barC"]
    for index, slot in enumerate(language_slots[:3]):
        pct = max(0, min(100, safe_int(slot.get("pct"), 0)))
        label = _text(
            ellipsize_text(slot.get("label") or "Other", 100, 10.2, mono=True)
        )
        track_y = 347.0 + index * 17.0
        bar_width = 252.0 * pct / 100.0
        fill_rect = ""
        if pct > 0:
            fill_rect = (
                f'<rect class="bar-breathe" x="544" y="{track_y:.1f}" '
                f'width="{bar_width:.2f}" height="5.5" rx="2.75" '
                f'fill="url(#{bar_grads[index]})" '
                f'style="animation-delay:{index * 0.4:.1f}s"/>'
            )
        language_rows.append(
            f'<text x="440" y="{track_y + 8.0:.1f}" fill="#e6dac6" '
            f'font-family="Courier New,ui-monospace,monospace" font-size="10.2">{label}</text>'
            f'<rect x="544" y="{track_y:.1f}" width="252" height="5.5" rx="2.75" '
            f'fill="rgba(255,224,158,0.08)"/>'
            f"{fill_rect}"
            f'<text x="836" y="{track_y + 8.0:.1f}" fill="#a99e8e" text-anchor="end" '
            f'font-family="Courier New,ui-monospace,monospace" font-size="9.6">{pct}%</text>'
        )

    inventory = [
        ("METAL UPA", METAL_UPA, "icon-glint", 440),
        ("BANANA", GEL_BANANA, "icon-wiggle", 532),
        ("LABMEM", LABMEM_PIN, "", 620),
        ("DR PEPPER", DR_PEPPER, "", 702),
    ]
    inventory_markup: list[str] = []
    for label, matrix, anim_class, bx in inventory:
        rects = sprite_to_svg_rects(matrix, scale=1.25, ox=bx, oy=397)
        inventory_markup.append(
            f'<g class="{anim_class}" shape-rendering="crispEdges">{rects}</g>'
            f'<text x="{bx + 25}" y="414" fill="#9c9182" '
            f'font-family="Courier New,ui-monospace,monospace" font-size="8.6">{label}</text>'
        )

    phonewave_pixels = sprite_to_svg_rects(
        PHONEWAVE_SPRITE,
        scale=2.4,
        ox=343,
        oy=352,
        palette=PHONEWAVE_PALETTE,
    )

    style = (
        _common_led_style()
        + """
.crt-beam { animation: crtSweep 5.5s linear infinite; }
@keyframes crtSweep { 0% { transform: translateY(-32px); } 100% { transform: translateY(272px); } }
.crt-kurisu { animation: kFloat 3.8s ease-in-out infinite; }
@keyframes kFloat { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-3px); } }
.rs-a { animation: rsA 8.5s steps(1, end) infinite; }
.rs-b { animation: rsB 8.5s steps(1, end) infinite; }
@keyframes rsA { 0%, 78%, 85%, 88%, 100% { opacity: 1; } 79%, 84%, 86%, 87% { opacity: 0; } }
@keyframes rsB { 0%, 78%, 85%, 88%, 100% { opacity: 0; } 79%, 84%, 86%, 87% { opacity: 0.98; } }
.vn-tri { animation: triBlink 0.9s steps(2, start) infinite; }
@keyframes triBlink { to { visibility: hidden; } }
.cur { animation: curBlink 1s steps(2, start) infinite; }
@keyframes curBlink { to { visibility: hidden; } }
.pw-float { animation: pwBob 2.8s ease-in-out infinite; }
@keyframes pwBob { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-2.5px); } }
.bar-breathe { animation: barBreathe 3.6s ease-in-out infinite; }
@keyframes barBreathe { 0%, 100% { opacity: 1; } 50% { opacity: 0.84; } }
.icon-glint { animation: iconGlint 3.4s ease-in-out infinite; }
@keyframes iconGlint { 0%, 82%, 100% { filter: brightness(1); } 90% { filter: brightness(1.55) drop-shadow(0 0 4px #ffe09e); } }
.icon-wiggle { transform-box: fill-box; transform-origin: center; animation: iconWiggle 2.6s steps(2, end) infinite; }
@keyframes iconWiggle { 0%, 100% { transform: rotate(0deg); } 50% { transform: rotate(-6deg); } }
""".strip()
    )

    defs = (
        _common_led_filter()
        + """
<clipPath id="canvasClip"><path d="M14 0 H846 Q860 0 860 14 V448 H0 V14 Q0 0 14 0 Z"/></clipPath>
<linearGradient id="canvasBg" x1="0%" y1="0%" x2="0%" y2="100%">
  <stop offset="0%" stop-color="#131210"/>
  <stop offset="45%" stop-color="#0f0f0e"/>
  <stop offset="100%" stop-color="#0d1117"/>
</linearGradient>
<radialGradient id="ambientAmber" cx="50%" cy="50%" r="50%">
  <stop offset="0%" stop-color="#ff9f1c" stop-opacity="0.12"/>
  <stop offset="100%" stop-color="#ff9f1c" stop-opacity="0"/>
</radialGradient>
<radialGradient id="ambientGold" cx="50%" cy="50%" r="50%">
  <stop offset="0%" stop-color="#ffe09e" stop-opacity="0.07"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0"/>
</radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
  <circle cx="1" cy="1" r="0.9" fill="#ffe09e" fill-opacity="0.065"/>
</pattern>
<linearGradient id="dotFade" x1="0%" y1="0%" x2="0%" y2="100%">
  <stop offset="0%" stop-color="#ffffff" stop-opacity="0.9"/>
  <stop offset="55%" stop-color="#ffffff" stop-opacity="0.55"/>
  <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
</linearGradient>
<mask id="dotsMask"><rect width="860" height="448" fill="url(#dotFade)"/></mask>
<linearGradient id="fadeRule" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#ffe09e" stop-opacity="0"/>
  <stop offset="22%" stop-color="#ffe09e" stop-opacity="0.20"/>
  <stop offset="50%" stop-color="#ff9f1c" stop-opacity="0.34"/>
  <stop offset="78%" stop-color="#ffe09e" stop-opacity="0.20"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0"/>
</linearGradient>
<linearGradient id="nameGrad" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#fff6e5"/>
  <stop offset="55%" stop-color="#ffe09e"/>
  <stop offset="100%" stop-color="#ffae34"/>
</linearGradient>
<filter id="crtShadow" x="-30%" y="-30%" width="160%" height="170%">
  <feGaussianBlur stdDeviation="7"/>
</filter>
<filter id="portraitGlow" x="-15%" y="-15%" width="130%" height="130%">
  <feGaussianBlur in="SourceAlpha" stdDeviation="5" result="blur"/>
  <feFlood flood-color="#ff9f1c" flood-opacity="0.14" result="color"/>
  <feComposite in="color" in2="blur" operator="in" result="shadow"/>
  <feMerge><feMergeNode in="shadow"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<radialGradient id="crtBg" cx="50%" cy="34%" r="70%">
  <stop offset="0%" stop-color="#2c2319"/>
  <stop offset="65%" stop-color="#16120e"/>
  <stop offset="100%" stop-color="#0b0907"/>
</radialGradient>
<clipPath id="crtClip"><rect x="24" y="20" width="278" height="262" rx="14"/></clipPath>
<pattern id="scanDark" width="4" height="4" patternUnits="userSpaceOnUse">
  <rect x="0" y="2" width="4" height="2" fill="#000000" opacity="0.24"/>
</pattern>
<pattern id="scanFront" width="4" height="4" patternUnits="userSpaceOnUse">
  <rect x="0" y="2" width="4" height="1" fill="#000000" opacity="0.04"/>
</pattern>
<linearGradient id="beamGrad" x1="0%" y1="0%" x2="0%" y2="100%">
  <stop offset="0%" stop-color="#ffe09e" stop-opacity="0"/>
  <stop offset="50%" stop-color="#ffe09e" stop-opacity="0.07"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0"/>
</linearGradient>
<linearGradient id="crtTopHi" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#fff6e5" stop-opacity="0"/>
  <stop offset="50%" stop-color="#fff6e5" stop-opacity="0.32"/>
  <stop offset="100%" stop-color="#fff6e5" stop-opacity="0"/>
</linearGradient>
<linearGradient id="tubeBg" x1="0%" y1="0%" x2="0%" y2="100%">
  <stop offset="0%" stop-color="#221911"/>
  <stop offset="55%" stop-color="#15100b"/>
  <stop offset="100%" stop-color="#0d0a07"/>
</linearGradient>
<linearGradient id="tubeRim" x1="0%" y1="0%" x2="0%" y2="100%">
  <stop offset="0%" stop-color="#ffe09e" stop-opacity="0.40"/>
  <stop offset="50%" stop-color="#7c5b34" stop-opacity="0.35"/>
  <stop offset="100%" stop-color="#3a2b1a" stop-opacity="0.6"/>
</linearGradient>
<pattern id="tubeMesh" width="4" height="4" patternUnits="userSpaceOnUse">
  <path d="M0 2 H4 M2 0 V4" stroke="#a67c46" stroke-width="0.45"/>
</pattern>
<filter id="nxGlow" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="2.6" result="b1"/>
  <feGaussianBlur stdDeviation="6" result="b2"/>
  <feMerge><feMergeNode in="b2"/><feMergeNode in="b1"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<radialGradient id="pwBg" cx="50%" cy="40%" r="70%">
  <stop offset="0%" stop-color="#ff9f1c" stop-opacity="0.10"/>
  <stop offset="100%" stop-color="#14110d" stop-opacity="0.5"/>
</radialGradient>
<linearGradient id="barA" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#ffae34"/><stop offset="100%" stop-color="#ffe09e"/>
</linearGradient>
<linearGradient id="barB" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#d97c14"/><stop offset="100%" stop-color="#ff9f1c"/>
</linearGradient>
<linearGradient id="barC" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#1f9e7a"/><stop offset="100%" stop-color="#38d9a9"/>
</linearGradient>
""".strip()
    )

    body = f"""
<desc>Reading Steiner divergence meter: 1.048596 / 0.571024.</desc>
<g clip-path="url(#canvasClip)">
  <rect x="0" y="0" width="860" height="448" fill="url(#canvasBg)"/>
  <ellipse cx="206" cy="76" rx="330" ry="130" fill="url(#ambientAmber)"/>
  <ellipse cx="671" cy="96" rx="260" ry="105" fill="url(#ambientGold)"/>
  <rect x="0" y="0" width="860" height="448" fill="url(#dots)" mask="url(#dotsMask)"/>
</g>

<rect x="30" y="28" width="266" height="254" rx="14" fill="#000000" opacity="0.34" filter="url(#crtShadow)"/>
<g clip-path="url(#crtClip)">
  <rect x="24" y="20" width="278" height="262" fill="url(#crtBg)"/>
  <ellipse cx="96" cy="58" rx="96" ry="34" fill="#fff6e5" opacity="0.05" transform="rotate(-12 96 58)"/>
  <rect x="24" y="20" width="278" height="262" fill="url(#scanDark)"/>
  <image class="crt-kurisu" x="61" y="33" width="204" height="204"
         href="data:image/png;base64,{portrait_b64}"
         preserveAspectRatio="xMidYMid meet" style="image-rendering:auto"
         filter="url(#portraitGlow)"/>
  <rect class="crt-beam" x="24" y="20" width="278" height="30" fill="url(#beamGrad)"/>
  <rect x="24" y="20" width="278" height="262" fill="url(#scanFront)"/>
</g>
<rect x="24.5" y="20.5" width="277" height="261" rx="14" fill="none" stroke="rgba(255,224,158,0.22)" stroke-width="1"/>
<path d="M38 21 Q161 19 288 21" fill="none" stroke="url(#crtTopHi)" stroke-width="1"/>

<rect x="34" y="30" width="104" height="18" rx="9" fill="rgba(14,11,9,0.74)" stroke="rgba(255,224,158,0.18)" stroke-width="1"/>
{_led(44, 39, AMBER, "led-amber", 2.2)}
<text x="51" y="42.3" fill="#f6ead6" font-family="Courier New,ui-monospace,monospace" font-size="8.6" font-weight="700" letter-spacing="0.7">AMADEUS</text>
<rect x="222" y="30" width="68" height="18" rx="9" fill="rgba(14,11,9,0.74)" stroke="rgba(255,224,158,0.18)" stroke-width="1"/>
{_led(231, 39, MINT, "led-mint", 2.2)}
<text x="238" y="42.3" fill="#ffe09e" font-family="Courier New,ui-monospace,monospace" font-size="8.6" font-weight="700">99.8%</text>

<rect x="34" y="228" width="258" height="46" rx="7" fill="rgba(16,13,10,0.88)" stroke="rgba(255,224,158,0.16)" stroke-width="1"/>
<rect x="34" y="230" width="2.5" height="42" rx="1.2" fill="#ff9f1c"/>
<text x="43" y="241" fill="#fff6e5" font-family="PingFang SC,Microsoft YaHei,Noto Sans CJK SC,sans-serif" font-size="9.6">{_text(dialogue_line)}</text>
<text x="43" y="253" fill="#fff6e5" font-family="PingFang SC,Microsoft YaHei,Noto Sans CJK SC,sans-serif" font-size="9.6">别随便叫我助手！</text>
<text x="43" y="266" fill="#ffae34" font-family="PingFang SC,Microsoft YaHei,Noto Sans CJK SC,sans-serif" font-size="8.7">信号は正常よ。……助手って呼ぶな！</text>
<text class="vn-tri" x="283" y="266" fill="#ffe09e" font-family="PingFang SC,Microsoft YaHei,sans-serif" font-size="8.7" text-anchor="end">▼</text>

<text x="332" y="34" fill="#ff9f1c" font-family="Courier New,ui-monospace,monospace" font-size="10" font-weight="700" letter-spacing="1.3">FUTURE GADGET LAB // LABMEM #004</text>
{_led(755, 30.5, MINT, "led-mint", 2.3)}
<text x="836" y="34" fill="#a99b88" font-family="Courier New,ui-monospace,monospace" font-size="10" font-weight="700" letter-spacing="0.8" text-anchor="end">STEINS GATE</text>

{''.join(tube_parts)}
{_nixie_group(["1", ".", "0", "4", "8", "5", "9", "6"], "rs-a", "#ffbe55")}
{_nixie_group(["0", ".", "5", "7", "1", "0", "2", "4"], "rs-b", "#ff7315")}

<text x="332" y="164" fill="#fff6e5" font-family="Segoe UI,PingFang SC,Microsoft YaHei,sans-serif" font-size="30" font-weight="800" aria-label="Hi, I'm {_attr(username)}">Hi, I'm </text>
<text x="{name_x:.1f}" y="164" fill="url(#nameGrad)" font-family="Segoe UI,PingFang SC,Microsoft YaHei,sans-serif" font-size="30" font-weight="800">{safe_user}</text>
<text x="332" y="191" fill="#b8ac9c" font-family="Segoe UI,PingFang SC,Microsoft YaHei,sans-serif" font-size="13">AI Full-Stack Developer · Building local-first tools &amp; playful experiments.</text>

<line x1="332" y1="218" x2="836" y2="218" stroke="rgba(255,224,158,0.10)" stroke-width="1"/>
<text x="332" y="244" fill="#ff9f1c" font-family="Courier New,ui-monospace,monospace" font-size="11" font-weight="700">> EL PSY CONGROO.</text>
<rect class="cur" x="447" y="233" width="7" height="12" fill="#ffe09e"/>
<text x="836" y="244" fill="#8c8274" font-family="Courier New,ui-monospace,monospace" font-size="10.4" text-anchor="end" xml:space="preserve" aria-label="{pub_repo_total} Repos · {pub_stars} Stars · {followers} Followers"><tspan fill="#ffe09e" font-weight="700">{pub_repo_total}</tspan> Repos   <tspan fill="#ffe09e" font-weight="700">{pub_stars}</tspan> Stars   <tspan fill="#ffe09e" font-weight="700">{followers}</tspan> Followers</text>

<rect x="24" y="304" width="812" height="1" fill="url(#fadeRule)"/>

<text x="24" y="333" fill="#ffae34" font-family="Courier New,ui-monospace,monospace" font-size="9.8" font-weight="700" letter-spacing="1.5">IBN-5100 // LAB LOG</text>
<text x="404" y="333" fill="#8f8272" font-family="Courier New,ui-monospace,monospace" font-size="9.8" font-weight="700" letter-spacing="1.2" text-anchor="end">BYPASS</text>
<text x="24" y="355" fill="#ff9f1c" font-family="Courier New,ui-monospace,monospace" font-size="11.2" font-weight="700">$ cat <tspan fill="#e6dac6" font-weight="400">lab.log</tspan></text>
<text x="24" y="376" fill="#e6dac6" font-family="Courier New,ui-monospace,monospace" font-size="11">&gt; Building tools &amp; AI toys.</text>
<text x="24" y="397" fill="#a4998a" font-family="Courier New,ui-monospace,monospace" font-size="11">&gt; Local-first · Retro sci-fi.</text>
<text x="24" y="417" fill="#6e6559" font-family="Courier New,ui-monospace,monospace" font-size="10.8">// Choice of Steins Gate.</text>

<rect x="322" y="346" width="76" height="70" rx="10" fill="url(#pwBg)" stroke="rgba(255,224,158,0.12)" stroke-width="1"/>
<g class="pw-float" shape-rendering="crispEdges">{phonewave_pixels}{_led(382, 358, MINT, "led-mint", 1.8)}</g>
<text x="360" y="407" fill="#c9a675" font-family="Courier New,ui-monospace,monospace" font-size="7.6" letter-spacing="0.8" text-anchor="middle">PHONEWAVE</text>

<text x="440" y="333" fill="#ffae34" font-family="Courier New,ui-monospace,monospace" font-size="9.8" font-weight="700" letter-spacing="1.5">TECH ARSENAL</text>
{_led(768, 329.5, MINT, "led-mint", 2.2)}
<text x="836" y="333" fill="#8f8272" font-family="Courier New,ui-monospace,monospace" font-size="9.8" font-weight="700" letter-spacing="1.2" text-anchor="end">AUTO-SYNC</text>
{''.join(language_rows)}
<line x1="440" y1="396" x2="836" y2="396" stroke="rgba(255,224,158,0.08)" stroke-width="1"/>
{''.join(inventory_markup)}

""".strip()

    return _wrap_svg(
        860,
        448,
        body,
        defs=defs,
        style=style,
        label="Steins Gate profile hero and lab log",
    )


def build_tokens_svg(tokens_metrics: dict, username: str) -> str:
    available = bool(tokens_metrics.get("available"))
    safe_user = _text(ellipsize_text(username, 260, 10, mono=True))

    if available:
        tok_str = format_compact_tokens(tokens_metrics.get("total_tokens", 0))
        cost_str = format_compact_cost(tokens_metrics.get("total_cost", 0.0))
        rank = tokens_metrics.get("rank")
        rank_str = f"#{rank}" if rank is not None else "#--"
        active_days = safe_int(tokens_metrics.get("active_days"), 0)
        sessions_str = f"{safe_int(tokens_metrics.get('sessions'), 0):,}"
        today_tok = format_compact_tokens(tokens_metrics.get("today_tokens", 0))
        today_cost = format_compact_cost(tokens_metrics.get("today_cost", 0.0))
        sync_text = f"{active_days} ACTIVE DAYS \u00b7 LIVE SYNC"
        sync_color = "#a99e8e"
        sync_led = MINT
        sync_class = "led-mint"
    else:
        tok_str = "--"
        cost_str = "--"
        rank_str = "#--"
        sessions_str = "--"
        today_tok = "--"
        today_cost = "--"
        sync_text = "SYNC STANDBY"
        sync_color = "#8f8272"
        sync_led = "#6e6559"
        sync_class = ""

    pulse = [
        safe_int(value, 0) for value in (tokens_metrics.get("pulse_30d") or [])
    ][:30]
    pulse.extend([0] * (30 - len(pulse)))
    max_pulse = max(pulse) or 1

    bar_markup: list[str] = []
    for index, value in enumerate(pulse):
        ratio = value / max_pulse
        if value <= 0:
            height = 4.0
            fill = "#24201a"
            extra = ""
        else:
            height = max(6.0, round(ratio * 42.0, 1))
            if ratio > 0.65:
                fill = "#ffe09e"
            elif ratio > 0.28:
                fill = "#ff9f1c"
            else:
                fill = "#9a5c16"
            extra = (
                f' class="tok-flick" '
                f'style="animation-delay:{index * 0.09:.2f}s"'
            )
        bar_markup.append(
            f'<rect{extra} x="{481.75 + index * 11.0:.2f}" '
            f'y="{106.0 - height:.1f}" width="7.5" height="{height:.1f}" '
            f'rx="2.2" fill="{fill}"/>'
        )

    sync_width = estimate_text_width(sync_text, 9.8, mono=True, bold=True)
    led_x = 814.0 - sync_width - 11.0

    defs = (
        _common_led_filter()
        + "\n"
        + """
<clipPath id="tokClip"><rect x="24" y="2" width="812" height="152" rx="12"/></clipPath>
<linearGradient id="tokBg" x1="0%" y1="0%" x2="100%" y2="100%">
  <stop offset="0%" stop-color="#201b15"/>
  <stop offset="100%" stop-color="#12100d"/>
</linearGradient>
<radialGradient id="tokWarm" cx="12%" cy="0%" r="70%">
  <stop offset="0%" stop-color="#ff9f1c" stop-opacity="0.10"/>
  <stop offset="100%" stop-color="#ff9f1c" stop-opacity="0"/>
</radialGradient>
<pattern id="tokDots" width="22" height="22" patternUnits="userSpaceOnUse">
  <circle cx="1" cy="1" r="0.9" fill="#ffe09e" fill-opacity="0.05"/>
</pattern>
<linearGradient id="tokTopLine" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#ffe09e" stop-opacity="0"/>
  <stop offset="18%" stop-color="#ffe09e" stop-opacity="0.16"/>
  <stop offset="50%" stop-color="#fff6e5" stop-opacity="0.30"/>
  <stop offset="82%" stop-color="#ffe09e" stop-opacity="0.16"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0"/>
</linearGradient>
<filter id="tokGlow" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="3" result="blur"/>
  <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
""".strip()
    )

    style = (
        _common_led_style()
        + "\n"
        + """
.tok-flick { animation: tokFlick 3.8s ease-in-out infinite; }
@keyframes tokFlick { 0%, 100% { opacity: 1; } 50% { opacity: 0.74; } }
""".strip()
    )

    body = f"""
<rect x="24" y="2" width="812" height="152" rx="12" fill="url(#tokBg)" stroke="rgba(255,224,158,0.12)" stroke-width="1"/>
<g clip-path="url(#tokClip)">
  <rect x="24" y="2" width="812" height="152" fill="url(#tokWarm)"/>
  <rect x="24" y="2" width="812" height="152" fill="url(#tokDots)"/>
</g>
<line x1="24" y1="2.5" x2="836" y2="2.5" stroke="url(#tokTopLine)" stroke-width="1"/>

<text x="46" y="26.3" fill="#ffae34" font-family="Courier New,ui-monospace,monospace" font-size="9.8" font-weight="700" letter-spacing="1.4">AI NEURAL TELEMETRY // TOKENS.CI</text>
{_led(led_x, 23.2, sync_led, sync_class, 2.1)}
<text x="{led_x + 9.5:.1f}" y="26.3" fill="{sync_color}" font-family="Courier New,ui-monospace,monospace" font-size="9.3" font-weight="700" letter-spacing="0.9">{sync_text}</text>

<g aria-label="TOKENS">
  <rect x="46" y="58" width="1.5" height="46" fill="rgba(255,159,28,0.36)"/>
  <text x="58" y="71" fill="#8b8072" font-family="Courier New,ui-monospace,monospace" font-size="9" letter-spacing="1">TOKENS</text>
  <text x="58" y="97" fill="#ffe09e" font-family="Courier New,ui-monospace,monospace" font-size="25" font-weight="700" filter="url(#tokGlow)">{tok_str}</text>
</g>
<g aria-label="COST">
  <rect x="196" y="58" width="1.5" height="46" fill="rgba(255,159,28,0.36)"/>
  <text x="208" y="71" fill="#8b8072" font-family="Courier New,ui-monospace,monospace" font-size="9" letter-spacing="1">COST</text>
  <text x="208" y="97" fill="#ff9f1c" font-family="Courier New,ui-monospace,monospace" font-size="25" font-weight="700" filter="url(#tokGlow)">{cost_str}</text>
</g>
<g aria-label="RANK">
  <rect x="342" y="58" width="1.5" height="46" fill="rgba(56,217,169,0.45)"/>
  <text x="354" y="71" fill="#8b8072" font-family="Courier New,ui-monospace,monospace" font-size="9" letter-spacing="1">RANK</text>
  <text x="354" y="97" fill="#38d9a9" font-family="Courier New,ui-monospace,monospace" font-size="25" font-weight="700" filter="url(#tokGlow)">{rank_str}</text>
</g>

<text x="476" y="52" fill="#8c8274" font-family="Courier New,ui-monospace,monospace" font-size="9" letter-spacing="1">30D TOKEN PULSE</text>
<text x="814" y="52" fill="#8c8274" font-family="Courier New,ui-monospace,monospace" font-size="9" letter-spacing="0.6" text-anchor="end">TODAY <tspan fill="#ffe09e" font-weight="700">{today_tok} \u00b7 {today_cost}</tspan></text>
{''.join(bar_markup)}

<line x1="46" y1="120" x2="814" y2="120" stroke="rgba(255,224,158,0.08)" stroke-width="1"/>
<text x="46" y="139" fill="#8c8274" font-family="Courier New,ui-monospace,monospace" font-size="10">@{safe_user} \u00b7 {sessions_str} AI coding sessions</text>
<text x="814" y="139" fill="#a99e8e" font-family="Courier New,ui-monospace,monospace" font-size="10" text-anchor="end">tokens.ci/u/{safe_user} \u2197</text>
""".strip()

    return _wrap_svg(
        860,
        156,
        body,
        defs=defs,
        style=style,
        label="tokens.ci AI coding telemetry",
    )


def build_gadgets_header_svg() -> str:
    defs = """
<linearGradient id="ghRule" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#ffe09e" stop-opacity="0"/>
  <stop offset="22%" stop-color="#ffe09e" stop-opacity="0.20"/>
  <stop offset="50%" stop-color="#ff9f1c" stop-opacity="0.34"/>
  <stop offset="78%" stop-color="#ffe09e" stop-opacity="0.20"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0"/>
</linearGradient>
""".strip()

    body = """
<rect x="24" y="8" width="812" height="1" fill="url(#ghRule)"/>
<text x="24" y="30" fill="#ffae34" font-family="Courier New,ui-monospace,monospace" font-size="9.8" font-weight="700" letter-spacing="1.5">FUTURE GADGETS // SELECTED WORKS</text>
<text x="836" y="30" fill="#8f8272" font-family="Courier New,ui-monospace,monospace" font-size="9.8" font-weight="700" letter-spacing="1.2" text-anchor="end">4 ACTIVE WORLDLINES</text>
""".strip()

    return _wrap_svg(
        860,
        36,
        body,
        defs=defs,
        label="Future gadgets selected works",
    )


def build_card_svg(view: dict) -> str:
    style = """
.led-amber { animation: ledPulse 2.5s ease-in-out infinite 0.5s; }
@keyframes ledPulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }
.wave-pulse { stroke-dasharray: 120; stroke-dashoffset: 120; animation: wFlow 3.5s linear infinite; }
@keyframes wFlow { 0% { stroke-dashoffset: 120; } 60% { stroke-dashoffset: 0; } 100% { stroke-dashoffset: -120; } }
""".strip()

    defs = """
<clipPath id="cardClip"><rect x="0" y="0" width="422" height="138" rx="11"/></clipPath>
<linearGradient id="cardBg" x1="0%" y1="0%" x2="0%" y2="100%">
  <stop offset="0%" stop-color="#211d17"/>
  <stop offset="100%" stop-color="#14120f"/>
</linearGradient>
<linearGradient id="topHi" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#ffe8b9" stop-opacity="0"/>
  <stop offset="50%" stop-color="#ffe8b9" stop-opacity="0.28"/>
  <stop offset="100%" stop-color="#ffe8b9" stop-opacity="0"/>
</linearGradient>
<filter id="ledGlow" x="-150%" y="-150%" width="400%" height="400%">
  <feGaussianBlur stdDeviation="1.8" result="blur"/>
  <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
""".strip()

    name = _text(view["name"])
    subtitle = _text(view.get("subtitle") or "")
    name_width = estimate_text_width(view["name"], 14.5, mono=False, bold=True)
    subtitle_x = 16.0 + min(name_width, 260.0) + 8.0
    desc1 = _text(view["description"][0] if view["description"] else "")
    desc2 = _text(view["description"][1] if len(view["description"]) > 1 else "")
    tech = _text(view["tech"])
    stars = safe_int(view["stars"], 0)
    worldline = f"{view['worldline']} · #{view['slot']:02d}"

    subtitle_markup = ""
    if subtitle:
        subtitle_markup = (
            f'<text x="{subtitle_x:.1f}" y="51.5" fill="#7e7466" '
            f'font-family="Courier New,ui-monospace,monospace" font-size="9.8">{subtitle}</text>'
        )

    body = f"""
<rect x="0" y="0" width="422" height="138" rx="11" fill="url(#cardBg)"/>
<rect x="0.5" y="0.5" width="421" height="137" rx="11" fill="none" stroke="rgba(255,224,158,0.12)" stroke-width="1"/>
<rect x="0" y="1" width="422" height="1" fill="url(#topHi)"/>

<text x="16" y="26" fill="#c4985a" font-family="Courier New,ui-monospace,monospace" font-size="9.6" letter-spacing="0.8">{_text(worldline)}</text>
<text x="392" y="26" fill="#ffe09e" font-family="Courier New,ui-monospace,monospace" font-size="11" font-weight="700" text-anchor="end">★ {stars}</text>
{_led(403, 22, AMBER, "led-amber", 2.2)}

<text x="16" y="52" fill="#fff6e5" font-family="Segoe UI,PingFang SC,Microsoft YaHei,sans-serif" font-size="14.5" font-weight="700">{name}</text>
{subtitle_markup}

<text x="16" y="75" fill="#a79c8d" font-family="PingFang SC,Microsoft YaHei,Noto Sans CJK SC,sans-serif" font-size="11.4">{desc1}</text>
<text x="16" y="92" fill="#a79c8d" font-family="PingFang SC,Microsoft YaHei,Noto Sans CJK SC,sans-serif" font-size="11.4">{desc2}</text>

<text x="16" y="120" fill="#7c7264" font-family="Courier New,ui-monospace,monospace" font-size="10">{tech}</text>
<g transform="translate(300 108)">
  <path d="{view['wave']}" fill="none" stroke="#ff9f1c" stroke-opacity="0.20" stroke-width="1.5"/>
  <path class="wave-pulse" d="{view['wave']}" fill="none" stroke="#ffae34" stroke-width="1.8" style="animation-delay:{view['wave_delay']};"/>
</g>
""".strip()

    return _wrap_svg(
        422,
        138,
        body,
        defs=defs,
        style=style,
        label=f"{view['name']} worldline project card",
    )


def _snake_markup(plan: dict) -> tuple[list[str], list[str], str, list[str]]:
    normalized = plan["grid"]
    num_cols = plan["num_cols"]
    eaten_t = plan["eaten_t"]
    full_path = plan["full_path"]
    max_t = plan["max_t"]
    total_t = plan["total_t"]
    delay_s = plan["delay_s"]

    cell = 14.0
    size = 10.8
    ox = 66.0
    oy = 130.0
    board_w = num_cols * cell
    board_h = 7 * cell

    snake_css: list[str] = []
    grid_elems: list[str] = []
    for c in range(num_cols):
        for r in range(7):
            count = normalized[r][c]
            level = count_to_level(count)
            x = ox + c * cell
            y = oy + r * cell
            if count == 0:
                grid_elems.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" rx="2.2" fill="{LEVEL_COLORS[0]}"/>'
                )
            else:
                t_eat = eaten_t[(c, r)]
                p_eat = (t_eat / total_t) * 100.0
                cls = f"ec-{c}-{r}"
                col_hex = LEVEL_COLORS[level]
                snake_css.append(
                    f".{cls}{{fill:{col_hex};animation:eat-{c}-{r} {SNAKE_DURATION:.1f}s linear {delay_s:.2f}s infinite;}}"
                    f"@keyframes eat-{c}-{r}{{0%,{max(0.0, p_eat - 0.12):.3f}%{{fill:{col_hex};}}"
                    f"{p_eat:.3f}%,95.5%{{fill:#1d1a16;}}100%{{fill:{col_hex};}}}}"
                )
                grid_elems.append(
                    f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" rx="2.2" fill="{col_hex}"/>'
                )

    snake_elems: list[str] = []
    for seg_i, (seg_col, seg_sz, off) in enumerate(SEG_SPECS):
        pts = [
            full_path[t + (NUM_SEGS - 1 - seg_i)]
            for t in range(max_t + 1)
        ]
        key_ts = [0]
        for t in range(1, max_t):
            dx1 = pts[t][0] - pts[t - 1][0]
            dy1 = pts[t][1] - pts[t - 1][1]
            dx2 = pts[t + 1][0] - pts[t][0]
            dy2 = pts[t + 1][1] - pts[t][1]
            if (dx1, dy1) != (dx2, dy2):
                key_ts.append(t)
        key_ts.append(max_t)

        keyframes: list[str] = []
        for t in key_ts:
            pct = (t / total_t) * 100.0
            tx = ox + pts[t][0] * cell + off
            ty = oy + pts[t][1] * cell + off
            keyframes.append(
                f"{pct:.3f}%{{transform:translate({tx:.2f}px,{ty:.2f}px);}}"
            )
        end_tx = ox + pts[-1][0] * cell + off
        end_ty = oy + pts[-1][1] * cell + off
        keyframes.append(
            f"100%{{transform:translate({end_tx:.2f}px,{end_ty:.2f}px);}}"
        )

        snake_css.append(
            f".snk-{seg_i}{{animation:sk-{seg_i} {SNAKE_DURATION:.1f}s linear {delay_s:.2f}s infinite;}}"
            f"@keyframes sk-{seg_i}{{{''.join(keyframes)}}}"
        )
        if seg_i == 0:
            snake_elems.append(
                f'<g class="snk-0">'
                f'<rect x="0" y="0" width="{seg_sz}" height="{seg_sz}" rx="3" fill="{seg_col}" filter="url(#snakeGlow)"/>'
                f'<rect x="2.7" y="2.7" width="5.6" height="5.6" rx="1.5" fill="#e6fff7" opacity="0.55"/>'
                f"</g>"
            )
        else:
            snake_elems.append(
                f'<rect class="snk-{seg_i}" x="0" y="0" width="{seg_sz}" height="{seg_sz}" rx="2.5" fill="{seg_col}"/>'
            )
    snake_elems.reverse()

    clip = (
        f'<clipPath id="sk-clip"><rect x="{ox - 4:.1f}" y="{oy - 4:.1f}" '
        f'width="{board_w + 8:.1f}" height="{board_h + 8:.1f}" rx="4"/></clipPath>'
    )
    return snake_css, grid_elems, clip, snake_elems


def build_bottom_svg(user: dict, metrics: dict) -> str:
    total_contrib = metrics["total_contributions"]
    pub_stars = metrics["public_stars"]
    best_streak = metrics["best_streak"]
    last30 = metrics["last30"]

    cumulative: list[int] = []
    running = 0
    for count in last30:
        running += count
        cumulative.append(running)

    max_cum = max(cumulative) if cumulative else 0
    max_day = max(last30) if last30 else 0
    max_cum = max_cum or 1
    max_day = max_day or 1

    plot_x0 = 392.0
    plot_x1 = 836.0
    plot_span = plot_x1 - plot_x0
    cum_points = [
        (
            plot_x0 + i * (plot_span / 29.0),
            100.0 - (value / max_cum) * 44.0,
        )
        for i, value in enumerate(cumulative)
    ]
    day_points = [
        (
            plot_x0 + i * (plot_span / 29.0),
            98.0 - (value / max_day) * 30.0,
        )
        for i, value in enumerate(last30)
    ]
    cum_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in cum_points)
    day_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in day_points)
    cum_area = f"{plot_x0:.1f},102 {cum_poly} {plot_x1:.1f},102"
    cum_end_x, cum_end_y = cum_points[-1]
    day_end_x, day_end_y = day_points[-1]

    plan = build_snake_plan(snake_grid_from_user(user))
    snake_css, grid_elems, clip, snake_elems = _snake_markup(plan)

    legend_squares = "".join(
        f'<rect x="{710 + i * 13}" y="244" width="9" height="9" rx="2" fill="{color}"/>'
        for i, color in enumerate(LEVEL_COLORS)
    )

    style = (
        """
.nx-breath { animation: nxBreath 4.2s ease-in-out infinite; }
@keyframes nxBreath { 0%, 100% { opacity: 0.96; } 50% { opacity: 0.82; } }
.osc-sweep { animation: oscScan 4.4s linear infinite; }
@keyframes oscScan { 0% { transform: translateX(-44px); } 100% { transform: translateX(484px); } }
""".strip()
        + "\n"
        + "\n".join(snake_css)
    )

    defs = (
        """
<linearGradient id="botBg" x1="0%" y1="0%" x2="0%" y2="100%">
  <stop offset="0%" stop-color="#0d1117"/>
  <stop offset="18%" stop-color="#0f0f0e"/>
  <stop offset="82%" stop-color="#0f0f0e"/>
  <stop offset="100%" stop-color="#0d1117"/>
</linearGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
  <circle cx="1" cy="1" r="0.9" fill="#ffe09e" fill-opacity="0.055"/>
</pattern>
<linearGradient id="dotFade" x1="0%" y1="0%" x2="0%" y2="100%">
  <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
  <stop offset="20%" stop-color="#ffffff" stop-opacity="0.8"/>
  <stop offset="80%" stop-color="#ffffff" stop-opacity="0.8"/>
  <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
</linearGradient>
<mask id="dotsMask"><rect width="860" height="286" fill="url(#dotFade)"/></mask>
<clipPath id="oscClip"><rect x="392" y="46" width="444" height="58"/></clipPath>
<linearGradient id="fadeRule" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#ffe09e" stop-opacity="0"/>
  <stop offset="22%" stop-color="#ffe09e" stop-opacity="0.20"/>
  <stop offset="50%" stop-color="#ff9f1c" stop-opacity="0.34"/>
  <stop offset="78%" stop-color="#ffe09e" stop-opacity="0.20"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0"/>
</linearGradient>
<linearGradient id="areaGrad" x1="0%" y1="0%" x2="0%" y2="100%">
  <stop offset="0%" stop-color="#ffae34" stop-opacity="0.26"/>
  <stop offset="100%" stop-color="#ffae34" stop-opacity="0"/>
</linearGradient>
<linearGradient id="oscSweepGrad" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#ffe09e" stop-opacity="0"/>
  <stop offset="50%" stop-color="#ffe09e" stop-opacity="0.10"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0"/>
</linearGradient>
<filter id="statGlow" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="3" result="blur"/>
  <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<filter id="snakeGlow" x="-150%" y="-150%" width="400%" height="400%">
  <feGaussianBlur stdDeviation="2.4" result="blur"/>
  <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
""".strip()
        + "\n"
        + clip
    )

    body = f"""
<rect x="0" y="0" width="860" height="286" fill="url(#botBg)"/>
<rect x="0" y="0" width="860" height="286" fill="url(#dots)" mask="url(#dotsMask)"/>
<rect x="24" y="10" width="812" height="1" fill="url(#fadeRule)"/>

<g aria-label="CONTRIB">
  <rect x="24" y="50" width="1.5" height="44" fill="rgba(255,159,28,0.38)"/>
  <text class="nx-breath" x="36" y="76" fill="#ffbe55" font-family="Courier New,ui-monospace,monospace" font-size="24" font-weight="700" filter="url(#statGlow)">{total_contrib}</text>
  <text x="36" y="92" fill="#847a6c" font-family="Courier New,ui-monospace,monospace" font-size="8.6" letter-spacing="1">CONTRIB</text>
</g>
<g aria-label="STARS">
  <rect x="142" y="50" width="1.5" height="44" fill="rgba(255,159,28,0.38)"/>
  <text class="nx-breath" x="154" y="76" fill="#ffbe55" font-family="Courier New,ui-monospace,monospace" font-size="24" font-weight="700" filter="url(#statGlow)">{pub_stars}</text>
  <text x="154" y="92" fill="#847a6c" font-family="Courier New,ui-monospace,monospace" font-size="8.6" letter-spacing="1">STARS</text>
</g>
<g aria-label="STREAK">
  <rect x="260" y="50" width="1.5" height="44" fill="rgba(255,159,28,0.38)"/>
  <text class="nx-breath" x="272" y="76" fill="#ffbe55" font-family="Courier New,ui-monospace,monospace" font-size="24" font-weight="700" filter="url(#statGlow)">{best_streak}d</text>
  <text x="272" y="92" fill="#847a6c" font-family="Courier New,ui-monospace,monospace" font-size="8.6" letter-spacing="1">STREAK</text>
</g>

<text x="392" y="38" fill="#8f8272" font-family="Courier New,ui-monospace,monospace" font-size="9.3" font-weight="700" letter-spacing="1.2">30D ACTIVITY WAVEFORM</text>
<text x="770" y="38" fill="#ffe09e" font-family="Courier New,ui-monospace,monospace" font-size="9" font-weight="700" text-anchor="end">━ CUM</text>
<text x="836" y="38" fill="#ff9f1c" font-family="Courier New,ui-monospace,monospace" font-size="9" font-weight="700" text-anchor="end">━ DAILY</text>
<line x1="392" y1="100" x2="832" y2="100" stroke="#ffffff" stroke-opacity="0.07" stroke-width="1" stroke-dasharray="3 4"/>
<polygon points="{cum_area}" fill="url(#areaGrad)"/>
<polyline points="{cum_poly}" fill="none" stroke="#ffe09e" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>
<polyline points="{day_poly}" fill="none" stroke="#ff9f1c" stroke-width="1.3" opacity="0.88" stroke-linejoin="round" stroke-linecap="round"/>
<circle cx="{cum_end_x:.1f}" cy="{cum_end_y:.1f}" r="3" fill="#ffe09e"/>
<circle cx="{day_end_x:.1f}" cy="{day_end_y:.1f}" r="2.4" fill="#ff9f1c"/>
<g clip-path="url(#oscClip)"><rect class="osc-sweep" x="392" y="46" width="36" height="58" fill="url(#oscSweepGrad)"/></g>

<rect x="24" y="120" width="812" height="144" rx="11" fill="rgba(16,14,11,0.68)" stroke="rgba(255,224,158,0.09)" stroke-width="1"/>
{''.join(grid_elems)}
<g clip-path="url(#sk-clip)">{''.join(snake_elems)}</g>

<text x="40" y="252" fill="#8c8274" font-family="Courier New,ui-monospace,monospace" font-size="9.3">{total_contrib} contributions in the last year</text>
<text x="702" y="252" fill="#8c8274" font-family="Courier New,ui-monospace,monospace" font-size="9.3" text-anchor="end">Less</text>
{legend_squares}
<text x="778" y="252" fill="#8c8274" font-family="Courier New,ui-monospace,monospace" font-size="9.3">More</text>
<rect x="24" y="280" width="812" height="1" fill="url(#fadeRule)"/>
""".strip()

    return _wrap_svg(
        860,
        286,
        body,
        defs=defs,
        style=style,
        label="Steins Gate activity telemetry and contribution snake",
    )


def build_dmail_svg() -> str:
    style = """
.dmail-ring { transform-box: fill-box; transform-origin: center; animation: dmailPing 1.9s ease-out infinite; }
@keyframes dmailPing { 0% { transform: scale(1); opacity: 0.75; } 100% { transform: scale(3.2); opacity: 0; } }
""".strip()

    defs = """
<linearGradient id="pillBg" x1="0%" y1="0%" x2="100%" y2="100%">
  <stop offset="0%" stop-color="#ff9f1c" stop-opacity="0.18"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0.08"/>
</linearGradient>
<filter id="dmailGlow" x="-150%" y="-150%" width="400%" height="400%">
  <feGaussianBlur stdDeviation="2" result="blur"/>
  <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
""".strip()

    body = """
<rect x="0.5" y="0.5" width="183" height="35" rx="18" fill="url(#pillBg)" stroke="rgba(255,180,70,0.44)" stroke-width="1"/>
<circle class="dmail-ring" cx="45" cy="18" r="3.5" fill="none" stroke="#ff9f1c" stroke-width="1.4"/>
<circle cx="45" cy="18" r="3.5" fill="#ff9f1c" filter="url(#dmailGlow)"/>
<text x="57" y="22.4" fill="#ffe09e" font-family="Courier New,ui-monospace,monospace" font-size="11.8" font-weight="700" letter-spacing="0.3">Send a D-Mail</text>
""".strip()

    return _wrap_svg(
        184,
        36,
        body,
        defs=defs,
        style=style,
        label="Send a D-Mail",
    )


def generate_assets(
    user: dict,
    username: str,
    portrait_bytes: bytes,
    output_dir: Path,
    tokens_data: dict | None = None,
) -> dict[str, Path]:
    public_repos = public_repos_from_user(user)
    metrics = build_metrics(user, public_repos)
    language_slots = build_language_slots(public_repos)
    card_views = select_card_views(public_repos, username)
    tokens_metrics = build_tokens_metrics(tokens_data)

    assets = {
        "top.svg": build_top_svg(username, metrics, portrait_bytes, language_slots),
        "tokens.svg": build_tokens_svg(tokens_metrics, username),
        "gadgets-header.svg": build_gadgets_header_svg(),
        "card-1.svg": build_card_svg(card_views[0]),
        "card-2.svg": build_card_svg(card_views[1]),
        "card-3.svg": build_card_svg(card_views[2]),
        "card-4.svg": build_card_svg(card_views[3]),
        "bottom.svg": build_bottom_svg(user, metrics),
        "dmail-btn.svg": build_dmail_svg(),
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}
    for filename, content in assets.items():
        path = output_dir / filename
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        written[filename] = path
    return written


def _resolve_portrait_path(portrait: str) -> Path:
    candidate = Path(portrait)
    if candidate.is_absolute():
        return candidate
    if candidate.exists():
        return candidate
    root_candidate = ROOT / candidate
    if root_candidate.exists():
        return root_candidate
    return candidate


def load_input_user(input_json: str) -> dict:
    path = Path(input_json)
    with path.open("r", encoding="utf-8-sig") as handle:
        payload = json.load(handle)
    return extract_user(payload)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate Steins Gate themed GitHub profile SVG assets."
    )
    parser.add_argument(
        "--username",
        default=DEFAULT_USERNAME,
        help="GitHub username to render (default: xiaomai1011).",
    )
    parser.add_argument(
        "--output-dir",
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for generated SVG files (default: dist/assets).",
    )
    parser.add_argument(
        "--input-json",
        default=None,
        help="Optional local GraphQL JSON file; disables all network requests.",
    )
    parser.add_argument(
        "--portrait",
        default=DEFAULT_PORTRAIT,
        help="PNG portrait embedded in top.svg (default: src/assets/kurisu_amadeus_256.png).",
    )
    parser.add_argument(
        "--tokens-json",
        default=None,
        help="Optional local tokens.ci JSON file; skips all tokens.ci network requests.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.input_json:
            user = load_input_user(args.input_json)
        else:
            token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
            if not token:
                print(
                    "Error: set PROFILE_TOKEN or GITHUB_TOKEN, or pass --input-json.",
                    file=sys.stderr,
                )
                return 1
            payload = fetch_profile_data(args.username, token)
            user = extract_user(payload)

        if args.tokens_json:
            tokens_payload = load_tokens_payload(args.tokens_json)
        elif args.input_json:
            tokens_payload = None
        else:
            tokens_payload = fetch_tokens_data(args.username)

        portrait_path = _resolve_portrait_path(args.portrait)
        portrait_bytes = portrait_path.read_bytes()
        written = generate_assets(
            user,
            args.username,
            portrait_bytes,
            Path(args.output_dir),
            tokens_payload,
        )
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Generated {len(written)} SVG assets in {args.output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
