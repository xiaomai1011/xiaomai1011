import base64
import contextlib
import copy
import datetime
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import generate_profile as gp


SVG_NS = "http://www.w3.org/2000/svg"
FORBIDDEN_STEINS = "Steins" + ";Gate"
CORRECT_STEINS = "Steins Gate"

EXPECTED_VIEWBOXES = {
    "top.svg": "0 0 860 448",
    "tokens.svg": "0 0 860 156",
    "gadgets-header.svg": "0 0 860 36",
    "card-1.svg": "0 0 422 138",
    "card-2.svg": "0 0 422 138",
    "card-3.svg": "0 0 422 138",
    "card-4.svg": "0 0 422 138",
    "bottom.svg": "0 0 860 286",
    "dmail-btn.svg": "0 0 184 36",
}

CAMPUS_TERMS = (
    "校园",
    "学院",
    "大学",
    "宿舍",
    "教务",
    "学习通",
    "雨课堂",
    "MOOC",
    "Canvas",
)


def make_repo(
    name,
    stars,
    primary,
    languages,
    updated,
    *,
    private=False,
    fork=False,
    archived=False,
    description=None,
    owner="xiaomai1011",
):
    return {
        "name": name,
        "nameWithOwner": f"{owner}/{name}",
        "description": description if description is not None else f"{name} public project",
        "isPrivate": private,
        "isFork": fork,
        "isArchived": archived,
        "stargazerCount": stars,
        "forkCount": 0,
        "updatedAt": updated,
        "url": f"https://github.com/{owner}/{name}",
        "primaryLanguage": {"name": primary, "color": "#ffffff"},
        "languages": {
            "edges": [
                {"size": size, "node": {"name": lang}}
                for lang, size in languages
            ]
        },
    }


def make_realish_weeks():
    active = {
        (33, 0): 1,
        (36, 4): 11,
        (36, 6): 1,
        (39, 3): 3,
        (39, 4): 9,
        (39, 5): 12,
        (39, 6): 7,
        (40, 0): 5,
        (40, 1): 4,
        (40, 5): 1,
        (41, 2): 7,
        (41, 4): 12,
        (42, 2): 1,
        (42, 4): 3,
        (44, 4): 1,
        (45, 3): 2,
        (45, 4): 1,
        (45, 5): 3,
        (46, 1): 1,
        (48, 4): 11,
        (48, 6): 3,
        (49, 0): 3,
        (50, 4): 1,
        (51, 1): 2,
    }
    weeks = []
    for week_index in range(53):
        day_count = 3 if week_index == 52 else 7
        days = []
        for day_index in range(day_count):
            days.append(
                {
                    "date": f"2026-{week_index // 4 + 1:02d}-{day_index + 1:02d}",
                    "contributionCount": active.get((week_index, day_index), 0),
                }
            )
        weeks.append({"contributionDays": days})
    return weeks


def make_payload():
    repos = [
        make_repo(
            "GZIST-DormSignin-Baiyun",
            8,
            "Go",
            [("Go", 1100)],
            "2026-12-21T13:52:15Z",
            description="[已失效 / 停止维护] 广州理工学院白云校区宿舍签到客户端",
        ),
        make_repo(
            "StudyNext",
            3,
            "TypeScript",
            [
                ("TypeScript", 6809),
                ("CSS", 834),
                ("Go", 82),
                ("JavaScript", 53),
                ("Python", 12),
            ],
            "2026-12-21T04:37:48Z",
        ),
        make_repo(
            "GZIST-NetKeeper",
            12,
            "Go",
            [("Go", 289), ("HTML", 5), ("Batchfile", 2)],
            "2026-12-12T13:35:26Z",
        ),
        make_repo(
            "VibeDeck",
            1,
            "Go",
            [
                ("Go", 805),
                ("TypeScript", 430),
                ("JavaScript", 130),
                ("CSS", 122),
                ("PowerShell", 104),
            ],
            "2026-12-03T08:01:55Z",
        ),
        make_repo(
            "GZIST-Hotspot",
            4,
            "Go",
            [("Go", 88), ("PowerShell", 7)],
            "2026-10-14T06:03:10Z",
        ),
    ]
    weeks = make_realish_weeks()
    total_contributions = sum(
        day["contributionCount"]
        for week in weeks
        for day in week["contributionDays"]
    )
    return {
        "data": {
            "user": {
                "login": "xiaomai1011",
                "name": "xiaomai1011",
                "bio": "'El Psy Congroo",
                "followers": {"totalCount": 6},
                "repositories": {
                    "totalCount": len(repos),
                    "nodes": repos,
                },
                "contributionsCollection": {
                    "contributionCalendar": {
                        "totalContributions": total_contributions,
                        "weeks": weeks,
                    }
                },
            }
        }
    }


def generate_to_dir(payload, out_dir, username="xiaomai1011"):
    user = gp.extract_user(payload)
    portrait = (ROOT / "src/assets/kurisu_amadeus_256.png").read_bytes()
    return gp.generate_assets(user, username, portrait, Path(out_dir))


def generate_svgs(payload):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "assets"
        generate_to_dir(payload, out)
        return {
            path.name: path.read_text(encoding="utf-8")
            for path in sorted(out.glob("*.svg"))
        }


def make_tokens_payload():
    end_date = datetime.date(2027, 1, 2)
    contributions = []
    for offset in range(29, -1, -1):
        day = end_date - datetime.timedelta(days=offset)
        tokens = 0 if offset == 9 else (30 - offset) * 1_000_000
        contributions.append(
            {
                "date": day.isoformat(),
                "totals": {
                    "tokens": tokens,
                    "cost": round(tokens / 1e6 * 0.4, 4),
                },
            }
        )
    contributions[-1]["totals"] = {"tokens": 63_421_559, "cost": 20.7904}
    return {
        "user": {"username": "xiaomai1011", "rank": 482},
        "stats": {
            "totalTokens": 19_524_655_565,
            "totalCost": 3908.3202,
            "activeDays": 109,
            "sessionCount": 4776,
        },
        "dateRange": {"start": "2026-08-23", "end": "2027-01-02"},
        "contributions": contributions,
    }


def top_stats(svg_text):
    match = re.search(
        r'aria-label="(\d+) Repos · (\d+) Stars · (\d+) Followers"',
        svg_text,
    )
    if not match:
        raise AssertionError("Top stats aria-label not found")
    return tuple(match.group(index) for index in (1, 2, 3))


def bottom_stat(svg_text, label):
    root = ET.fromstring(svg_text)
    for element in root.iter():
        if local_name(element.tag) != "g":
            continue
        if element.attrib.get("aria-label") != label:
            continue
        for child in element:
            if (
                local_name(child.tag) == "text"
                and "nx-breath" in child.attrib.get("class", "")
            ):
                return "".join(child.itertext()).strip()
    raise AssertionError(f"{label} stat not found in bottom SVG")


def local_name(tag):
    return tag.rsplit("}", 1)[-1]


class ProfileGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp_path = Path(cls._tmp.name)
        cls.json_path = cls.tmp_path / "profile.json"
        cls.assets_dir = cls.tmp_path / "assets"
        cls.payload = make_payload()
        cls.json_path.write_text(
            json.dumps(cls.payload, ensure_ascii=False),
            encoding="utf-8",
        )
        env = os.environ.copy()
        env.pop("PROFILE_TOKEN", None)
        env.pop("GITHUB_TOKEN", None)
        cls.proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "generate_profile.py"),
                "--input-json",
                str(cls.json_path),
                "--output-dir",
                str(cls.assets_dir),
            ],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        cls.svg_texts = {}
        if cls.assets_dir.exists():
            cls.svg_texts = {
                path.name: path.read_text(encoding="utf-8")
                for path in sorted(cls.assets_dir.glob("*.svg"))
            }

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_offline_cli_generates_all_svgs_and_parses(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)
        self.assertEqual(set(self.svg_texts), set(EXPECTED_VIEWBOXES))
        self.assertEqual(len(self.svg_texts), 9)
        for name, view_box in EXPECTED_VIEWBOXES.items():
            text = self.svg_texts[name]
            root = ET.fromstring(text)
            self.assertEqual(root.tag, f"{{{SVG_NS}}}svg")
            self.assertEqual(root.attrib.get("viewBox"), view_box)

    def test_svg_security_constraints(self):
        for name, text in self.svg_texts.items():
            root = ET.fromstring(text)
            tags = {local_name(element.tag) for element in root.iter()}
            self.assertNotIn("foreignObject", tags, name)
            self.assertNotIn("script", tags, name)
            self.assertNotIn("<script", text.lower(), name)
            self.assertNotIn("<foreignobject", text.lower(), name)
            urls = set(re.findall(r"https?://[^\s\"'<>)]+", text))
            self.assertTrue(
                urls.issubset({SVG_NS}),
                f"{name} has external URLs: {sorted(urls - {SVG_NS})}",
            )
            self.assertNotIn("@import", text)
            self.assertNotIn("url(http", text)

    def test_steins_copy_contract(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        outputs = {"README.md": readme, **self.svg_texts}
        for name, text in outputs.items():
            self.assertEqual(text.count(FORBIDDEN_STEINS), 0, name)
            self.assertNotIn("Aporis", text, name)
            self.assertNotIn("PRIVATE WIP", text, name)
            for term in CAMPUS_TERMS:
                self.assertNotIn(term, text, f"{name} contains {term}")
        self.assertIn(CORRECT_STEINS, readme)
        self.assertIn("STEINS GATE", self.svg_texts["top.svg"])
        self.assertIn("Choice of Steins Gate.", self.svg_texts["top.svg"])

    def test_top_svg_visual_contract(self):
        top = self.svg_texts["top.svg"]
        root = ET.fromstring(top)

        images = [
            element for element in root.iter() if local_name(element.tag) == "image"
        ]
        self.assertEqual(len(images), 1)
        href = images[0].attrib.get("href", "")
        self.assertTrue(href.startswith("data:image/png;base64,"))
        raw_png = base64.b64decode(href.split(",", 1)[1])
        self.assertTrue(raw_png.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(images[0].attrib.get("width"), "204")
        self.assertEqual(images[0].attrib.get("height"), "204")
        self.assertNotIn("pixelated", top.lower())
        self.assertIn("image-rendering:auto", top)

        for required in [
            "AMADEUS",
            "99.8%",
            "信号正常。欢迎来到 xiaomai1011 的实验室……",
            "别随便叫我助手！",
            "信号は正常よ。……助手って呼ぶな！",
            "FUTURE GADGET LAB // LABMEM #004",
            "STEINS GATE",
            "1.048596",
            "0.571024",
            "IBN-5100 // LAB LOG",
            "BYPASS",
            "$ cat",
            "lab.log",
            "&gt; Building tools &amp; AI toys.",
            "&gt; Local-first · Retro sci-fi.",
            "// Choice of Steins Gate.",
            "PHONEWAVE",
            "TECH ARSENAL",
            "AUTO-SYNC",
            ">METAL UPA</text>",
            ">BANANA</text>",
            ">LABMEM</text>",
            ">DR PEPPER</text>",
            "AI Full-Stack Developer · Building local-first tools &amp; playful experiments.",
            "> EL PSY CONGROO.",
            'aria-label="5 Repos · 28 Stars · 6 Followers"',
            "crtSweep 5.5s",
            "kFloat 3.8s",
            "rsA 8.5s",
            "rsB 8.5s",
            "pwBob 2.8s",
            "barBreathe",
            "iconGlint",
            "iconWiggle",
            'width="22" height="22"',
            'fill-opacity="0.065"',
            'opacity="0.24"',
            'opacity="0.04"',
            'shape-rendering="crispEdges"',
            'fill="url(#barA)"',
            'fill="url(#barB)"',
            'fill="url(#barC)"',
            ">66%</text>",
            ">22%</text>",
            ">12%</text>",
        ]:
            self.assertIn(required, top)

        tubes = [
            element
            for element in root.iter()
            if local_name(element.tag) == "rect"
            and element.attrib.get("width") == "56"
            and element.attrib.get("height") == "70"
            and element.attrib.get("rx") == "12"
        ]
        self.assertEqual(len(tubes), 8)

        steiner_groups = {}
        for element in root.iter():
            cls = element.attrib.get("class")
            if cls in {"rs-a", "rs-b"}:
                steiner_groups[cls] = element
        self.assertEqual(set(steiner_groups), {"rs-a", "rs-b"})
        for cls, expected_digits in [("rs-a", "1048596"), ("rs-b", "0571024")]:
            texts = [
                "".join(child.itertext()).strip()
                for child in steiner_groups[cls]
                if local_name(child.tag) == "text"
            ]
            circles = [
                child
                for child in steiner_groups[cls]
                if local_name(child.tag) == "circle"
            ]
            self.assertEqual("".join(texts), expected_digits)
            self.assertEqual(len(circles), 1)

        pixel_groups = [
            element
            for element in root.iter()
            if local_name(element.tag) == "g"
            and element.attrib.get("shape-rendering") == "crispEdges"
        ]
        self.assertEqual(len(pixel_groups), 5)

        self.assertIn(
            'x="322" y="346" width="76" height="70" rx="10"', top
        )
        self.assertIn('fill="url(#barA)"', top)
        self.assertIn('fill="url(#barB)"', top)
        self.assertIn('fill="url(#barC)"', top)

        self.assertNotIn("FUTURE GADGETS", top)
        self.assertNotIn("4 ACTIVE WORLDLINES", top)
        self.assertNotIn('y="446"', top)

    def test_gadgets_header_visual_contract(self):
        header = self.svg_texts["gadgets-header.svg"]
        root = ET.fromstring(header)
        self.assertEqual(
            header.count("<rect"),
            1,
            "header should draw a single hairline and no outer frame",
        )
        self.assertIn('x="24" y="8" width="812" height="1"', header)
        self.assertIn("FUTURE GADGETS // SELECTED WORKS", header)
        self.assertIn("4 ACTIVE WORLDLINES", header)
        self.assertIn('x="24" y="30"', header)
        self.assertIn('x="836" y="30"', header)
        texts = [
            "".join(element.itertext()).strip()
            for element in root.iter()
            if local_name(element.tag) == "text"
        ]
        self.assertEqual(len(texts), 2)

    def test_cards_unified_palette_and_data(self):
        expected = [
            (
                "card-1.svg",
                "StudyNext",
                "1.048596",
                "#01",
                "3",
                "nerv-base",
                "TypeScript · Go",
            ),
            (
                "card-2.svg",
                "GZIST-NetKeeper",
                "0.571024",
                "#02",
                "12",
                "Popular",
                "Go",
            ),
            (
                "card-3.svg",
                "VibeDeck",
                "1.130205",
                "#03",
                "1",
                "nerv-base",
                "Go · TypeScript",
            ),
            (
                "card-4.svg",
                "GZIST-Hotspot",
                "0.409420",
                "#04",
                "4",
                None,
                "Go · PowerShell",
            ),
        ]
        for filename, repo_name, worldline, slot, stars, subtitle, tech in expected:
            text = self.svg_texts[filename]
            root = ET.fromstring(text)
            self.assertIn(f">{repo_name}</text>", text)
            self.assertIn(f">{worldline} · {slot}</text>", text)
            self.assertIn(f">★ {stars}</text>", text)
            self.assertIn(f">{tech}</text>", text)
            self.assertIn("#211d17", text)
            self.assertIn("#14120f", text)
            self.assertIn('fill="url(#cardBg)"', text)
            self.assertIn('stroke="rgba(255,224,158,0.12)"', text)
            self.assertIn('fill="url(#topHi)"', text)
            self.assertIn('stop-color="#ffe8b9" stop-opacity="0.28"', text)
            self.assertIn('rx="11"', text)
            self.assertIn("wave-pulse", text)
            self.assertIn('stroke="#ffae34"', text)
            self.assertNotIn('stroke-dasharray="3 4"', text)
            if subtitle:
                self.assertIn(f">{subtitle}</text>", text)
            else:
                self.assertNotIn(">nerv-base</text>", text)
                self.assertNotIn(">Popular</text>", text)

            old_left_bars = [
                element
                for element in root.iter()
                if local_name(element.tag) == "rect"
                and element.attrib.get("fill") == "#ff9f1c"
                and element.attrib.get("width") == "3"
            ]
            self.assertFalse(old_left_bars, filename)
            self.assertNotIn("未来道具", text)

    def test_bottom_visual_and_metrics_contract(self):
        bottom = self.svg_texts["bottom.svg"]
        root = ET.fromstring(bottom)

        self.assertEqual(bottom_stat(bottom, "CONTRIB"), "105")
        self.assertEqual(bottom_stat(bottom, "STARS"), "28")
        self.assertEqual(bottom_stat(bottom, "STREAK"), "6d")

        for required in [
            "30D ACTIVITY WAVEFORM",
            "━ CUM",
            "━ DAILY",
            'fill="url(#areaGrad)"',
            "oscScan 4.4s",
            "nxBreath 4.2s",
            'fill="rgba(16,14,11,0.68)"',
            'stroke="rgba(255,224,158,0.09)"',
            "#1d1a16",
            "#38d9a9",
            'id="sk-clip"',
            "95.5%",
            "100%",
            "105 contributions in the last year",
            ">Less</text>",
            ">More</text>",
            'width="22" height="22"',
            'fill-opacity="0.055"',
        ]:
            self.assertIn(required, bottom)

        polygons = [
            element for element in root.iter() if local_name(element.tag) == "polygon"
        ]
        self.assertEqual(len(polygons), 1)
        self.assertEqual(len(polygons[0].attrib["points"].split()), 32)

        polylines = [
            element for element in root.iter() if local_name(element.tag) == "polyline"
        ]
        self.assertEqual(len(polylines), 2)
        for line in polylines:
            self.assertEqual(len(line.attrib["points"].split()), 30)
        self.assertIn('stroke="#ffe09e"', bottom)
        self.assertIn('stroke="#ff9f1c"', bottom)

        cells = [
            element
            for element in root.iter()
            if local_name(element.tag) == "rect"
            and element.attrib.get("width") == "10.8"
            and element.attrib.get("height") == "10.8"
        ]
        self.assertEqual(len(cells), 52 * 7)
        for seg_index in range(gp.NUM_SEGS):
            self.assertIn(f"snk-{seg_index}", bottom)
        self.assertRegex(
            bottom, r"animation:sk-0 14\.0s linear -\d+\.\d{2}s infinite"
        )

        legend_squares = [
            element
            for element in root.iter()
            if local_name(element.tag) == "rect"
            and element.attrib.get("width") == "9"
            and element.attrib.get("height") == "9"
        ]
        self.assertEqual(len(legend_squares), 5)
        self.assertIn(
            'x="24" y="120" width="812" height="144" rx="11"', bottom
        )

    def test_private_repo_isolation(self):
        payload = copy.deepcopy(self.payload)
        private_repo = make_repo(
            "secret-private-repo",
            9999,
            "Cobol",
            [("Cobol", 999999)],
            "2026-12-22T12:00:00Z",
            private=True,
            description="secret-private-repo private Cobol repository",
        )
        user = payload["data"]["user"]
        user["repositories"]["nodes"].insert(0, private_repo)
        user["repositories"]["totalCount"] = len(user["repositories"]["nodes"])

        svgs = generate_svgs(payload)
        self.assertEqual(set(svgs), set(EXPECTED_VIEWBOXES))
        for name, text in svgs.items():
            self.assertNotIn("secret-private-repo", text, name)
            self.assertNotIn("Cobol", text, name)
            self.assertNotIn("9999", text, name)
            self.assertNotIn(
                "https://github.com/xiaomai1011/secret-private-repo",
                text,
                name,
            )
        self.assertEqual(top_stats(svgs["top.svg"]), ("5", "28", "6"))
        self.assertEqual(bottom_stat(svgs["bottom.svg"], "STARS"), "28")
        self.assertNotIn("10027", svgs["top.svg"])
        self.assertNotIn("Cobol", svgs["top.svg"])

    def test_transferred_org_repos_restore_cards_languages_and_totals(self):
        self.assertEqual(
            gp.EXTRA_PUBLIC_REPOS,
            (("nerv-base", "StudyNext"), ("nerv-base", "VibeDeck")),
        )
        self.assertIn("fragment RepoFields on Repository", gp.PROFILE_QUERY)
        self.assertIn(
            'extraRepo0: repository(owner: "nerv-base", name: "StudyNext")',
            gp.PROFILE_QUERY,
        )
        self.assertIn(
            'extraRepo1: repository(owner: "nerv-base", name: "VibeDeck")',
            gp.PROFILE_QUERY,
        )
        self.assertIn("...RepoFields", gp.PROFILE_QUERY)

        payload = copy.deepcopy(self.payload)
        user = payload["data"]["user"]
        user["repositories"]["nodes"] = [
            make_repo(
                "xiaomai1011",
                2,
                "Python",
                [("Python", 50)],
                "2026-12-22T10:00:00Z",
            ),
            make_repo(
                "GZIST-DormSignin-Baiyun",
                8,
                "Go",
                [("Go", 1100)],
                "2026-12-21T13:52:15Z",
                archived=True,
            ),
            make_repo(
                "GZIST-NetKeeper",
                12,
                "Go",
                [("Go", 289), ("HTML", 5), ("Batchfile", 2)],
                "2026-12-12T13:35:26Z",
            ),
            make_repo(
                "GZIST-Hotspot",
                4,
                "Go",
                [("Go", 88), ("PowerShell", 7)],
                "2026-10-14T06:03:10Z",
            ),
        ]
        user["repositories"]["totalCount"] = len(user["repositories"]["nodes"])
        payload["data"]["extraRepo0"] = make_repo(
            "StudyNext",
            3,
            "TypeScript",
            [
                ("TypeScript", 6809),
                ("CSS", 834),
                ("Go", 82),
                ("JavaScript", 53),
                ("Python", 12),
            ],
            "2026-12-21T04:37:48Z",
            owner="nerv-base",
        )
        payload["data"]["extraRepo1"] = make_repo(
            "VibeDeck",
            1,
            "Go",
            [
                ("Go", 805),
                ("TypeScript", 430),
                ("JavaScript", 130),
                ("CSS", 122),
                ("PowerShell", 104),
            ],
            "2026-12-03T08:01:55Z",
            owner="nerv-base",
        )

        snapshot = copy.deepcopy(payload)
        extracted = gp.extract_user(payload)
        self.assertEqual(payload, snapshot)
        self.assertEqual(
            {repo["name"] for repo in gp.public_repos_from_user(extracted)},
            {
                "xiaomai1011",
                "GZIST-DormSignin-Baiyun",
                "GZIST-NetKeeper",
                "GZIST-Hotspot",
                "StudyNext",
                "VibeDeck",
            },
        )

        svgs = generate_svgs(payload)
        self.assertEqual(set(svgs), set(EXPECTED_VIEWBOXES))
        for text in svgs.values():
            ET.fromstring(text)

        expected_cards = [
            ("card-1.svg", "StudyNext", 3),
            ("card-2.svg", "GZIST-NetKeeper", 12),
            ("card-3.svg", "VibeDeck", 1),
            ("card-4.svg", "GZIST-Hotspot", 4),
        ]
        for filename, repo_name, stars in expected_cards:
            self.assertIn(f">{repo_name}</text>", svgs[filename])
            self.assertIn(f"★ {stars}", svgs[filename])
        self.assertNotIn(">xiaomai1011</text>", svgs["card-1.svg"])

        top = svgs["top.svg"]
        self.assertIn(">TypeScript</text>", top)
        self.assertIn(">Go</text>", top)
        self.assertIn(">CSS / JS / PS</text>", top)
        self.assertIn("66%", top)
        self.assertIn("22%", top)
        self.assertIn("12%", top)
        self.assertEqual(top_stats(top), ("6", "30", "6"))
        self.assertEqual(bottom_stat(svgs["bottom.svg"], "STARS"), "30")

    def test_org_private_repo_isolation(self):
        payload = copy.deepcopy(self.payload)
        payload["data"]["extraRepo0"] = make_repo(
            "PrivateOrgSecret",
            9999,
            "Cobol",
            [("Cobol", 999999)],
            "2026-12-23T12:00:00Z",
            private=True,
            description="PrivateOrgSecret private Cobol repository",
            owner="nerv-base",
        )
        payload["data"]["extraRepo1"] = None

        extracted = gp.extract_user(payload)
        self.assertNotIn(
            "PrivateOrgSecret",
            {repo.get("name") for repo in gp.public_repos_from_user(extracted)},
        )

        svgs = generate_svgs(payload)
        self.assertEqual(set(svgs), set(EXPECTED_VIEWBOXES))
        for name, text in svgs.items():
            self.assertNotIn("PrivateOrgSecret", text, name)
            self.assertNotIn("Cobol", text, name)
            self.assertNotIn("9999", text, name)
            self.assertNotIn("999999", text, name)
            ET.fromstring(text)
        self.assertEqual(top_stats(svgs["top.svg"]), ("5", "28", "6"))
        self.assertEqual(bottom_stat(svgs["bottom.svg"], "STARS"), "28")
        self.assertIn(">TypeScript</text>", svgs["top.svg"])

    def test_duplicate_repo_across_user_and_extra_is_not_double_counted(self):
        payload = copy.deepcopy(self.payload)
        study_next = next(
            repo
            for repo in payload["data"]["user"]["repositories"]["nodes"]
            if repo["name"] == "StudyNext"
        )
        duplicate = copy.deepcopy(study_next)
        duplicate["nameWithOwner"] = "nerv-base/StudyNext"
        duplicate["url"] = "https://github.com/nerv-base/StudyNext"
        payload["data"]["extraRepo0"] = duplicate
        payload["data"]["extraRepo1"] = None

        snapshot = copy.deepcopy(payload)
        extracted = gp.extract_user(payload)
        self.assertEqual(payload, snapshot)
        repos = gp.public_repos_from_user(extracted)
        self.assertEqual(len(repos), 5)
        self.assertEqual(
            sum(size for repo in repos for _, size in gp.repo_languages(repo)),
            10872,
        )
        self.assertEqual(sum(repo["stargazerCount"] for repo in repos), 28)

        svgs = generate_svgs(payload)
        self.assertEqual(top_stats(svgs["top.svg"]), ("5", "28", "6"))
        self.assertEqual(bottom_stat(svgs["bottom.svg"], "STARS"), "28")
        top = svgs["top.svg"]
        self.assertIn(">TypeScript</text>", top)
        self.assertIn("66%", top)
        self.assertIn("22%", top)
        self.assertIn("12%", top)

    def test_missing_extra_repo_is_ignored_gracefully(self):
        payload = copy.deepcopy(self.payload)
        user = payload["data"]["user"]
        user["repositories"]["nodes"] = [
            repo
            for repo in user["repositories"]["nodes"]
            if repo["name"] != "StudyNext"
        ]
        user["repositories"]["totalCount"] = len(user["repositories"]["nodes"])
        payload["data"]["extraRepo0"] = None
        payload["data"]["extraRepo1"] = None

        extracted = gp.extract_user(payload)
        self.assertNotIn(
            "StudyNext",
            {repo["name"] for repo in gp.public_repos_from_user(extracted)},
        )

        svgs = generate_svgs(payload)
        self.assertEqual(set(svgs), set(EXPECTED_VIEWBOXES))
        for text in svgs.values():
            ET.fromstring(text)
        self.assertEqual(top_stats(svgs["top.svg"]), ("4", "25", "6"))
        self.assertEqual(bottom_stat(svgs["bottom.svg"], "STARS"), "25")
        self.assertNotIn(">StudyNext</text>", svgs["card-1.svg"])
        self.assertIn(">GZIST-DormSignin-Baiyun</text>", svgs["card-1.svg"])
        for term in CAMPUS_TERMS:
            self.assertNotIn(term, svgs["card-1.svg"])

    def test_fallback_skips_profile_repo_before_other_public_repo(self):
        payload = copy.deepcopy(self.payload)
        user = payload["data"]["user"]
        nodes = user["repositories"]["nodes"]
        nodes[:] = [
            repo
            for repo in nodes
            if repo["name"] not in {"VibeDeck", "GZIST-DormSignin-Baiyun"}
        ]
        nodes.extend(
            [
                make_repo(
                    "xiaomai1011",
                    5,
                    "Python",
                    [("Python", 100)],
                    "2026-12-23T12:00:00Z",
                ),
                make_repo(
                    "OtherPublic",
                    6,
                    "Rust",
                    [("Rust", 100)],
                    "2026-12-20T12:00:00Z",
                ),
            ]
        )
        user["repositories"]["totalCount"] = len(nodes)

        views = gp.select_card_views(gp.public_repos_from_user(user))
        self.assertEqual(views[2]["slot"], 3)
        self.assertEqual(views[2]["name"], "OtherPublic")
        self.assertNotEqual(views[2]["name"], "xiaomai1011")

        svgs = generate_svgs(payload)
        self.assertIn(">OtherPublic</text>", svgs["card-3.svg"])
        self.assertNotIn(">xiaomai1011</text>", svgs["card-3.svg"])

        nodes[:] = [repo for repo in nodes if repo["name"] != "OtherPublic"]
        views_only_self = gp.select_card_views(
            gp.public_repos_from_user(user), username="XiaoMai1011"
        )
        self.assertEqual(views_only_self[2]["name"], "xiaomai1011")

    def test_fallback_uses_latest_public_non_archived_non_fork(self):
        payload = copy.deepcopy(self.payload)
        nodes = payload["data"]["user"]["repositories"]["nodes"]
        nodes[:] = [repo for repo in nodes if repo["name"] != "VibeDeck"]
        nodes.extend(
            [
                make_repo(
                    "private-newest",
                    9999,
                    "Cobol",
                    [("Cobol", 9999)],
                    "2026-12-22T23:00:00Z",
                    private=True,
                ),
                make_repo(
                    "ArchivedNewest",
                    50,
                    "Ruby",
                    [("Ruby", 100)],
                    "2026-12-22T22:00:00Z",
                    archived=True,
                ),
                make_repo(
                    "ForkNewest",
                    60,
                    "Swift",
                    [("Swift", 100)],
                    "2026-12-22T21:00:00Z",
                    fork=True,
                ),
                make_repo(
                    "FreshPublic",
                    7,
                    "Rust",
                    [("Rust", 400), ("C", 100)],
                    "2026-12-21T23:00:00Z",
                    description="A fresh public repository used as a graceful card fallback with a deliberately long description that must wrap safely.",
                ),
            ]
        )
        svgs = generate_svgs(payload)
        card3 = svgs["card-3.svg"]
        self.assertIn(">FreshPublic</text>", card3)
        self.assertIn(">Rust · C</text>", card3)
        self.assertNotIn("private-newest", card3)
        self.assertNotIn("ArchivedNewest", card3)
        self.assertNotIn("ForkNewest", card3)
        self.assertNotIn("Cobol", card3)
        ET.fromstring(card3)

    def test_fallback_never_steals_later_exact_matches(self):
        payload = copy.deepcopy(self.payload)
        nodes = payload["data"]["user"]["repositories"]["nodes"]
        nodes[:] = [repo for repo in nodes if repo["name"] != "StudyNext"]
        views = gp.select_card_views(gp.public_repos_from_user(payload["data"]["user"]))
        self.assertEqual(
            [view["name"] for view in views[1:]],
            ["GZIST-NetKeeper", "VibeDeck", "GZIST-Hotspot"],
        )
        self.assertNotIn(
            views[0]["name"],
            {"GZIST-NetKeeper", "VibeDeck", "GZIST-Hotspot"},
        )
        self.assertEqual(views[0]["slot"], 1)

    def test_readme_workflow_issue_template_and_gitignore(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("<table", readme.lower())
        self.assertIn('width="49%"', readme)
        self.assertIn('width="184"', readme)
        self.assertIn(
            '"No one knows what the future holds, that\'s why its potential is infinite." — Makise Kurisu',
            readme,
        )
        self.assertIn(
            "https://github.com/xiaomai1011/xiaomai1011/issues/new?template=d-mail.yml",
            readme,
        )
        asset_names = list(EXPECTED_VIEWBOXES)
        positions = []
        for name in asset_names:
            url = f"https://raw.githubusercontent.com/xiaomai1011/xiaomai1011/output/assets/{name}"
            self.assertIn(url, readme)
            positions.append(readme.index(url))
        self.assertEqual(positions, sorted(positions))
        for repo_name, owner in [
            ("StudyNext", "nerv-base"),
            ("GZIST-NetKeeper", "xiaomai1011"),
            ("VibeDeck", "nerv-base"),
            ("GZIST-Hotspot", "xiaomai1011"),
        ]:
            self.assertIn(
                f'href="https://github.com/{owner}/{repo_name}"',
                readme,
            )
        self.assertNotIn('href="https://github.com/xiaomai1011/StudyNext"', readme)
        self.assertNotIn('href="https://github.com/xiaomai1011/VibeDeck"', readme)
        for retired in [
            "hero.svg",
            "middle.svg",
            "telemetry.svg",
            "snake.svg",
        ]:
            self.assertNotIn(retired, readme)

        self.assertIn('href="https://tokens.ci/u/xiaomai1011"', readme)
        top_index = readme.index("assets/top.svg")
        tokens_index = readme.index("assets/tokens.svg")
        header_index = readme.index("assets/gadgets-header.svg")
        card_index = readme.index("assets/card-1.svg")
        self.assertLess(top_index, tokens_index)
        self.assertLess(tokens_index, header_index)
        self.assertLess(header_index, card_index)

        workflow = (
            ROOT / ".github" / "workflows" / "update-profile.yml"
        ).read_text(encoding="utf-8")
        for required in [
            'cron: "0 18 * * *"',
            "workflow_dispatch:",
            "permissions:",
            "contents: write",
            "PROFILE_TOKEN: ${{ secrets.PROFILE_TOKEN }}",
            "GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
            "python scripts/generate_profile.py --username xiaomai1011 --output-dir dist/assets",
            "-eq 9",
            "--orphan output",
            "git push --force origin output",
        ]:
            self.assertIn(required, workflow)
        self.assertNotIn("-eq 10", workflow)

        issue_form = (
            ROOT / ".github" / "ISSUE_TEMPLATE" / "d-mail.yml"
        ).read_text(encoding="utf-8")
        for required in [
            'title: "📡 D-Mail 传输终端"',
            "d-mail",
            "发送者世界线",
            "主题",
            "正文",
        ]:
            self.assertIn(required, issue_form)

        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        for pattern in ["dist/", "__pycache__/", "*.pyc", ".pytest_cache/", "*.tmp"]:
            self.assertIn(pattern, gitignore)


class SnakePathTests(unittest.TestCase):
    def assert_valid_plan(self, grid):
        plan = gp.build_snake_plan(grid)
        board_path = plan["board_path"]
        self.assertEqual(len(board_path), len(set(board_path)))
        for first, second in zip(board_path, board_path[1:]):
            distance = abs(first[0] - second[0]) + abs(first[1] - second[1])
            self.assertEqual(distance, 1)
        targets = set(plan["targets"])
        eaten = plan["eaten_t"]
        self.assertEqual(set(eaten.keys()), targets)
        self.assertEqual(len(eaten), len(targets))
        head_points = [
            plan["full_path"][t + gp.NUM_SEGS - 1]
            for t in range(plan["max_t"] + 1)
        ]
        for target in targets:
            self.assertIn(target, head_points)
        self.assertGreater(plan["total_t"], 0)
        self.assertTrue(math.isfinite(plan["delay_s"]))
        self.assertLessEqual(plan["delay_s"], 0.0)
        return plan

    def test_zero_active_days(self):
        grid = [[0] * 52 for _ in range(7)]
        plan = self.assert_valid_plan(grid)
        self.assertEqual(plan["targets"], [])
        self.assertEqual(plan["eaten_t"], {})
        self.assertEqual(plan["board_path"][0], (0, 3))
        self.assertEqual(plan["board_path"][-1], (51, 3))
        self.assertTrue(all(row == 3 for _, row in plan["board_path"]))
        self.assertEqual(len(plan["board_path"]), 52)
        self.assertEqual(plan["delay_s"], 0.0)

        user = make_payload()["data"]["user"]
        user["contributionsCollection"]["contributionCalendar"]["weeks"] = [
            {"contributionDays": [{"date": "2026-01-01", "contributionCount": 0}] * 7}
            for _ in range(53)
        ]
        user["contributionsCollection"]["contributionCalendar"][
            "totalContributions"
        ] = 0
        metrics = gp.build_metrics(user, gp.public_repos_from_user(user))
        svg = gp.build_bottom_svg(user, metrics)
        ET.fromstring(svg)
        self.assertIn("0 contributions in the last year", svg)
        self.assertIn("animation:sk-0 14.0s linear 0.00s infinite", svg)

    def test_one_active_day(self):
        grid = [[0] * 52 for _ in range(7)]
        grid[4][23] = 2
        plan = self.assert_valid_plan(grid)
        self.assertEqual(plan["targets"], [(23, 4)])
        self.assertEqual(set(plan["eaten_t"].keys()), {(23, 4)})
        self.assertIn((23, 4), plan["board_path"])
        self.assertLess(plan["delay_s"], 0.0)

    def test_dense_multicolumn_and_checkerboard(self):
        dense = [[0] * 52 for _ in range(7)]
        for column in [2, 5, 8, 17, 18, 31, 47, 51]:
            for row in range(7):
                dense[row][column] = 10
        plan = self.assert_valid_plan(dense)
        self.assertEqual(len(plan["targets"]), 8 * 7)
        self.assertEqual(len(plan["eaten_t"]), 8 * 7)

        all_active = [[3] * 52 for _ in range(7)]
        all_plan = self.assert_valid_plan(all_active)
        self.assertEqual(len(all_plan["targets"]), 52 * 7)
        self.assertEqual(len(all_plan["eaten_t"]), 52 * 7)
        self.assertEqual(len(all_plan["board_path"]), 52 * 7)

        checker = [
            [1 if (column + row) % 2 == 0 else 0 for column in range(52)]
            for row in range(7)
        ]
        checker_plan = self.assert_valid_plan(checker)
        self.assertEqual(len(checker_plan["eaten_t"]), len(checker_plan["targets"]))

    def test_realistic_distribution(self):
        weeks = make_realish_weeks()
        grid = gp.grid_from_weeks(weeks)
        self.assertEqual(len(grid), 7)
        self.assertEqual(len(grid[0]), 52)
        plan = self.assert_valid_plan(grid)
        self.assertGreater(len(plan["targets"]), 15)
        self.assertEqual(len(plan["eaten_t"]), len(plan["targets"]))
        self.assertLess(plan["delay_s"], 0.0)
        self.assertLessEqual(len(plan["board_path"]), 52 * 7)

    def test_generated_bottom_svg_snake_contract(self):
        payload = make_payload()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "assets"
            generate_to_dir(payload, out)
            bottom = (out / "bottom.svg").read_text(encoding="utf-8")
        root = ET.fromstring(bottom)
        cells = [
            element
            for element in root.iter()
            if local_name(element.tag) == "rect"
            and element.attrib.get("width") == "10.8"
            and element.attrib.get("height") == "10.8"
        ]
        self.assertEqual(len(cells), 52 * 7)
        for seg_index in range(gp.NUM_SEGS):
            self.assertIn(f"snk-{seg_index}", bottom)
        self.assertIn('id="sk-clip"', bottom)
        self.assertIn("#38d9a9", bottom)
        self.assertIn("95.5%", bottom)
        self.assertIn("100%", bottom)
        self.assertRegex(
            bottom, r"animation:sk-0 14\.0s linear -\d+\.\d{2}s infinite"
        )
        self.assertIn("30D ACTIVITY WAVEFORM", bottom)
        self.assertIn("Less", bottom)
        self.assertIn("More", bottom)


class TokensTelemetryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp_path = Path(cls._tmp.name)
        cls.profile_path = cls.tmp_path / "profile.json"
        cls.tokens_path = cls.tmp_path / "tokens.json"
        cls.assets_dir = cls.tmp_path / "assets"
        cls.profile_path.write_text(
            json.dumps(make_payload(), ensure_ascii=False), encoding="utf-8"
        )
        cls.tokens_path.write_text(
            json.dumps(make_tokens_payload(), ensure_ascii=False),
            encoding="utf-8",
        )
        env = os.environ.copy()
        env.pop("PROFILE_TOKEN", None)
        env.pop("GITHUB_TOKEN", None)
        cls.proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "generate_profile.py"),
                "--input-json",
                str(cls.profile_path),
                "--tokens-json",
                str(cls.tokens_path),
                "--output-dir",
                str(cls.assets_dir),
            ],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        target = cls.assets_dir / "tokens.svg"
        cls.text = target.read_text(encoding="utf-8") if target.exists() else ""

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def pulse_bars(self, text):
        root = ET.fromstring(text)
        return [
            element
            for element in root.iter()
            if local_name(element.tag) == "rect"
            and element.attrib.get("width") == "7.5"
        ]

    def test_live_metrics_render_compact_values(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)
        text = self.text
        root = ET.fromstring(text)
        self.assertEqual(root.attrib.get("viewBox"), "0 0 860 156")
        for required in [
            "AI NEURAL TELEMETRY // TOKENS.CI",
            "19.5B",
            "$3.9K",
            "#482",
            "109 ACTIVE DAYS",
            "LIVE SYNC",
            ">TOKENS</text>",
            ">COST</text>",
            ">RANK</text>",
            "30D TOKEN PULSE",
            "TODAY",
            "63.4M",
            "$20.8",
            "4,776 AI coding sessions",
            "tokens.ci/u/xiaomai1011",
            "rgba(56,217,169,0.45)",
        ]:
            self.assertIn(required, text)
        self.assertNotIn("SYNC STANDBY", text)
        self.assertIn('x="24" y="2" width="812" height="152" rx="12"', text)
        self.assertIn("url(#tokTopLine)", text)

    def test_pulse_bars_share_baseline_and_span_30_days(self):
        bars = self.pulse_bars(self.text)
        self.assertEqual(len(bars), 30)
        for bar in bars:
            bottom = float(bar.attrib["y"]) + float(bar.attrib["height"])
            self.assertAlmostEqual(bottom, 106.0, places=1)
            self.assertEqual(bar.attrib.get("rx"), "2.2")
        silent = [bar for bar in bars if bar.attrib.get("fill") == "#24201a"]
        self.assertEqual(len(silent), 1)
        self.assertEqual(float(silent[0].attrib["height"]), 4.0)
        self.assertEqual(float(bars[-1].attrib["height"]), 42.0)
        self.assertEqual(bars[-1].attrib.get("fill"), "#ffe09e")
        self.assertIn("tokFlick 3.8s", self.text)

    def test_offline_degrades_to_sync_standby_without_network(self):
        out_dir = self.tmp_path / "offline-assets"

        def forbidden(*args, **kwargs):
            raise AssertionError("offline mode must not touch the network")

        with mock.patch.object(gp, "fetch_tokens_data", forbidden), mock.patch.object(
            gp.urllib.request, "urlopen", forbidden
        ):
            code = gp.main(
                [
                    "--input-json",
                    str(self.profile_path),
                    "--output-dir",
                    str(out_dir),
                ]
            )
        self.assertEqual(code, 0)
        text = (out_dir / "tokens.svg").read_text(encoding="utf-8")
        ET.fromstring(text)
        self.assertIn("SYNC STANDBY", text)
        self.assertNotIn("LIVE SYNC", text)
        self.assertIn(">TOKENS</text>", text)
        bars = self.pulse_bars(text)
        self.assertEqual(len(bars), 30)
        for bar in bars:
            self.assertEqual(bar.attrib.get("fill"), "#24201a")
            self.assertEqual(float(bar.attrib["height"]), 4.0)

    def test_generate_assets_tokens_data_none_renders_standby(self):
        user = gp.extract_user(make_payload())
        portrait = (ROOT / "src/assets/kurisu_amadeus_256.png").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            written = gp.generate_assets(
                user, "xiaomai1011", portrait, Path(tmp), None
            )
            self.assertEqual(len(written), 9)
            text = written["tokens.svg"].read_text(encoding="utf-8")
        ET.fromstring(text)
        self.assertIn("SYNC STANDBY", text)
        self.assertNotIn("Traceback", text)


class TokensMetricsTests(unittest.TestCase):
    def test_compact_formatters(self):
        self.assertEqual(gp.format_compact_tokens(19_524_655_565), "19.5B")
        self.assertEqual(gp.format_compact_tokens(63_421_559), "63.4M")
        self.assertEqual(gp.format_compact_tokens(12_345), "12.3K")
        self.assertEqual(gp.format_compact_tokens(482), "482")
        self.assertEqual(gp.format_compact_cost(3908.3202), "$3.9K")
        self.assertEqual(gp.format_compact_cost(120.4), "$120")
        self.assertEqual(gp.format_compact_cost(20.7904), "$20.8")

    def test_missing_payload_degrades_without_dividing_by_zero(self):
        metrics = gp.build_tokens_metrics(None)
        self.assertFalse(metrics["available"])
        self.assertEqual(metrics["pulse_30d"], [0] * 30)
        self.assertEqual(metrics["total_tokens"], 0)
        self.assertIsNone(metrics["rank"])
        svg = gp.build_tokens_svg(metrics, "xiaomai1011")
        ET.fromstring(svg)
        self.assertIn("SYNC STANDBY", svg)

    def test_pulse_aligns_to_date_range_end(self):
        payload = make_tokens_payload()
        payload["contributions"] = payload["contributions"][-3:]
        metrics = gp.build_tokens_metrics(payload)
        self.assertTrue(metrics["available"])
        self.assertEqual(metrics["rank"], 482)
        self.assertEqual(len(metrics["pulse_30d"]), 30)
        self.assertEqual(metrics["pulse_30d"][-3], 28_000_000)
        self.assertEqual(metrics["pulse_30d"][-1], 63_421_559)
        self.assertEqual(metrics["today_tokens"], 63_421_559)
        self.assertEqual(metrics["today_cost"], 20.7904)

    def test_empty_object_payload_stays_renderable(self):
        metrics = gp.build_tokens_metrics({})
        self.assertTrue(metrics["available"])
        self.assertEqual(len(metrics["pulse_30d"]), 30)
        svg = gp.build_tokens_svg(metrics, "xiaomai1011")
        ET.fromstring(svg)


class TokensFetchTests(unittest.TestCase):
    def test_fetch_retries_with_backoff_and_warns_instead_of_raising(self):
        calls = []

        def failing(request, timeout=None):
            calls.append((request.full_url, timeout, request.get_header("User-agent"), request.get_header("Accept")))
            raise urllib.error.URLError("offline")

        stderr = io.StringIO()
        with mock.patch.object(
            gp.urllib.request, "urlopen", failing
        ), mock.patch.object(gp.time, "sleep") as sleep, contextlib.redirect_stderr(
            stderr
        ):
            result = gp.fetch_tokens_data("xiaomai1011")

        self.assertIsNone(result)
        self.assertEqual(len(calls), 4)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [1, 2, 3])
        url, timeout, user_agent, accept = calls[0]
        self.assertEqual(url, "https://tokens.ci/api/users/xiaomai1011")
        self.assertEqual(timeout, 15)
        self.assertEqual(user_agent, "Mozilla/5.0")
        self.assertEqual(accept, "application/json")
        self.assertIn("Warning:", stderr.getvalue())

    def test_fetch_returns_json_object(self):
        payload = {"user": {"rank": 1}, "stats": {"totalTokens": 1}}

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *exc_info):
                return False

            def read(self):
                return json.dumps(payload).encode("utf-8")

        with mock.patch.object(
            gp.urllib.request, "urlopen", return_value=FakeResponse()
        ):
            self.assertEqual(gp.fetch_tokens_data("xiaomai1011"), payload)


if __name__ == "__main__":
    unittest.main()
