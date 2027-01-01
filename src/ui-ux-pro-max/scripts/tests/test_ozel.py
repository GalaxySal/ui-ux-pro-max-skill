"""Fork katmanının testleri."""
import csv
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import ozel  # noqa: E402
import projects  # noqa: E402
import slop_check  # noqa: E402

os.environ["UUPM_HISTORY"] = "off"


def luminance(color):
    parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in parts)
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + .05) / (low + .05)


class OzelTest(unittest.TestCase):
    def table(self, name, original="0"):
        path = ROOT / "data" / name
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": original}):
            return rows, ozel.apply(path, rows)

    def test_every_product_keeps_a_palette_and_none_is_blue_violet(self):
        before, after = self.table("colors.csv")
        self.assertEqual([r["Product Type"] for r in before], [r["Product Type"] for r in after])
        self.assertFalse([r["Product Type"] for r in after if ozel.blue_violet(r["Primary"])])
        self.assertEqual({tuple(r) for r in after}, {tuple(before[0])})

    def test_own_palettes_are_readable(self):
        for r in ozel._rows("paletler.csv"):
            for text, surface in (("On Primary", "Primary"), ("On Secondary", "Secondary"), ("On Accent", "Accent"),
                                  ("Foreground", "Background"), ("Card Foreground", "Card"),
                                  ("Muted Foreground", "Muted"), ("On Destructive", "Destructive")):
                self.assertGreaterEqual(contrast(r[text], r[surface]), 4.5, (r["Notes"], text))

    def test_fonts_carry_turkish_and_are_not_worn_out(self):
        _, pairs = self.table("typography.csv")
        self.assertEqual(len({r["No"] for r in pairs}), len(pairs))
        for r in pairs:
            for font in (r["Heading Font"], r["Body Font"]):
                self.assertTrue(font in ozel.OTHER_SCRIPTS or ozel.font_ok(font), (r["Font Pairing Name"], font))
        _, fonts = self.table("google-fonts.csv")
        self.assertNotIn("Inter", {r["Family"] for r in fonts})

    def test_tired_styles_come_only_when_named(self):
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}):
            for r in self.table("ui-reasoning.csv")[1]:
                kept = {s.strip() for s in r["Style_Priority"].split("+")} & set(ozel.RESTRICTED)
                allowed = ozel.ALLOWED.get(r["UI_Category"], set())
                if r["UI_Category"] in ozel.DARK_OK:
                    allowed = allowed | {"Dark Mode (OLED)"}
                self.assertLessEqual(kept, allowed, r["UI_Category"])
                self.assertNotIn("style:glassmorphism", r["Decision_Rules"])
            self.assertEqual(ozel.requested_styles("glassmorphism saas"), ["Glassmorphism"])
            self.assertEqual(ozel.requested_styles("buzlu cam efektli panel"), ["Glassmorphism"])
            self.assertEqual(ozel.requested_styles("LIQUID GLASS app"), ["Liquid Glass"])
            self.assertEqual(ozel.requested_styles("glasses shop"), [])
            self.assertFalse(ozel.style_ok({"Style Category": "Aurora UI"}, "modern saas"))

    def test_product_lists_match_the_data(self):
        products = {r["Product Type"] for r in self.table("products.csv")[0]}
        self.assertLessEqual(ozel.DARK_OK | set(ozel.ALLOWED) | set(ozel.INSTEAD), products)
        with open(ROOT / "data" / "styles.csv", encoding="utf-8", newline="") as f:
            styles = {r["Style Category"] for r in csv.DictReader(f)}
        self.assertLessEqual(set(ozel.RESTRICTED), styles)
        for text in ozel.INSTEAD.values():
            for style in text.split(" + "):
                self.assertTrue(any(s == style or s.startswith(style + " (") for s in styles), style)

    def test_dark_needs_a_reason(self):
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}):
            self._dark()

    def _dark(self):
        self.assertTrue(ozel.prefer_light("SaaS (General)", False))
        self.assertFalse(ozel.prefer_light("SaaS (General)", True))
        self.assertFalse(ozel.prefer_light("Theater/Cinema", False))
        self.assertFalse(ozel.prefer_light("Developer Tool / IDE", False, "developer tool without light mode"))
        for r in ozel._rows("paletler.csv"):
            if luminance(r["Background"]) < .18:
                self.assertIn(r["Product Type"], ozel.DARK_OK)

    def test_screens_are_not_landing_pages(self):
        cases = {"saas dashboard": "Dashboard Screen", "satış panosu": "Dashboard Screen", "yönetim paneli": "Dashboard Screen",
                 "login page": "Form Screen", "ayarlar ekranı": "Form Screen", "kod editörü": "App Screen",
                 "kitap takip uygulaması": "App Screen", "crm app": "App Screen",
                 "otel rezervasyonu, tanıtım sayfası değil": "App Screen", "saas, not a landing page": "App Screen",
                 "landing page for analytics dashboard": None, "uygulama tanıtım sayfası": None,
                 "coffee shop website": None, "portfolio": None, "happy apparel shop": None, "karaca mağazası": None}
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}):
            for query, expected in cases.items():
                self.assertEqual((ozel.screen_pattern(query) or {}).get("Pattern Name"), expected, query)

    def test_no_cream_background(self):
        for r in ozel._rows("paletler.csv"):
            red, green, blue = (int(r["Background"][i:i + 2], 16) for i in (1, 3, 5))
            if luminance(r["Background"]) > .5:
                self.assertFalse(red > green > blue and red - blue >= 4, r["Notes"])

    def test_search_only_words_stay_hidden(self):
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}):
            shown = ozel.finish("typography", [{"Mood/Style Keywords": r["Mood/Style Keywords"]} for r in ozel._rows("yazi-ciftleri.csv")])
        self.assertFalse([r for r in shown if "typography pairing" in r["Mood/Style Keywords"]])

    def test_original_mode_changes_nothing(self):
        for name in ozel.RULES:
            before, after = self.table(name, "1")
            self.assertIs(before, after)

    def test_own_stacks_are_added_and_disappear_in_original_mode(self):
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}):
            config, versions, applies, names = {"react": {}}, {}, {}, {}
            ozel.add_stacks(config, versions, applies, names)
        self.assertEqual(set(config), {"react", *ozel.STACKS})
        self.assertEqual(set(versions), set(names))
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "1"}):
            config = {"react": {}}
            ozel.add_stacks(config, {}, {}, {})
        self.assertEqual(set(config), {"react"})

    def test_own_stack_rows_are_complete_and_cite_official_docs(self):
        hosts = {"solid": {"docs.solidjs.com", "docs.astro.build"}, "vanilla-js": {"developer.mozilla.org"},
                 "product-3d": {"threejs.org", "modelviewer.dev", "gltf-transform.dev", "www.w3.org"}}
        for name, (_, applies, _) in ozel.STACKS.items():
            for r in ozel._rows(f"stacks/{name}.csv"):
                with self.subTest(stack=name, row=r["No"]):
                    self.assertTrue(all(r.values()))
                    self.assertEqual(r["Applies To"], applies)
                    self.assertIn(urlsplit(r["Docs URL"]).hostname, hosts[name])

    def test_solid_examples_do_not_use_the_old_api(self):
        old = r"solid-js/(?:web|store)|onMount|createResource|<Suspense|<ErrorBoundary|classList|splitProps|\.Provider|<Index"
        for r in ozel._rows("stacks/solid.csv"):
            self.assertNotRegex(r["Code Good"], old)

    def test_projects_get_different_faces_and_keep_them(self):
        start = {"Heading Font": "Rokkitt", "Body Font": "Mukta"}
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}):
            pick = lambda name, query="bakery website": ozel.fresh_typography(start, query, name)
            faces = {pick(f"Fırın {i}")["Heading Font"] for i in range(60)}
            self.assertGreater(len(faces), 30)
            self.assertEqual(pick("Köşe Fırın"), pick("köşe fırın "))
            for i in range(200):
                row = pick(f"p{i}", ("bakery website", "orders dashboard", "slab bookshop")[i % 3])
                self.assertTrue(ozel.font_ok(row["Heading Font"]) and ozel.font_ok(row["Body Font"]))
                self.assertNotEqual(row["Heading Font"], row["Body Font"])
            self.assertIs(pick("x", "kids learning game"), start)
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "1"}):
            self.assertIs(ozel.fresh_typography(start, "bakery website", "x"), start)

    def test_refusing_light_means_dark(self):
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}):
            for query in ("developer tool without light mode", "açık tema istemiyorum"):
                self.assertEqual(ozel.requested_styles(query), ["Dark Mode (OLED)"])
                self.assertFalse(ozel.prefer_light("Developer Tool / IDE", False, query))

    def test_places_where_people_read_get_calm_headings(self):
        calm = {name for name, _ in ozel._pool()["sans"]}
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}):
            for i in range(40):
                self.assertIn(ozel.fresh_typography({}, "patient portal", f"p{i}")["Heading Font"], calm)

    def test_missing_layer_data_falls_back_to_the_original(self):
        rows = [{"Product Type": "x", "Primary": "#0000FF"}]
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}), \
                mock.patch.object(ozel, "DIR", ROOT / "data" / "yok"):
            self.assertIs(ozel.apply(ROOT / "data" / "colors.csv", rows), rows)

    def test_everyday_and_brand_faces_are_banned(self):
        tired = ozel._names("yorgun-fontlar.txt")
        for name in ("Inter", "Geist", "Roboto", "Roboto Flex", "Samsung Sans", "SF Pro", "Google Sans"):
            self.assertIn(name, tired)
            self.assertFalse(ozel.font_ok(name))

    def test_platform_systems_are_free_at_home_only(self):
        cases = {"habit tracker SwiftUI": ("apple", True), "iPhone budget app": ("apple", False),
                 "settings app WinUI": ("fluent", True), "Windows 11 file manager": ("fluent", False),
                 "Android app Material Design": ("material", True), "admin panel Material UI": ("material", True),
                 "iOS game landing page": None, "apple orchard website": None, "construction materials shop": None,
                 "fluent spanish course": None, "window cleaning company": None}
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}):
            for query, expected in cases.items():
                with self.subTest(query=query):
                    self.assertEqual(ozel.platform(query), expected)
            self.assertEqual(ozel.fresh_typography({}, "habit tracker SwiftUI", "x")["Heading Font"], "system-ui")
        with open(ROOT / "data" / "styles.csv", encoding="utf-8", newline="") as f:
            active = {r["Style Category"] for r in csv.DictReader(f) if r["Status"] == "active"}
        self.assertLessEqual({p[0] for p in ozel.PLATFORMS.values()}, active)

    def test_jetbrains_mono_stays_available_for_code(self):
        self.assertTrue(ozel.font_ok("JetBrains Mono"))
        self.assertNotIn("JetBrains Mono", [f for faces in ozel._pool().values() for f, _ in faces])

    def test_pool_weights_exist_on_google_fonts(self):
        with open(ROOT / "data" / "google-fonts.csv", encoding="utf-8", newline="") as f:
            styles = {r["Family"]: {s.strip() for s in r["Styles"].split("|")} for r in csv.DictReader(f)}
        for kind, faces in ozel._pool().items():
            for family, weights in faces:
                self.assertLessEqual(set(weights.split(";")), styles[family], (kind, family))

    def test_skill_stays_short_and_its_references_exist(self):
        # Parça parça yazılır: CI bu dosyada sabit kurulum yolu aramasın.
        home = Path(".claude") / "skills" / "ui-ux-pro-max"
        skill = next((p / home for p in Path(__file__).resolve().parents if (p / home / "SKILL.md").is_file()), None)
        if skill is None:
            self.skipTest("depo dışında çalışıyor")
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        self.assertLess(len(text), 10000, "Ayrıntıyı references/ altına taşı")
        for name in set(re.findall(r"`(references/[\w-]+\.md)`", text)):
            self.assertTrue((skill / name).is_file(), name)
        for name in ozel.STACKS:
            self.assertIn(f"`{name}`", text)


class WornStylesTest(unittest.TestCase):
    """Yorgun bir stil adıyla istenince de şablonu değil, doğru tarifi gelir."""

    def setUp(self):
        with open(ROOT / "data" / "styles.csv", encoding="utf-8", newline="") as file:
            source = list(csv.DictReader(file))
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}):
            self.rows = {r["Style Category"]: r for r in ozel.apply(ROOT / "data" / "styles.csv", source)}

    def test_every_recipe_belongs_to_a_style(self):
        own = {r["Style Category"] for r in ozel._rows("stil-tarifleri.csv")}
        self.assertLessEqual(own, set(self.rows))
        self.assertLessEqual(set(ozel.RESTRICTED) - own, {"Liquid Glass", "Dark Mode (OLED)", "Cyberpunk Mobile HUD"})

    def test_glass_floats_over_content(self):
        row = self.rows["Glassmorphism"]
        self.assertIn("Cards", row["Do Not Use For"])
        self.assertNotRegex(row["Best For"], r"(?i)saas|dashboard|corporate")
        self.assertNotRegex(row["Keywords"], r"(?i)vibrant|light source")
        self.assertIn("prefers-reduced-transparency", row["CSS/Technical Keywords"])
        opacity = [float(a) for a in re.findall(r"rgba\([^)]*,([\d.]+)\)", row["CSS/Technical Keywords"])]
        self.assertTrue(opacity and min(opacity) >= .7)

    def test_other_styles_do_not_smuggle_glass_or_glow(self):
        own = {r["Style Category"] for r in ozel._rows("stil-tarifleri.csv")} | ozel.PERIOD
        for name, row in self.rows.items():
            if name not in own and row["Status"] != "deprecated":
                with self.subTest(style=name):
                    self.assertNotRegex(" ".join(row[c] or "" for c in ozel._RECIPE), ozel._WORN)
                    self.assertTrue(row["Effects & Animation"] and row["Keywords"])


class SlopCheckTest(unittest.TestCase):
    def rules(self, text, suffix=".html"):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / f"page{suffix}"
            path.write_text(text, encoding="utf-8")
            return {(r["rule"], r["level"]) for r in slop_check.check(folder)[1]}

    def test_finds_each_sign(self):
        cases = {
            ("edge-stripe", "FIX"): "<style>:root{--a:#7c3aed}.card{border-left:4px solid var(--a)}</style>",
            ("gradient-text", "FIX"): "<style>h1{background-clip:text}</style>",
            ("gradient", "LOOK"): "<style>main{background:linear-gradient(#fff,#eee)}</style>",
            ("glow", "FIX"): "<style>.b{box-shadow:0 0 40px #7c3aed}</style>",
            ("eyebrow-pill", "FIX"): '<span class="badge">Yeni</span><h1>x</h1>',
            ("tired-font", "FIX"): "<style>body{font-family:'Inter',sans-serif}</style>",
            ("always-dark", "LOOK"): "<style>body{color:#fff;background:#0b0b0f}</style>",
            ("numbered-steps", "LOOK"): "<b>01</b><p>Seç</p><b>02</b><p>Öde</p><b>03</b><p>Al</p>",
            ("stat-row", "LOOK"): "<b>10K+</b><i>a</i><b>99%</b><i>b</i><b>24/7</b><i>c</i>",
            ("fake-liveness", "FIX"): "<p>Şu an 23 kişi bakıyor</p>",
            ("spaced-caps", "LOOK"): "<style>.k{text-transform:uppercase;letter-spacing:.12em}</style>",
            ("accent-word", "LOOK"): "<h1>Daha <span class=a>hızlı</span> büyü</h1>",
            ("emoji-icon", "FIX"): "<h3>🚀 Hızlı</h3>",
            ("ai-icon", "LOOK"): "<script>import { Zap, Leaf } from 'lucide-react'</script>",
            ("auto-carousel", "FIX"): "<script>new Swiper('.s', { autoplay: { delay: 3000 } })</script>",
            ("self-opening-window", "FIX"): "<script>setTimeout(() => dialog.showModal(), 5000)</script>",
            ("placeholder-image", "FIX"): "<img src='https://picsum.photos/200'>",
            ("stock-photo", "LOOK"): "<img src='https://images.unsplash.com/photo-1'>",
            ("moving-strip", "LOOK"): "<style>@keyframes marquee{to{translate:-50%}}</style>",
            ("opening-screen", "LOOK"): "<div class='preloader'></div>",
            ("bento", "LOOK"): "<div class='bento'></div>",
            ("worn-palette", "LOOK"): "<style>:root{--a:#c2562f}body{background:#faf5ec}</style>",
            ("sameness", "LOOK"): "<style>" + ".a{border-radius:16px;box-shadow:0 4px 12px #0001}" * 5 + "</style>",
            ("centered", "LOOK"): "<style>section{padding:2rem;text-align:center}</style>",
            ("icon-cards", "LOOK"): "<div><svg></svg><h3>a</h3></div>" * 3,
            ("glass-card", "FIX"): "<style>.card{backdrop-filter:blur(12px)}</style>",
            ("glass-card", "LOOK"): "<style>.k{backdrop-filter:blur(15px);border-radius:20px;padding:18px}</style>",
            ("light-blob", "LOOK"): "<style>.b{filter:blur(80px)}</style>",
            ("glass-without-solid", "LOOK"): "<style>.bar{backdrop-filter:blur(12px)}</style>",
            ("endless-video", "LOOK"): "<video autoplay loop muted poster='a.webp' src='a.mp4'></video>",
            ("video-no-poster", "LOOK"): "<video autoPlay muted controls src='a.mp4'></video>",
            ("changing-word", "LOOK"): "<h1>Build <span class='morph-word'>web</span></h1>",
            ("hidden-until-motion", "LOOK"): "<style>.hero h1{opacity:0;animation:up 1s forwards}</style>",
            ("no-reduced-motion", "FIX"): "<style>@keyframes up{to{opacity:1}}</style>",
            ("3d-cliche", "LOOK"): "<script type=module>new THREE.TorusKnotGeometry(1, .3)</script>",
            ("3d-no-poster", "FIX"): "<model-viewer src='/a.glb' alt='a'></model-viewer>",
            ("3d-self-spin", "LOOK"): "<model-viewer src='/a.glb' poster='/a.webp' alt='a' auto-rotate></model-viewer>",
            ("3d-foreign-model", "FIX"): "<script>loader.load('https://cdn.example.com/shoe.glb')</script>",
            ("scroll-hijack", "FIX"): "<script>addEventListener('wheel', e => { e.preventDefault() })</script>",
        }
        for expected, text in cases.items():
            with self.subTest(rule=expected[0]):
                self.assertIn(expected, self.rules(text))

    def test_ordinary_pages_stay_clean(self):
        page = ("<html lang='tr'><style>body{background:#f7faf3;color:#1b2a1f;font-family:Overpass,sans-serif}"
                "tr{border-bottom:1px solid #ccc}.a{border-left:1px solid #ddd}a{text-decoration:underline}"
                "pre{font-family:'JetBrains Mono',monospace}.c{box-shadow:0 2px 6px rgba(0,0,0,.2)}</style>"
                "<h1><span>Köşe</span> <span>Fırın</span></h1><table><tr><td>15</td><td>20</td><td>45</td></tr></table>"
                "<ol><li>1</li><li>2</li><li>3</li></ol><p>90 TL</p></html>")
        self.assertEqual(self.rules(page), set())

    def test_cards_with_icons_from_outside(self):
        cards = "<WhyCard\n icon={<Lock />} title='a' /><WhyCard icon={<Heart />} title='b' /><WhyCard icon={<Blocks />} title='c' />"
        self.assertIn(("icon-cards", "LOOK"), self.rules(cards, ".tsx"))
        same = '<Card title="a" icon="rocket">x</Card>' * 4
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "index.mdx").write_text(same, encoding="utf-8")
            self.assertIn("All 4 cards carry the same icon (rocket)", slop_check.check(folder)[1][0]["message"])
        self.assertEqual(self.rules('<Card icon="rocket">x</Card>', ".tsx"), set())

    def test_motion_that_does_not_hide_content_is_fine(self):
        for text in ("<style>@media (prefers-reduced-motion:reduce){*{animation:none}}@keyframes a{from{opacity:0}to{opacity:1}}.toast{opacity:0;animation:a 1s}</style>",
                     "<style>.menu{opacity:0;transform:translateY(4px)}</style>", "<style>h1{opacity:.9}</style>"):
            with self.subTest(text=text):
                self.assertEqual(self.rules(text), set())

    def test_layers_of_one_rule_are_one_finding(self):
        text = "<style>.a{background:\nlinear-gradient(#fff,#eee),\nlinear-gradient(#fff,#ddd)}\n.b{background:linear-gradient(#fff,#ccc)}</style>"
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "a.html").write_text(text, encoding="utf-8")
            self.assertEqual([r.get("layers", 1) for r in slop_check.check(folder)[1]], [2, 1])

    def test_glass_on_a_floating_bar_is_not_a_card(self):
        bar = ("<style>.bar{position:sticky;backdrop-filter:blur(16px);background:rgba(255,255,255,.75)}.card{background:#fff}"
               "@media (prefers-reduced-transparency:reduce){.bar{backdrop-filter:none;background:#fff}}</style>")
        self.assertEqual(self.rules(bar), {("glass", "LOOK")})
        self.assertNotIn(("glass-card", "FIX"), self.rules('<div className="sticky backdrop-blur rounded-xl p-4">x</div>', ".tsx"))

    def test_own_viewer_passes_its_own_check(self):
        viewer = slop_check.TIRED.parent / "3d" / "product-viewer.js"
        self.assertEqual(slop_check.check(viewer), (1, []))

    def test_a_reason_accepts_one_finding(self):
        text = "<style>\n/* slop-ok: ısı haritası ölçeği */\n.a{background:linear-gradient(#fff,#a00)}\n\n\n.b{background:linear-gradient(#fff,#eee)}</style>"
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "a.html").write_text(text, encoding="utf-8")
            self.assertEqual([r["line"] for r in slop_check.check(folder)[1]], [6])


class ProjectsTest(unittest.TestCase):
    DESIGN = '---\nname: "{}"\ncolors:\n  primary: "{}"\ntypography:\n  h1:\n    fontFamily: {}\n  body:\n    fontFamily: Mukta, sans-serif\n---\n'

    def test_remembers_and_avoids_past_faces(self):
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0", "UUPM_HISTORY": str(Path(folder) / "alt" / "p.json")}):
            first = projects.read_design(self.DESIGN.format("Köşe Fırın", "#A81E17", "Rokkitt"))
            self.assertEqual(first, {"name": "Köşe Fırın", "faces": ["Rokkitt", "Mukta"], "color": "#A81E17", "layout": ""})
            self.assertTrue(projects.save(first))
            self.assertEqual(projects.look_alikes(first), [])
            self.assertEqual(len(projects.look_alikes(projects.read_design(self.DESIGN.format("B", "#B3261E", "Aleo")))), 1)
            self.assertEqual(projects.used_faces("köşe fırın"), set())
            taken = ozel.fresh_typography({}, "bakery website", "Fırın 1")["Heading Font"]
            projects.save({"name": "Eski", "faces": [taken], "color": ""})
            self.assertNotEqual(ozel.fresh_typography({}, "bakery website", "Fırın 1")["Heading Font"], taken)

    def test_keeps_the_first_layout_sentence(self):
        text = self.DESIGN.format("A", "#A81E17", "Aleo") + "\n## Layout\n\nBir çizelge sayfayı taşır. Kalanı yanında.\n\n## Components\n"
        self.assertEqual(projects.read_design(text)["layout"], "Bir çizelge sayfayı taşır.")
        self.assertEqual(projects.read_design(self.DESIGN.format("A", "#fff", "Aleo") + "\n## Layout\n\n## Components\n")["layout"], "")

    def test_notices_habits_behind_different_names(self):
        self.assertEqual([projects.kind_of(f) for f in ("Barlow Semi Condensed", "Francois One", "Vollkorn", "Roboto Slab", "Yok")],
                         ["narrow", "narrow", "serif", "slab", ""])
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0", "UUPM_HISTORY": str(Path(folder) / "p.json")}):
            pages = Path(folder) / "site"
            pages.mkdir()
            self.assertEqual(projects.dividers(pages), "")
            (pages / "a.html").write_text("<style>li{border-top:2px solid #000}td{border-bottom:2px solid #000}</style>", encoding="utf-8")
            self.assertEqual(projects.dividers(pages), "lines")
            (pages / "a.html").write_text("<style>.a{border-radius:12px;border:1px solid #ccc;padding:9px}.b{border-radius:8px;box-shadow:0 1px 2px #000;padding:9px}</style>", encoding="utf-8")
            self.assertEqual(projects.dividers(pages), "cards")
            projects.save({"name": "A", "faces": ["Francois One"], "color": "", "dividers": "lines"})
            new = {"name": "B", "faces": ["Barlow Semi Condensed"], "color": "", "dividers": "lines"}
            self.assertEqual(len(projects.habits(new)), 2)
            self.assertEqual(projects.look_alikes(new), [])
            for n in range(12):
                head = ozel.fresh_typography({}, "bakery website", f"Fırın {n}")["Heading Font"]
                self.assertNotEqual(projects.kind_of(head), "narrow")
            for n in range(projects.RECENT):  # Alışkanlık yalnızca son projelerle ölçülür.
                projects.save({"name": f"S{n}", "faces": ["Vollkorn"], "color": "", "dividers": "space"})
            self.assertEqual(projects.habits(new), [])

    def test_sees_the_same_skeleton(self):
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0", "UUPM_HISTORY": str(Path(folder) / "p.json")}):
            pages = Path(folder) / "site"
            pages.mkdir()
            page = pages / "a.html"
            self.assertEqual(projects.skeleton(pages), {})
            page.write_text("<style>:root{--g:#edf3ec}body{background:var(--g)}</style><p>x</p>", encoding="utf-8")
            pale = projects.skeleton(pages)
            self.assertEqual(pale, {"ground": "pale", "picture": False})
            page.write_text("<style>body{background:#f6b3c6}</style><canvas></canvas>", encoding="utf-8")
            self.assertEqual(projects.skeleton(pages), {"ground": "color", "picture": True})
            projects.save({"name": "A", "faces": ["Aleo"], "color": "", **pale})
            self.assertEqual(len(projects.habits({"name": "B", "faces": ["Vollkorn"], "color": "", **pale})), 1)
            self.assertEqual(projects.habits({"name": "B", "faces": ["Vollkorn"], "color": "", "ground": "color", "picture": False}), [])

    def test_signature_starts_from_a_different_side(self):
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "0"}):
            texts = {ozel.signature("museum", f"Proje {n}")["signature"] for n in range(30)}
            self.assertGreater(len(texts), 20)
            self.assertEqual(ozel.signature("museum", "A"), ozel.signature("shop", "a "))
        with mock.patch.dict(os.environ, {"UUPM_ORIJINAL": "1"}):
            self.assertEqual(ozel.signature("museum", "A"), {})

    def test_off_and_broken_files_are_harmless(self):
        self.assertFalse(projects.save({"name": "x", "faces": ["y"], "color": ""}))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.json"
            path.write_text("[bozuk", encoding="utf-8")
            with mock.patch.dict(os.environ, {"UUPM_HISTORY": str(path)}):
                self.assertEqual(projects.used_faces(), set())


if __name__ == "__main__":
    unittest.main()
