import base64
import copy
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import generate_profile as gp


SVG_NS = "http://www.w3.org/2000/svg"
FORBIDDEN_STEINS = "Steins" + ";Gate"
CORRECT_STEINS = "Steins Gate"

EXPECTED_VIEWBOXES = {
    "hero.svg": "0 0 860 284",
    "middle.svg": "0 0 860 178",
    "gadgets-header.svg": "0 0 860 36",
    "card-1.svg": "0 0 424 146",
    "card-2.svg": "0 0 424 146",
    "card-3.svg": "0 0 424 146",
    "card-4.svg": "0 0 424 146",
    "telemetry.svg": "0 0 860 94",
    "snake.svg": "0 0 860 176",
    "dmail-btn.svg": "0 0 196 36",
}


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


def hero_repo_total(svg_text):
    match = re.search(r">(\d+)</text>\s*<text[^>]*>REPOS</text>", svg_text)
    if not match:
        raise AssertionError("REPOS total not found in hero SVG")
    return match.group(1)


def telemetry_value(svg_text, label):
    match = re.search(
        rf">{re.escape(label)}</text><text[^>]*>([^<]+)</text>",
        svg_text,
    )
    if not match:
        raise AssertionError(f"{label} not found in telemetry SVG")
    return match.group(1)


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
        self.assertEqual(len(self.svg_texts), 10)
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
        total_correct = sum(text.count(CORRECT_STEINS) for text in outputs.values())
        self.assertGreater(total_correct, 0)
        self.assertIn(CORRECT_STEINS, readme)
        self.assertIn(CORRECT_STEINS, self.svg_texts["hero.svg"])
        self.assertIn(CORRECT_STEINS, self.svg_texts["middle.svg"])

    def test_hero_portrait_and_visual_contract(self):
        hero = self.svg_texts["hero.svg"]
        root = ET.fromstring(hero)
        images = [
            element for element in root.iter() if local_name(element.tag) == "image"
        ]
        self.assertEqual(len(images), 1)
        href = images[0].attrib.get("href", "")
        self.assertTrue(href.startswith("data:image/png;base64,"))
        raw_png = base64.b64decode(href.split(",", 1)[1])
        self.assertTrue(raw_png.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertNotIn("pixelated", hero.lower())
        self.assertIn("image-rendering:auto", hero)

        for required in [
            "AMADEUS [KURISU]",
            "SYNC 99.8%",
            "信号正常。欢迎来到 xiaomai1011 的实验室……",
            "别随便叫我助手！",
            "信号は正常よ。……助手って呼ぶな！",
            "WORLDLINE DIVERGENCE // 未来道具研究所",
            "STEINS GATE",
            "1.048596",
            "0.571024",
            "Hi, I'm",
            "FUTURE GADGET LAB",
            "AI 全栈开发者 · Steins Gate 爱好者",
            "> EL PSY CONGROO.",
            "Followers 6 · Stars 28 · UTC+8",
            "spinCW 36s",
            "spinCCW 23s",
            'opacity="0.20"',
            "beamSweep 5s",
            "kFloat 3.4s",
            "rsA 8.5s",
            "rsB 8.5s",
            ">5</text>",
        ]:
            self.assertIn(required, hero)

    def test_middle_contract_and_language_slots(self):
        middle = self.svg_texts["middle.svg"]
        for required in [
            "IBN-5100 // SERN DECRYPTOR",
            "BYPASS",
            "$ whoami",
            "// LabMem #004",
            "xiaomai1011",
            "AI Full-Stack",
            "$ cat",
            "lab.log",
            "Building tools &amp; AI toys.",
            "Local-first · Retro sci-fi.",
            "// Choice of Steins Gate.",
            "PHONEWAVE",
            "pw-bob",
            "TECH ARSENAL &amp; LAB INVENTORY",
            "AUTO-SYNC",
            "TypeScript",
            "CSS / JS / PS",
            "66%",
            "22%",
            "12%",
            "METAL UPA",
            "GEL-BANANA",
            "LABMEM PIN",
            "DR PEPPER",
            'shape-rendering="crispEdges"',
        ]:
            self.assertIn(required, middle)
        for name, text in self.svg_texts.items():
            self.assertNotIn("Aporis", text, name)
            self.assertNotIn("PRIVATE WIP", text, name)
        self.assertIn("#ffe09e", middle)
        self.assertIn("#ff9f1c", middle)
        self.assertIn("#38d9a9", middle)

    def test_cards_unified_palette_and_data(self):
        expected = [
            ("card-1.svg", "StudyNext", "1.048596", "3"),
            ("card-2.svg", "GZIST-NetKeeper", "0.571024", "12"),
            ("card-3.svg", "VibeDeck", "1.130205", "1"),
            ("card-4.svg", "GZIST-Hotspot", "0.409420", "4"),
        ]
        for index, (filename, repo_name, worldline, stars) in enumerate(
            expected, start=1
        ):
            text = self.svg_texts[filename]
            root = ET.fromstring(text)
            self.assertIn(repo_name, text)
            self.assertIn(worldline, text)
            self.assertIn(f"未来道具 {index} 号机", text)
            self.assertIn(f"★ {stars}", text)
            self.assertIn("#14120f", text)
            self.assertIn("#383024", text)
            self.assertNotIn("#38d9a9", text)
            left_bars = [
                element
                for element in root.iter()
                if local_name(element.tag) == "rect"
                and element.attrib.get("fill") == "#ff9f1c"
                and element.attrib.get("width") == "3"
            ]
            self.assertTrue(left_bars, filename)
            wave_paths = [
                element
                for element in root.iter()
                if local_name(element.tag) == "path"
                and element.attrib.get("stroke") == "#ff9f1c"
            ]
            self.assertGreaterEqual(len(wave_paths), 2, filename)
            self.assertIn("wave-pulse", text)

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

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "assets"
            generate_to_dir(payload, out)
            svg_texts = {
                path.name: path.read_text(encoding="utf-8")
                for path in sorted(out.glob("*.svg"))
            }
            self.assertEqual(set(svg_texts), set(EXPECTED_VIEWBOXES))
            for name, text in svg_texts.items():
                self.assertNotIn("secret-private-repo", text, name)
                self.assertNotIn("Cobol", text, name)
                self.assertNotIn("9999", text, name)
                self.assertNotIn(
                    "https://github.com/xiaomai1011/secret-private-repo",
                    text,
                    name,
                )
            self.assertIn("Followers 6 · Stars 28 · UTC+8", svg_texts["hero.svg"])
            self.assertIn(">5</text>", svg_texts["hero.svg"])
            self.assertNotIn("10027", svg_texts["hero.svg"])
            self.assertNotIn("Cobol", svg_texts["middle.svg"])
            self.assertIn(">28</text>", svg_texts["telemetry.svg"])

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

        middle = svgs["middle.svg"]
        self.assertIn(">TypeScript</text>", middle)
        self.assertIn("66%", middle)
        self.assertIn("22%", middle)
        self.assertIn("12%", middle)
        self.assertIn("CSS / JS / PS", middle)

        hero = svgs["hero.svg"]
        self.assertIn("Followers 6 · Stars 30 · UTC+8", hero)
        self.assertEqual(hero_repo_total(hero), "6")
        self.assertEqual(telemetry_value(svgs["telemetry.svg"], "STARS"), "30")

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
        self.assertIn("Followers 6 · Stars 28 · UTC+8", svgs["hero.svg"])
        self.assertEqual(hero_repo_total(svgs["hero.svg"]), "5")
        self.assertEqual(telemetry_value(svgs["telemetry.svg"], "STARS"), "28")
        self.assertNotIn("Cobol", svgs["middle.svg"])
        self.assertIn(">TypeScript</text>", svgs["middle.svg"])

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
        self.assertIn("Followers 6 · Stars 28 · UTC+8", svgs["hero.svg"])
        self.assertEqual(hero_repo_total(svgs["hero.svg"]), "5")
        self.assertEqual(telemetry_value(svgs["telemetry.svg"], "STARS"), "28")
        middle = svgs["middle.svg"]
        self.assertIn("66%", middle)
        self.assertIn("22%", middle)
        self.assertIn("12%", middle)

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
        self.assertIn("Followers 6 · Stars 25 · UTC+8", svgs["hero.svg"])
        self.assertEqual(hero_repo_total(svgs["hero.svg"]), "4")
        self.assertEqual(telemetry_value(svgs["telemetry.svg"], "STARS"), "25")
        self.assertNotIn(">StudyNext</text>", svgs["card-1.svg"])
        self.assertIn(">GZIST-DormSignin-Baiyun</text>", svgs["card-1.svg"])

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
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "assets"
            generate_to_dir(payload, out)
            card3 = (out / "card-3.svg").read_text(encoding="utf-8")
            self.assertIn("FreshPublic", card3)
            self.assertIn("Rust · C", card3)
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
        self.assertIn("width=\"49%\"", readme)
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
            "--orphan output",
            "git push --force origin output",
        ]:
            self.assertIn(required, workflow)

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
        svg = gp.build_snake_svg(user, gp.build_metrics(user, gp.public_repos_from_user(user)))
        ET.fromstring(svg)
        self.assertIn("0 ACTIVE DAYS", svg)
        self.assertIn("linear 0.00s infinite", svg)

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

    def test_generated_snake_svg_contract(self):
        payload = make_payload()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "assets"
            generate_to_dir(payload, out)
            snake = (out / "snake.svg").read_text(encoding="utf-8")
        root = ET.fromstring(snake)
        cells = [
            element
            for element in root.iter()
            if local_name(element.tag) == "rect"
            and element.attrib.get("width") == "11"
            and element.attrib.get("height") == "11"
        ]
        self.assertEqual(len(cells), 52 * 7)
        for seg_index in range(gp.NUM_SEGS):
            self.assertIn(f"snk-{seg_index}", snake)
        self.assertIn('id="snk-clip"', snake)
        self.assertIn("#38d9a9", snake)
        self.assertIn("95.5%", snake)
        self.assertIn("100%", snake)
        self.assertRegex(snake, r"animation:sk-0 14\.0s linear -\d+\.\d{2}s infinite")
        self.assertIn("WORLDLINE CONTRIBUTION SNAKE", snake)
        self.assertIn("Less", snake)
        self.assertIn("More", snake)


if __name__ == "__main__":
    unittest.main()
