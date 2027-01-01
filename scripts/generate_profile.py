#!/usr/bin/env python3
"""Generate the Steins Gate themed GitHub profile SVG assets.

The generator intentionally depends only on the Python 3 standard library.
Private repositories are filtered out before any public statistic, language
distribution, or project card is derived.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[1]
SVG_NS = "http://www.w3.org/2000/svg"
GRAPHQL_URL = "https://api.github.com/graphql"
DEFAULT_USERNAME = "xiaomai1011"
DEFAULT_OUTPUT_DIR = "dist/assets"
DEFAULT_PORTRAIT = "src/assets/kurisu_amadeus_256.png"

CARD_BG = "#1b1916"
CARD_INNER = "#14120f"
BORDER = "rgba(255,224,158,0.20)"
BORDER_HI = "rgba(255,159,28,0.44)"
INK = "#fff6e5"
SUB = "#a99e8e"
GOLD = "#ffe09e"
AMBER = "#ff9f1c"
AMBER_BRIGHT = "#ffae34"
MINT = "#38d9a9"

NUM_SEGS = 8
IDLE_TAIL = 10
SNAKE_DURATION = 14.0

LEVEL_COLORS = ["#221e19", "#5c3b14", "#a86214", "#ff9f1c", "#ffe09e"]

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
        "desc": [
            "多平台聚合的本地优先 Windows 桌面学习工作台：",
            "学习通 / 教务 / 雨课堂 / Canvas / MOOC / .ics。",
        ],
        "curated_pair": ("TypeScript", "Go"),
        "wave": "M2,14 Q26,11 48,9 T86,5 T110,3",
        "wave_delay": "0s",
    },
    {
        "slot": 2,
        "name": "GZIST-NetKeeper",
        "worldline": "0.571024",
        "desc": [
            "校园网 Dr.COM / eportal 自动登录保活工具，",
            "掉线自动重连、开机自启、后台静默运行。",
        ],
        "curated_pair": ("Go", "Popular"),
        "wave": "M2,12 Q24,6 50,9 T86,4 T110,6",
        "wave_delay": "0.8s",
    },
    {
        "slot": 3,
        "name": "VibeDeck",
        "worldline": "1.130205",
        "desc": [
            "把 GitHub 上的本地项目整理成一张",
            "每天都能看一眼的项目甲板 · Go + MyGo。",
        ],
        "curated_pair": ("Go", "TypeScript"),
        "wave": "M2,15 Q26,12 52,8 T84,7 T110,4",
        "wave_delay": "1.5s",
    },
    {
        "slot": 4,
        "name": "GZIST-Hotspot",
        "worldline": "0.409420",
        "desc": [
            "校园网有线转热点一键开关与防断网工具，",
            "网卡自适应 + Wi-Fi Direct 排障手册。",
        ],
        "curated_pair": ("Go", "PowerShell"),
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
                f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="{color}"/>'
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


def _card_tech_text(
    spec: dict,
    repo: dict,
    matched: bool,
    stars: int,
) -> str:
    languages = repo_languages(repo)
    language_names = [name for name, _ in languages]
    primary = primary_language(repo, languages)

    if matched and spec["slot"] == 2 and primary == "Go":
        return f"Go · Popular ★{stars}"

    if matched and spec.get("curated_pair"):
        first, second = spec["curated_pair"]
        if primary != first:
            candidates = [primary]
            if second in language_names and second != primary:
                candidates.append(second)
            else:
                for name in language_names:
                    if name != primary:
                        candidates.append(name)
                        break
            return " · ".join(candidates[:2])
        if second in language_names or not language_names:
            return f"{first} · {second}"
        for name in language_names:
            if name != first:
                return f"{first} · {name}"
        return first

    if language_names:
        other = next((name for name in language_names if name != primary), None)
        return f"{primary} · {other}" if other else primary
    return primary or "PUBLIC"


def _build_card_view(spec: dict, repo: dict | None, matched: bool) -> dict:
    if repo is None:
        return {
            "slot": spec["slot"],
            "worldline": spec["worldline"],
            "name": f"Future Gadget {spec['slot']:02d}",
            "stars": 0,
            "description": ["新世界线正在收束，", "等待下一台未来道具启动。"],
            "tech": "PUBLIC · OPEN SOURCE",
            "wave": spec["wave"],
            "wave_delay": spec["wave_delay"],
        }

    stars = max(0, safe_int(repo.get("stargazerCount", repo.get("stars", 0)), 0))
    raw_name = str(repo.get("name") or spec["name"])
    display_name = ellipsize_text(raw_name, 220, 13.5, mono=False, bold=True)
    tech = _card_tech_text(spec, repo, matched, stars)
    tech = ellipsize_text(tech, 270, 10.0, mono=True)

    if matched:
        description = list(spec["desc"])
    else:
        raw_description = repo.get("description") or "新世界线正在收束，等待下一台未来道具启动。"
        description = wrap_two_lines(raw_description, 382, 11.4, mono=False)

    return {
        "slot": spec["slot"],
        "worldline": spec["worldline"],
        "name": display_name,
        "stars": stars,
        "description": description,
        "tech": tech,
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


def build_snake_path(
    grid: list[list[int]],
) -> tuple[list[tuple[int, int]], dict[tuple[int, int], int]]:
    plan = build_snake_plan(grid)
    return plan["board_path"], plan["eaten_t"]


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


def build_hero_svg(
    user: dict,
    username: str,
    metrics: dict,
    portrait_bytes: bytes,
) -> str:
    portrait_b64 = base64.b64encode(portrait_bytes).decode("ascii")
    followers = metrics["followers"]
    pub_stars = metrics["public_stars"]
    pub_repo_total = metrics["public_repo_total"]
    safe_user = _text(username)

    dialogue_line = f"信号正常。欢迎来到 {username} 的实验室……"
    if estimate_text_width(dialogue_line, 10.6, mono=False) > 255:
        fitted_user = ellipsize_text(username, 120, 10.6, mono=False)
        dialogue_line = f"信号正常。欢迎来到 {fitted_user} 的实验室……"

    title_text = f"Hi, I'm {username}"
    stamp_x = min(
        700.0,
        324.0 + estimate_text_width(title_text, 24, mono=False, bold=True) + 10.0,
    )

    style = (
        _common_led_style()
        + """
.g-cw { transform-box: fill-box; transform-origin: center; animation: spinCW 36s linear infinite; }
.g-ccw { transform-box: fill-box; transform-origin: center; animation: spinCCW 23s linear infinite; }
@keyframes spinCW { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
@keyframes spinCCW { from { transform: rotate(360deg); } to { transform: rotate(0deg); } }
.crt-beam { animation: beamSweep 5s linear infinite; }
@keyframes beamSweep { 0% { transform: translateY(-30px); } 100% { transform: translateY(264px); } }
.nw-line { stroke-dasharray: 84; stroke-dashoffset: 84; animation: nwDraw 2.3s linear infinite; }
@keyframes nwDraw { 0% { stroke-dashoffset: 84; opacity: 0.2; } 55% { stroke-dashoffset: 0; opacity: 1; } 100% { stroke-dashoffset: -84; opacity: 0.2; } }
.crt-kurisu { animation: kFloat 3.4s ease-in-out infinite; }
@keyframes kFloat { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-3px); } }
.eq-bar { transform-box: fill-box; transform-origin: 50% 100%; animation: eqJump 0.5s steps(4, end) infinite alternate; }
@keyframes eqJump { 0% { transform: scaleY(0.18); } 100% { transform: scaleY(1); } }
.vn-tri { animation: triBlink 0.9s steps(2, start) infinite; }
@keyframes triBlink { to { visibility: hidden; } }
.rs-a { animation: rsA 8.5s steps(1, end) infinite; }
.rs-b { animation: rsB 8.5s steps(1, end) infinite; }
@keyframes rsA { 0%, 78%, 85%, 88%, 100% { opacity: 1; } 79%, 84%, 86%, 87% { opacity: 0; } }
@keyframes rsB { 0%, 78%, 85%, 88%, 100% { opacity: 0; } 79%, 84%, 86%, 87% { opacity: 0.98; } }
.cur { animation: curBlink 1s steps(2, start) infinite; }
@keyframes curBlink { to { visibility: hidden; } }
""".strip()
    )

    defs = (
        _common_led_filter()
        + """
<clipPath id="heroClip"><rect x="0" y="0" width="860" height="284" rx="10"/></clipPath>
<clipPath id="crtClip"><rect x="14" y="15" width="292" height="254" rx="8"/></clipPath>
<clipPath id="dlgClip"><rect x="22" y="205" width="276" height="56" rx="5"/></clipPath>
<linearGradient id="heroBg" x1="0%" y1="0%" x2="100%" y2="100%">
  <stop offset="0%" stop-color="#191714"/>
  <stop offset="56%" stop-color="#221e19"/>
  <stop offset="100%" stop-color="#261e16"/>
</linearGradient>
<linearGradient id="heroTopLine" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#ff9f1c" stop-opacity="0.15"/>
  <stop offset="35%" stop-color="#ff9f1c" stop-opacity="1"/>
  <stop offset="68%" stop-color="#ffe09e" stop-opacity="1"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0.12"/>
</linearGradient>
<radialGradient id="crtBg" cx="50%" cy="38%" r="70%">
  <stop offset="0%" stop-color="#251f18"/>
  <stop offset="68%" stop-color="#14110e"/>
  <stop offset="100%" stop-color="#0c0a08"/>
</radialGradient>
<linearGradient id="beamGrad" x1="0%" y1="0%" x2="0%" y2="100%">
  <stop offset="0%" stop-color="#ffe09e" stop-opacity="0"/>
  <stop offset="50%" stop-color="#ffe09e" stop-opacity="0.07"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0"/>
</linearGradient>
<pattern id="scanDark" width="4" height="4" patternUnits="userSpaceOnUse">
  <rect x="0" y="2" width="4" height="2" fill="#000000" fill-opacity="0.28"/>
</pattern>
<pattern id="scanFront" width="4" height="4" patternUnits="userSpaceOnUse">
  <rect x="0" y="2" width="4" height="2" fill="#000000" fill-opacity="0.05"/>
</pattern>
<filter id="rsGlow" x="-40%" y="-40%" width="180%" height="180%">
  <feGaussianBlur stdDeviation="2.4" result="blur"/>
  <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<filter id="portraitGlow" x="-15%" y="-15%" width="130%" height="130%">
  <feGaussianBlur in="SourceAlpha" stdDeviation="5" result="blur"/>
  <feFlood flood-color="#ff9f1c" flood-opacity="0.14" result="color"/>
  <feComposite in="color" in2="blur" operator="in" result="shadow"/>
  <feMerge><feMergeNode in="shadow"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
""".strip()
    )

    tubes = []
    for i in range(8):
        tube_x = 338 + i * 52
        tubes.append(
            f'<rect x="{tube_x}" y="49" width="44" height="50" rx="7" '
            f'fill="#20160f" stroke="#6c4e2e" stroke-width="1.1"/>'
            f'<rect x="{tube_x + 6}" y="54" width="5" height="39" rx="2.5" '
            f'fill="#ffffff" opacity="0.04"/>'
        )

    digit_xs = [360, 464, 516, 568, 620, 672, 724]
    steins_digits = ["1", "0", "4", "8", "5", "9", "6"]
    alpha_digits = ["0", "5", "7", "1", "0", "2", "4"]

    steins_text = "".join(
        f'<text x="{x}" y="85">{digit}</text>'
        for x, digit in zip(digit_xs, steins_digits)
    )
    alpha_text = "".join(
        f'<text x="{x}" y="85">{digit}</text>'
        for x, digit in zip(digit_xs, alpha_digits)
    )

    body = f"""
<desc>Reading Steiner divergence meter: 1.048596 / 0.571024.</desc>
<g clip-path="url(#heroClip)">
  <rect x="0" y="0" width="860" height="284" fill="url(#heroBg)"/>
  <rect x="0" y="0" width="860" height="2" fill="url(#heroTopLine)"/>
  <g transform="translate(667 156)" opacity="0.20">
    <g class="g-cw" stroke="#ff9f1c" fill="none">
      <circle cx="150" cy="104" r="56" stroke-width="9" stroke-dasharray="9 6.6"/>
      <circle cx="150" cy="104" r="49" stroke-width="3"/>
      <circle cx="150" cy="104" r="24" stroke-width="2"/>
    </g>
    <g class="g-ccw" stroke="#ffe09e" fill="none">
      <circle cx="64" cy="128" r="34" stroke-width="7" stroke-dasharray="8 6.3"/>
      <circle cx="64" cy="128" r="28" stroke-width="2.5"/>
    </g>
  </g>
</g>

<rect x="14" y="15" width="292" height="254" rx="8" fill="url(#crtBg)"/>
<g clip-path="url(#crtClip)">
  <g fill="#5e4d3a" opacity="0.32">
    <rect x="24" y="53" width="52" height="5"/>
    <rect x="24" y="64" width="52" height="5"/>
    <rect x="24" y="75" width="52" height="5"/>
    <rect x="24" y="86" width="52" height="5"/>
    <rect x="240" y="51" width="56" height="122" fill="#3a2f24"/>
    <rect x="246" y="61" width="11" height="26"/>
    <rect x="261" y="67" width="10" height="20"/>
  </g>
  <rect x="14" y="15" width="292" height="254" fill="url(#scanDark)"/>

  <image class="crt-kurisu" x="61" y="43" width="198" height="198"
         href="data:image/png;base64,{portrait_b64}"
         preserveAspectRatio="xMidYMid meet" style="image-rendering:auto"
         filter="url(#portraitGlow)"/>

  <rect class="crt-beam" x="14" y="15" width="292" height="26" fill="url(#beamGrad)"/>
  <rect x="14" y="15" width="292" height="254" fill="url(#scanFront)"/>

  <rect x="24" y="24" width="126" height="18" rx="4" fill="rgba(16,13,10,0.90)" stroke="#574430" stroke-width="1"/>
  {_led(33, 33, AMBER, "led-amber", 2.3)}
  <text x="39" y="36.4" fill="#fff5e1" font-family="'Courier New',ui-monospace,monospace" font-size="9.2" font-weight="700">AMADEUS [KURISU]</text>

  <rect x="210" y="24" width="86" height="18" rx="4" fill="rgba(16,13,10,0.90)" stroke="rgba(255,224,158,0.42)" stroke-width="1"/>
  {_led(219, 33, MINT, "led-mint", 2.3)}
  <text x="225" y="36.4" fill="#ffe09e" font-family="'Courier New',ui-monospace,monospace" font-size="9.2" font-weight="700">SYNC 99.8%</text>

  <g transform="translate(236 49)">
    <polyline class="nw-line" points="0,9 14,9 19,2 25,16 31,5 36,9 60,9" fill="none" stroke="#38d9a9" stroke-width="1.5"/>
  </g>

  <rect class="eq-bar" x="26" y="176" width="3" height="22" rx="1" fill="#ff9f1c" style="animation-duration:0.50s;animation-delay:0s;"/>
  <rect class="eq-bar" x="32" y="176" width="3" height="22" rx="1" fill="#ffe09e" style="animation-duration:0.40s;animation-delay:0.10s;"/>
  <rect class="eq-bar" x="38" y="176" width="3" height="22" rx="1" fill="#ff9f1c" style="animation-duration:0.62s;animation-delay:0.20s;"/>
  <rect class="eq-bar" x="44" y="176" width="3" height="22" rx="1" fill="#ffe09e" style="animation-duration:0.46s;animation-delay:0.06s;"/>
  <rect class="eq-bar" x="50" y="176" width="3" height="22" rx="1" fill="#38d9a9" style="animation-duration:0.56s;animation-delay:0.16s;"/>
  <rect class="eq-bar" x="56" y="176" width="3" height="22" rx="1" fill="#ff9f1c" style="animation-duration:0.42s;animation-delay:0.25s;"/>

  <rect x="22" y="205" width="276" height="56" rx="5" fill="rgba(13,11,9,0.92)" stroke="#4a3b2a" stroke-width="1"/>
  <g clip-path="url(#dlgClip)">
    <rect x="22" y="205" width="3" height="56" fill="#ff9f1c"/>
  </g>
  <text x="32" y="220" fill="#fff6e5" font-family="'PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif" font-size="10.6">{_text(dialogue_line)}</text>
  <text x="32" y="234" fill="#fff6e5" font-family="'PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif" font-size="10.6">别随便叫我助手！</text>
  <text x="32" y="250" fill="#ffae34" font-family="'PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif" font-size="9.1">信号は正常よ。……助手って呼ぶな！</text>
  <text class="vn-tri" x="289" y="250" fill="#ffe09e" font-family="'PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif" font-size="9.1" text-anchor="end">▼</text>
</g>
<rect x="18" y="19" width="284" height="246" rx="6" fill="none" stroke="#ffa82c" stroke-opacity="0.10" stroke-width="8" clip-path="url(#crtClip)"/>
<rect x="14" y="15" width="292" height="254" rx="8" fill="none" stroke="#594631" stroke-width="1.5"/>

<text x="324" y="27" fill="#ff9f1c" font-family="'Courier New',ui-monospace,monospace" font-size="10.5" font-weight="700" letter-spacing="0.4">WORLDLINE DIVERGENCE // 未来道具研究所</text>
{_led(767, 23.5, MINT, "led-mint", 2.5)}
<text x="844" y="27" fill="#ffe09e" font-family="'Courier New',ui-monospace,monospace" font-size="10.5" font-weight="700" text-anchor="end">STEINS GATE</text>

<rect x="324" y="38" width="520" height="72" rx="7" fill="#13100d" stroke="#684d2c" stroke-width="1.4"/>
{''.join(tubes)}
<g class="rs-a" filter="url(#rsGlow)" fill="#ffb84d" font-family="'Courier New',monospace" font-size="33" font-weight="700" text-anchor="middle">
  {steins_text}<circle cx="412" cy="85" r="3.4"/>
</g>
<g class="rs-b" filter="url(#rsGlow)" fill="#ff7315" font-family="'Courier New',monospace" font-size="33" font-weight="700" text-anchor="middle">
  {alpha_text}<circle cx="412" cy="85" r="3.4"/>
</g>
<text x="792" y="72" fill="#fff6e5" font-family="ui-monospace,monospace" font-size="18" font-weight="800" text-anchor="middle">{pub_repo_total}</text>
<text x="792" y="90" fill="#ffe09e" font-family="ui-monospace,monospace" font-size="9.5" font-weight="700" text-anchor="middle">REPOS</text>

<text x="324" y="158" fill="#fff6e5" font-family="'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif" font-size="24" font-weight="800" aria-label="{_attr(title_text)}">Hi, I'm <tspan fill="#ffe09e">{safe_user}</tspan></text>
<rect x="{stamp_x:.1f}" y="137" width="138" height="22" rx="4" fill="rgba(255,159,28,0.14)" stroke="rgba(255,159,28,0.44)" stroke-width="1"/>
<text x="{stamp_x + 69:.1f}" y="152" fill="#ff9f1c" font-family="'Courier New',ui-monospace,monospace" font-size="10" font-weight="700" text-anchor="middle">FUTURE GADGET LAB</text>
<text x="324" y="182" fill="#d6cab8" font-family="'PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif" font-size="13.5">AI 全栈开发者 · Steins Gate 爱好者</text>

<line x1="324" y1="242" x2="844" y2="242" stroke="rgba(255,224,158,0.20)" stroke-width="1" stroke-dasharray="4 4"/>
<text x="324" y="260" fill="#ff9f1c" font-family="'Courier New',ui-monospace,monospace" font-size="12" font-weight="700">> EL PSY CONGROO.</text>
<rect class="cur" x="454" y="249" width="8" height="13" fill="#ffe09e"/>
<text x="844" y="260" fill="#a99e8e" font-family="'Courier New',ui-monospace,monospace" font-size="11" text-anchor="end">Followers {followers} · Stars {pub_stars} · UTC+8</text>

<rect x="0.5" y="0.5" width="859" height="283" rx="10" fill="none" stroke="rgba(255,224,158,0.20)" stroke-width="1"/>
""".strip()

    return _wrap_svg(
        860,
        284,
        body,
        defs=defs,
        style=style,
        label="Steins Gate Profile Hero",
    )


def build_middle_svg(
    username: str,
    language_slots: list[dict],
) -> str:
    safe_user = _text(username)
    slot_colors = [GOLD, AMBER, MINT]
    slot_ys = [41.5, 58.5, 75.5]
    text_ys = [49.0, 66.0, 83.0]

    segment_markup: list[str] = []
    for row_index, (slot, color, bar_y, text_y) in enumerate(
        zip(language_slots, slot_colors, slot_ys, text_ys)
    ):
        label = _text(slot["label"])
        pct = safe_int(slot["pct"], 0)
        filled = max(0, min(10, safe_int(slot["filled"], 0)))
        segment_markup.append(
            f'<text x="449.5" y="{text_y:.1f}" fill="#fff6e5" '
            f'font-family="\'Courier New\',ui-monospace,monospace" font-size="11" font-weight="600">{label}</text>'
        )
        for i in range(10):
            seg_x = 549.5 + i * (23.25 + 2.5)
            if i < filled:
                delay = i * 0.09 + row_index * 0.16
                segment_markup.append(
                    f'<rect class="seg-on" x="{seg_x:.2f}" y="{bar_y:.1f}" width="23.25" height="7" rx="1.5" '
                    f'fill="{color}" style="animation-delay:{delay:.2f}s;"/>'
                )
            else:
                segment_markup.append(
                    f'<rect x="{seg_x:.2f}" y="{bar_y:.1f}" width="23.25" height="7" rx="1.5" fill="#2b2721"/>'
                )
        segment_markup.append(
            f'<text x="846.5" y="{text_y:.1f}" fill="#a99e8e" '
            f'font-family="\'Courier New\',ui-monospace,monospace" font-size="10.5" text-anchor="end">{pct}%</text>'
        )

    sprites = [
        ("METAL UPA", METAL_UPA, "glint-icon"),
        ("GEL-BANANA", GEL_BANANA, "wiggle-icon"),
        ("LABMEM PIN", LABMEM_PIN, ""),
        ("DR PEPPER", DR_PEPPER, ""),
    ]
    badge_markup: list[str] = []
    badge_w = 94.75
    for index, (label, matrix, anim_class) in enumerate(sprites):
        bx = 449.5 + index * (badge_w + 6.0)
        center_x = bx + badge_w / 2.0
        icon_x = bx + (badge_w - 32.0) / 2.0
        rects = sprite_to_svg_rects(matrix, scale=2)
        badge_markup.append(
            f'<rect x="{bx:.2f}" y="104" width="{badge_w:.2f}" height="62" rx="6" '
            f'fill="#14120f" stroke="#3b3124" stroke-width="1"/>'
            f'<g transform="translate({icon_x:.2f} 109)">'
            f'<g class="{anim_class}" shape-rendering="crispEdges">{rects}</g>'
            f"</g>"
            f'<text x="{center_x:.2f}" y="157" fill="#a99e8e" '
            f'font-family="\'Courier New\',ui-monospace,monospace" font-size="8.6" text-anchor="middle">{label}</text>'
        )

    phonewave_pixels = sprite_to_svg_rects(
        PHONEWAVE_SPRITE,
        scale=3.0,
        ox=347.5,
        oy=89.0,
        palette=PHONEWAVE_PALETTE,
    )

    style = (
        _common_led_style()
        + """
.ibn-sweep { animation: ibnSweep 5.6s linear infinite; }
@keyframes ibnSweep { 0% { transform: translateY(-28px); } 100% { transform: translateY(165px); } }
.seg-on { animation: segShimmer 3.4s ease-in-out infinite; }
@keyframes segShimmer { 0%, 72%, 100% { filter: brightness(1); } 84% { filter: brightness(1.42); } }
.glint-icon { animation: uGlint 3.4s ease-in-out infinite; }
@keyframes uGlint { 0%, 82%, 100% { filter: brightness(1); } 90% { filter: brightness(1.55) drop-shadow(0 0 4px #ffe09e); } }
.wiggle-icon { transform-box: fill-box; transform-origin: center; animation: bWig 2.6s steps(2, end) infinite; }
@keyframes bWig { 0%, 100% { transform: rotate(0deg); } 50% { transform: rotate(-6deg); } }
.pw-bob { animation: pwBob 2.8s ease-in-out infinite; }
@keyframes pwBob { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-2px); } }
""".strip()
    )

    defs = (
        _common_led_filter()
        + """
<clipPath id="ibnClip"><rect x="0.5" y="0.5" width="423" height="177" rx="9"/></clipPath>
<linearGradient id="ibnBeamGrad" x1="0%" y1="0%" x2="0%" y2="100%">
  <stop offset="0%" stop-color="#ffe09e" stop-opacity="0"/>
  <stop offset="50%" stop-color="#ffe09e" stop-opacity="0.07"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0"/>
</linearGradient>
<pattern id="ibnScan" width="4" height="4" patternUnits="userSpaceOnUse">
  <rect x="0" y="2" width="4" height="2" fill="#000000" fill-opacity="0.16"/>
</pattern>
""".strip()
    )

    body = f"""
<rect x="0.5" y="0.5" width="423" height="177" rx="9" fill="#14110d" stroke="#4f3e29" stroke-width="1"/>
<g clip-path="url(#ibnClip)">
  <rect x="0.5" y="0.5" width="423" height="27" fill="#1e1913"/>
  <line x1="0.5" y1="27.5" x2="423.5" y2="27.5" stroke="#3f3222" stroke-width="1"/>
  <rect x="0.5" y="27.5" width="423" height="150" fill="url(#ibnScan)"/>
  <rect x="1" y="1" width="422" height="176" rx="8" fill="none" stroke="rgba(255,159,28,0.08)" stroke-width="8"/>
  <rect class="ibn-sweep" x="0.5" y="27.5" width="423" height="26" fill="url(#ibnBeamGrad)"/>
</g>
<text x="12" y="18.5" fill="#ffe09e" font-family="'Courier New',ui-monospace,monospace" font-size="10" font-weight="700" letter-spacing="0.9">IBN-5100 // SERN DECRYPTOR</text>
{_led(362, 14, MINT, "led-mint", 2.4)}
<text x="411" y="18.5" fill="#a99e8e" font-family="'Courier New',ui-monospace,monospace" font-size="10" font-weight="700" text-anchor="end">BYPASS</text>

<text x="14" y="50" xml:space="preserve" aria-label="$ whoami  // LabMem #004" font-family="'Courier New',ui-monospace,Consolas,monospace" font-size="11.4" fill="#e8dcc8"><tspan fill="#ff9f1c" font-weight="700">$ whoami</tspan><tspan fill="#8c7f6e">  // LabMem #004</tspan></text>
<text x="14" y="70.5" xml:space="preserve" aria-label="{_attr(f'> {username} · AI Full-Stack')}" font-family="'Courier New',ui-monospace,Consolas,monospace" font-size="11.4" fill="#e8dcc8">> <tspan fill="#ffe09e" font-weight="700">{safe_user}</tspan> · AI Full-Stack</text>
<text x="14" y="92" xml:space="preserve" aria-label="$ cat lab.log" font-family="'Courier New',ui-monospace,Consolas,monospace" font-size="11.4" fill="#e8dcc8"><tspan fill="#ff9f1c" font-weight="700">$ cat</tspan> lab.log</text>
<text x="14" y="112.5" xml:space="preserve" aria-label="> Building tools &amp; AI toys." font-family="'Courier New',ui-monospace,Consolas,monospace" font-size="11.0" fill="#d6cab8">> Building tools &amp; AI toys.</text>
<text x="14" y="132" xml:space="preserve" aria-label="> Local-first · Retro sci-fi." font-family="'Courier New',ui-monospace,Consolas,monospace" font-size="11.0" fill="#a99e8e">> Local-first · Retro sci-fi.</text>
<text x="14" y="156" xml:space="preserve" aria-label="// Choice of Steins Gate." font-family="'Courier New',ui-monospace,Consolas,monospace" font-size="10.8" fill="#8c7f6e">// Choice of Steins Gate.</text>

<rect x="328" y="76" width="81" height="72" rx="6" fill="#1a1611" stroke="#453624" stroke-width="1" stroke-dasharray="3 3"/>
<g class="pw-bob" shape-rendering="crispEdges">{phonewave_pixels}{_led(384, 106, MINT, "led-mint", 1.8)}</g>
<text x="368.5" y="140" fill="#ffae34" font-family="'Courier New',ui-monospace,monospace" font-size="8.2" text-anchor="middle">PHONEWAVE</text>

<rect x="436.5" y="0.5" width="423" height="177" rx="9" fill="#1b1916" stroke="rgba(255,224,158,0.20)" stroke-width="1"/>
<text x="449.5" y="22" fill="#ff9f1c" font-family="'Courier New',ui-monospace,monospace" font-size="10.5" font-weight="700" letter-spacing="1">TECH ARSENAL &amp; LAB INVENTORY</text>
{_led(780, 18, MINT, "led-mint", 2.3)}
<text x="846.5" y="22" fill="#ffe09e" font-family="'Courier New',ui-monospace,monospace" font-size="10" font-weight="700" text-anchor="end">AUTO-SYNC</text>
{''.join(segment_markup)}
<line x1="449.5" y1="97" x2="846.5" y2="97" stroke="rgba(255,224,158,0.20)" stroke-width="1" stroke-dasharray="3 4"/>
{''.join(badge_markup)}
""".strip()

    return _wrap_svg(
        860,
        178,
        body,
        defs=defs,
        style=style,
        label="Steins Gate IBN-5100 and Tech Arsenal",
    )


def build_gadgets_header_svg() -> str:
    body = """
<rect x="0.5" y="0.5" width="859" height="35" rx="8" fill="#1b1916" stroke="rgba(255,224,158,0.20)" stroke-width="1"/>
<text x="14" y="22.5" fill="#ff9f1c" font-family="'Courier New',ui-monospace,monospace" font-size="10.5" font-weight="700" letter-spacing="1">⏳ ATTRACTOR FIELD // 未来道具清单 (FUTURE GADGETS)</text>
<text x="846" y="22.5" fill="#a99e8e" font-family="'Courier New',ui-monospace,monospace" font-size="10" text-anchor="end">4 ACTIVE WORLDLINES</text>
""".strip()
    return _wrap_svg(
        860,
        36,
        body,
        label="Future Gadgets Header",
    )


def build_card_svg(view: dict) -> str:
    style = """
.led-amber { animation: ledPulse 2.5s ease-in-out infinite 0.5s; }
@keyframes ledPulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }
.wave-pulse { stroke-dasharray: 120; stroke-dashoffset: 120; animation: wFlow 3.5s linear infinite; }
@keyframes wFlow { 0% { stroke-dashoffset: 120; } 60% { stroke-dashoffset: 0; } 100% { stroke-dashoffset: -120; } }
""".strip()

    defs = """
<clipPath id="cardClip"><rect x="0" y="0" width="424" height="146" rx="7"/></clipPath>
<filter id="ledGlow" x="-150%" y="-150%" width="400%" height="400%">
  <feGaussianBlur stdDeviation="1.8" result="blur"/>
  <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
""".strip()

    name = _text(view["name"])
    label = f"未来道具 {view['slot']} 号机"
    label_x = min(
        220.0,
        estimate_text_width(view["name"], 13.5, mono=False, bold=True),
    ) + 21.0
    desc1 = _text(view["description"][0] if view["description"] else "")
    desc2 = _text(view["description"][1] if len(view["description"]) > 1 else "")
    tech = _text(view["tech"])
    stars = safe_int(view["stars"], 0)

    body = f"""
<rect x="0" y="0" width="424" height="146" rx="7" fill="#14120f"/>
<rect x="0.5" y="0.5" width="423" height="145" rx="7" fill="none" stroke="#383024" stroke-width="1"/>
<rect x="0" y="0" width="3" height="146" fill="#ff9f1c" clip-path="url(#cardClip)"/>

<rect x="14" y="12" width="64" height="18" rx="3" fill="#231a11" stroke="#594126" stroke-width="1"/>
<text x="46" y="25" fill="#ffae34" font-family="'Courier New',ui-monospace,monospace" font-size="10" font-weight="700" text-anchor="middle">{_text(view['worldline'])}</text>
<text x="393" y="25" fill="#ffe09e" font-family="'Courier New',ui-monospace,monospace" font-size="11" font-weight="700" text-anchor="end">★ {stars}</text>
{_led(401, 21, AMBER, "led-amber", 2.4)}

<text x="14" y="55" fill="#fff6e5" font-family="'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif" font-size="13.5" font-weight="700">{name}</text>
<text x="{label_x:.1f}" y="54.5" fill="#a99e8e" font-family="'Courier New',ui-monospace,monospace" font-size="10" font-weight="600">{label}</text>

<text x="14" y="77" fill="#a99e8e" font-family="'PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif" font-size="11.4">{desc1}</text>
<text x="14" y="93" fill="#a99e8e" font-family="'PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif" font-size="11.4">{desc2}</text>

<line x1="14" y1="107" x2="410" y2="107" stroke="rgba(255,224,158,0.16)" stroke-width="1" stroke-dasharray="3 4"/>
<text x="14" y="128" fill="#a99e8e" font-family="'Courier New',ui-monospace,monospace" font-size="10">{tech}</text>
<g transform="translate(296 113)">
  <path d="{view['wave']}" fill="none" stroke="#ff9f1c" stroke-opacity="0.24" stroke-width="1.5"/>
  <path class="wave-pulse" d="{view['wave']}" fill="none" stroke="#ff9f1c" stroke-width="1.8" style="animation-delay:{view['wave_delay']};"/>
</g>
""".strip()

    return _wrap_svg(
        424,
        146,
        body,
        defs=defs,
        style=style,
        label=f"{view['name']} — {label}",
    )


def build_telemetry_svg(metrics: dict) -> str:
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

    plot_x0 = 437.0
    plot_span = 398.0
    cum_points = [
        (
            plot_x0 + i * (plot_span / 29.0),
            74.0 - (value / max_cum) * 33.0,
        )
        for i, value in enumerate(cumulative)
    ]
    day_points = [
        (
            plot_x0 + i * (plot_span / 29.0),
            77.0 - (value / max_day) * 23.0,
        )
        for i, value in enumerate(last30)
    ]
    cum_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in cum_points)
    day_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in day_points)
    cum_end_x, cum_end_y = cum_points[-1]
    day_end_x, day_end_y = day_points[-1]

    style = """
.nx-breath { animation: nxBreath 4.2s ease-in-out infinite; }
@keyframes nxBreath { 0%, 100% { opacity: 0.96; } 50% { opacity: 0.82; } }
.osc-sweep { animation: oscScan 4.4s linear infinite; }
@keyframes oscScan { 0% { transform: translateX(-40px); } 100% { transform: translateX(390px); } }
""".strip()

    defs = """
<filter id="nixieGlow" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="2.2" result="blur"/>
  <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<linearGradient id="glassReflect" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
  <stop offset="50%" stop-color="#ffffff" stop-opacity="0.06"/>
  <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
</linearGradient>
<linearGradient id="oscSweepGrad" x1="0%" y1="0%" x2="100%" y2="0%">
  <stop offset="0%" stop-color="#ff9f1c" stop-opacity="0"/>
  <stop offset="50%" stop-color="#ff9f1c" stop-opacity="0.12"/>
  <stop offset="75%" stop-color="#ffe09e" stop-opacity="0.18"/>
  <stop offset="100%" stop-color="#ffe09e" stop-opacity="0"/>
</linearGradient>
<clipPath id="oscClip"><rect x="426" y="12" width="420" height="70" rx="7"/></clipPath>
""".strip()

    tube_values = [
        ("CONTRIBUTIONS", str(total_contrib)),
        ("STARS", str(pub_stars)),
        ("BEST STREAK", f"{best_streak}d"),
    ]
    tubes: list[str] = []
    for index, (label, value) in enumerate(tube_values):
        tx = 14 + index * 136
        cx = tx + 64
        tubes.append(
            f'<rect x="{tx}" y="12" width="128" height="70" rx="7" fill="#120f0c" stroke="#5f4628" stroke-width="1.5"/>'
            f'<rect x="{tx + 12}" y="14" width="20" height="66" rx="3" fill="url(#glassReflect)"/>'
            f'<text x="{cx}" y="30" fill="#a39788" font-family="\'Courier New\',ui-monospace,monospace" font-size="8.8" letter-spacing="0.8" text-anchor="middle">{label}</text>'
            f'<text class="nx-breath" x="{cx}" y="62" fill="#ffae34" filter="url(#nixieGlow)" '
            f'font-family="\'Courier New\',ui-monospace,monospace" font-size="19" font-weight="700" text-anchor="middle">{_text(value)}</text>'
        )

    body = f"""
<rect x="0.5" y="0.5" width="859" height="93" rx="9" fill="#1b1916" stroke="rgba(255,224,158,0.20)" stroke-width="1"/>
{''.join(tubes)}

<rect x="426" y="12" width="420" height="70" rx="7" fill="#14120f" stroke="#3c3326" stroke-width="1"/>
<g clip-path="url(#oscClip)">
  <line x1="435" y1="48" x2="837" y2="48" stroke="#ffffff" stroke-opacity="0.08" stroke-width="1" stroke-dasharray="3 4"/>
  <line x1="435" y1="64" x2="837" y2="64" stroke="#ffffff" stroke-opacity="0.08" stroke-width="1" stroke-dasharray="3 4"/>
  <rect class="osc-sweep" x="426" y="12" width="36" height="70" fill="url(#oscSweepGrad)"/>
  <polyline points="{cum_poly}" fill="none" stroke="#ffe09e" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>
  <polyline points="{day_poly}" fill="none" stroke="#ff9f1c" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round" opacity="0.92"/>
  <circle cx="{cum_end_x:.1f}" cy="{cum_end_y:.1f}" r="3" fill="#ffe09e"/>
  <circle cx="{day_end_x:.1f}" cy="{day_end_y:.1f}" r="2.6" fill="#ff9f1c"/>
  <text x="435" y="24.5" fill="#9c9284" font-family="'Courier New',ui-monospace,monospace" font-size="9.2">PHONEWAVE (TEMP) // 30D REAL WAVEFORM</text>
  <text x="786" y="24.5" fill="#ffe09e" font-family="'Courier New',ui-monospace,monospace" font-size="9.2" font-weight="700" text-anchor="end">━ CUM</text>
  <text x="837" y="24.5" fill="#ff9f1c" font-family="'Courier New',ui-monospace,monospace" font-size="9.2" font-weight="700" text-anchor="end">━ DAILY</text>
</g>
""".strip()

    return _wrap_svg(
        860,
        94,
        body,
        defs=defs,
        style=style,
        label="Steins Gate Telemetry",
    )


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


def build_snake_svg(user: dict, metrics: dict) -> str:
    grid = snake_grid_from_user(user)
    plan = build_snake_plan(grid)
    normalized = plan["grid"]
    num_cols = plan["num_cols"]
    targets = plan["targets"]
    eaten_t = plan["eaten_t"]
    full_path = plan["full_path"]
    max_t = plan["max_t"]
    total_t = plan["total_t"]
    delay_s = plan["delay_s"]

    cell = 15
    size = 11
    ox = (860 - num_cols * cell) // 2
    oy = 37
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
                    f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2" fill="{LEVEL_COLORS[0]}"/>'
                )
            else:
                t_eat = eaten_t[(c, r)]
                p_eat = (t_eat / total_t) * 100.0
                cls = f"ec-{c}-{r}"
                col_hex = LEVEL_COLORS[level]
                snake_css.append(
                    f".{cls}{{fill:{col_hex};animation:eat-{c}-{r} {SNAKE_DURATION:.1f}s linear {delay_s:.2f}s infinite;}}"
                    f"@keyframes eat-{c}-{r}{{0%,{max(0.0, p_eat - 0.12):.3f}%{{fill:{col_hex};}}"
                    f"{p_eat:.3f}%,95.5%{{fill:#221e19;}}100%{{fill:{col_hex};}}}}"
                )
                grid_elems.append(
                    f'<rect class="{cls}" x="{x}" y="{y}" width="{size}" height="{size}" rx="2" fill="{col_hex}"/>'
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
                f'<rect x="0" y="0" width="{seg_sz}" height="{seg_sz}" rx="3" fill="{seg_col}"/>'
                f'<rect x="2.7" y="2.7" width="6" height="6" rx="1.5" fill="#e6fff7" opacity="0.55"/>'
                f"</g>"
            )
        else:
            snake_elems.append(
                f'<rect class="snk-{seg_i}" x="0" y="0" width="{seg_sz}" height="{seg_sz}" rx="2.5" fill="{seg_col}"/>'
            )
    snake_elems.reverse()

    style = """
.snake-title { font-family: 'Courier New', ui-monospace, monospace; }
""".strip() + "\n" + "\n".join(snake_css)

    defs = f"""
<clipPath id="snk-clip">
  <rect x="{ox - 4}" y="{oy - 4}" width="{board_w + 8}" height="{board_h + 8}" rx="4"/>
</clipPath>
""".strip()

    legend_squares = "".join(
        f'<rect x="{757 + i * 13}" y="158" width="9" height="9" rx="2" fill="{color}"/>'
        for i, color in enumerate(LEVEL_COLORS)
    )

    body = f"""
<rect x="0.5" y="0.5" width="859" height="175" rx="9" fill="#1b1916" stroke="rgba(255,224,158,0.20)" stroke-width="1"/>
<text x="14" y="22" fill="#ff9f1c" font-family="'Courier New',ui-monospace,monospace" font-size="10.5" font-weight="700" letter-spacing="1">🐍 WORLDLINE CONTRIBUTION SNAKE // 真实提交日历 (52W × 7D)</text>
<text x="846" y="22" fill="#a99e8e" font-family="'Courier New',ui-monospace,monospace" font-size="10" text-anchor="end">AUTO-EAT · {len(targets)} ACTIVE DAYS</text>

<rect x="12" y="31" width="836" height="118" rx="6" fill="#14120f"/>
{''.join(grid_elems)}
<g clip-path="url(#snk-clip)">
  {''.join(snake_elems)}
</g>

<text x="14" y="167" fill="#a99e8e" font-family="'Courier New',ui-monospace,monospace" font-size="9.6">{metrics['total_contributions']} contributions in the last year · 吃掉亮色提交块后自动复位循环</text>
<text x="752" y="167" fill="#a99e8e" font-family="'Courier New',ui-monospace,monospace" font-size="9.6" text-anchor="end">Less</text>
{legend_squares}
<text x="823" y="167" fill="#a99e8e" font-family="'Courier New',ui-monospace,monospace" font-size="9.6">More</text>
""".strip()

    return _wrap_svg(
        860,
        176,
        body,
        defs=defs,
        style=style,
        label="Steins Gate Contribution Snake",
    )


def build_dmail_svg() -> str:
    style = """
.dmail-ring { transform-box: fill-box; transform-origin: center; animation: dmailPing 1.9s ease-out infinite; }
@keyframes dmailPing { 0% { transform: scale(1); opacity: 0.75; } 100% { transform: scale(3.2); opacity: 0; } }
""".strip()

    defs = """
<filter id="dmailGlow" x="-150%" y="-150%" width="400%" height="400%">
  <feGaussianBlur stdDeviation="2" result="blur"/>
  <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
""".strip()

    body = """
<rect x="0.5" y="0.5" width="195" height="35" rx="6" fill="rgba(255,159,28,0.14)" stroke="rgba(255,159,28,0.44)" stroke-width="1"/>
<circle class="dmail-ring" cx="45" cy="18" r="3.5" fill="none" stroke="#ff9f1c" stroke-width="1.4"/>
<circle cx="45" cy="18" r="3.5" fill="#ff9f1c" filter="url(#dmailGlow)"/>
<text x="57" y="22.5" fill="#ffe09e" font-family="'Courier New',ui-monospace,monospace" font-size="12.5" font-weight="700" letter-spacing="0.3">Send a D-Mail</text>
""".strip()

    return _wrap_svg(
        196,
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
) -> dict[str, Path]:
    public_repos = public_repos_from_user(user)
    metrics = build_metrics(user, public_repos)
    language_slots = build_language_slots(public_repos)
    card_views = select_card_views(public_repos, username)

    assets = {
        "hero.svg": build_hero_svg(user, username, metrics, portrait_bytes),
        "middle.svg": build_middle_svg(username, language_slots),
        "gadgets-header.svg": build_gadgets_header_svg(),
        "card-1.svg": build_card_svg(card_views[0]),
        "card-2.svg": build_card_svg(card_views[1]),
        "card-3.svg": build_card_svg(card_views[2]),
        "card-4.svg": build_card_svg(card_views[3]),
        "telemetry.svg": build_telemetry_svg(metrics),
        "snake.svg": build_snake_svg(user, metrics),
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
        help="PNG portrait embedded in hero.svg (default: src/assets/kurisu_amadeus_256.png).",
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

        portrait_path = _resolve_portrait_path(args.portrait)
        portrait_bytes = portrait_path.read_bytes()
        written = generate_assets(
            user,
            args.username,
            portrait_bytes,
            Path(args.output_dir),
        )
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Generated {len(written)} SVG assets in {args.output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
