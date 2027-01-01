#!/usr/bin/env python3
"""Fork katmanı: orijinal CSV'lere dokunmadan sonuçları özelleştirir.

- Türkçe harfleri eksik veya fazla kullanılmış yazı tipleri elenir, data/ozel/yazi-ciftleri.csv eklenir.
- Tasarım sistemi sabit bir yazı çifti vermez: proje adına göre data/ozel/yazi-havuzu.txt içinden değişen adaylar gelir.
- Platform tasarım dilleri (Apple, Fluent, Material) kendi uygulamasında veya adıyla istenince serbesttir.
- Yorgun stiller (cam, aurora, neumorfizm...) yalnızca istekte adı geçerse önerilir.
- Koyu tema yalnızca istenince veya konusu gerektirince gelir (DARK_OK).
- İstatistik şeridi, süs numarası, gereksiz SSS, geçiş ve parıltı önerileri ayıklanır.
  Seçim ölçüme dayanır: Slop Bench, daily.dev, CC BY 4.0, github.com/dailydotdev/slop-bench
- Orijinalde olmayan stack'ler (Solid 2, vanilla JavaScript) data/ozel/stacks/ içinden eklenir.
- Mavi-mor ana renkli paletlerin yerini aynı ürünün data/ozel/paletler.csv satırı alır.

UUPM_ORIJINAL=1 katmanı kapatır ve orijinal davranışı verir.
"""
import colorsys
import csv
import hashlib
import json
import os
import re
from functools import lru_cache
from pathlib import Path

import projects

DIR = Path(__file__).parent.parent / "data" / "ozel"
# Çince, Arapça gibi yazılar için gereken çiftler; Türkçe harf aranmaz.
OTHER_SCRIPTS = ("Noto Serif JP", "Noto Sans JP", "Noto Sans KR", "Noto Serif TC", "Noto Sans TC",
                 "Noto Sans SC", "Noto Naskh Arabic", "Noto Sans Arabic", "Noto Sans Thai", "Noto Sans Hebrew")


# Stil adı -> istekte geçerse stili serbest bırakan sözler. "glasses shop" cam efekti istemez.
_GLASS = r"glass ?morph|glassy|frosted|glass (?:ui|effect|style|look|cards?|panels?)|cam efekt|buzlu cam"
_NO_LIGHT = r"\b(?:without|no|avoid|not)\b[^,.]{0,12}\blight\b|açık (?:tema|mod) (?:olmasın|istemiyorum)"
RESTRICTED = {
    "Glassmorphism": _GLASS,
    "Liquid Glass": r"liquid glass|sıvı cam",
    "Aurora UI": r"aurora",
    "Gradient Mesh / Aurora Evolved": r"aurora|gradient mesh|mesh gradient",
    "Neumorphism": r"neumorph|nömorf",
    "Neumorphism (Mobile)": r"neumorph|nömorf",
    "Soft UI Evolution": r"soft ui",
    "Claymorphism": r"claymorph|clay (?:ui|style)",
    "Claymorphism (Mobile)": r"claymorph|clay (?:ui|style)",
    "AI-Native UI": r"ai[- ]native",
    "Bento Box Grid": r"bento",
    "Spatial UI (VisionOS)": r"spatial|vision ?os",
    "Cyberpunk UI": r"cyber ?punk|siber ?punk|neon",
    "Cyberpunk Mobile HUD": r"cyber ?punk|siber ?punk|neon|\bhud\b",
    "Dark Mode (OLED)": rf"dark|oled|night mode|midnight|koyu|karanlık|{_NO_LIGHT}",
}
# Karanlıkta kullanılan veya görüntünün öne çıkması gereken ürünler.
DARK_OK = frozenset((
    "Gaming", "Arcade & Retro Game", "Music Streaming", "Video Streaming/OTT", "Theater/Cinema",
    "Music Creation & Beat Maker", "Photo Editor & Filters", "Short Video Editor", "Photography Studio",
    "Space Tech / Aerospace", "Earth Observation / Satellite Imagery Viewer", "Sleep Tracker",
    "White Noise & Ambient Sound"))
ALLOWED = {"Spatial Computing OS / App": {"Spatial UI (VisionOS)"}}
# Yorgun stil çıkınca boş kalan ürünler için.
INSTEAD = {
    "E-commerce Luxury": "Editorial Grid / Magazine + Exaggerated Minimalism",
    "Smart Home/IoT Dashboard": "Data-Dense Dashboard + Flat Design",
    "Beauty/Spa/Wellness Service": "Nature Distilled + Organic Biophilic",
    "Luxury/Premium Brand": "Editorial Grid / Magazine + Minimalism & Swiss Style",
    "Wedding/Event Planning": "Editorial Grid / Magazine + Organic Biophilic",
    "Personal Finance Tracker": "Flat Design + Data-Dense Dashboard",
    "Meditation & Mindfulness": "Nature Distilled + E-Ink / Paper",
    "Weather App": "Flat Design + Organic Biophilic",
    "Parenting & Baby Tracker": "Flat Design + Nature Distilled",
    "AI Photo & Avatar Generator": "Bauhaus + Vibrant & Block-based",
    "Couple & Relationship App": "Nature Distilled + Flat Design",
    "Period & Cycle Tracker": "Nature Distilled + Flat Design",
}
# Slop Bench'te bu aracın sayfalarında en sık görülen izler.
AVOID = ("Stat banner row unless the brief supplies those exact numbers", "Numbered 1-2-3 steps unless order matters",
         "FAQ accordion nobody asked for", "Gradient backgrounds or gradient text", "Colored glows",
         "Pill badge above the headline", "Colored stripe on card edges", "Frosted glass panels unless requested",
         "Secondary labels that repeat what the layout already shows",
         "Live viewer counts, fake countdowns and mockups with invented data")
_TIRED_WORDS = re.compile(r"purple|violet|indigo|gradient|neon|glow|blur|glass|aurora|counter animation|\bblue\b", re.I)


def _rows(name):
    with open(DIR / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@lru_cache(maxsize=None)
def _names(name):
    with open(DIR / name, encoding="utf-8") as f:
        return frozenset(line.split("|")[0].strip() for line in f if line.strip() and not line.startswith("#"))


def blue_violet(color):
    """Doygun mavi, çivit veya mor mu?"""
    try:
        r, g, b = (int(color.strip().lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return False
    hue, _, saturation = colorsys.rgb_to_hls(r, g, b)
    return saturation > .25 and 200 <= hue * 360 <= 295


def font_ok(family):
    return family in _names("turkce-fontlar.txt") and family not in _names("yorgun-fontlar.txt")


def _typography(rows):
    kept = [r for r in rows if r["Heading Font"] in OTHER_SCRIPTS
            or font_ok(r["Heading Font"]) and font_ok(r["Body Font"])]
    return _rows("yazi-ciftleri.csv") + kept


def _colors(rows):
    own = {r["Product Type"]: r for r in _rows("paletler.csv")}
    # Orijinal yeni bir mavi-mor palet eklerse karşılığı yazılana kadar listeye girmez.
    return [own.get(r["Product Type"], r) if blue_violet(r["Primary"]) else r for r in rows
            if not blue_violet(r["Primary"]) or r["Product Type"] in own]


def _google_fonts(rows):
    return [r for r in rows if font_ok(r["Family"]) or r["Family"] in OTHER_SCRIPTS]


def style_requested(style, query):
    """İstek bu yorgun stili adıyla çağırıyor mu?"""
    return bool(re.search(RESTRICTED[style], (query or "").replace("I", "ı").replace("İ", "i").lower()
                          if re.search("[ışğİ]", query or "") else (query or "").lower()))


def style_ok(row, query):
    style = row.get("Style Category", "")
    return style not in RESTRICTED or style_requested(style, query)


# Platformun kendi tasarım dili kendi evinde klişe değildir.
# Ad -> (stil, sistemi adıyla çağıran sözler, yalnızca uygulamada sayılan sözler, yazı, yazının notu)
PLATFORMS = {
    "apple": ("Apple Native Experience",
              r"\b(?:swiftui|uikit|appkit|cupertino|apple (?:hig|native|design|human interface)|human interface guidelines)\b",
              r"\b(?:ios|ipados|macos|watchos|tvos|visionos|iphone|ipad)\b", "system-ui",
              "San Francisco through the platform's system font; do not bundle or download the files"),
    "fluent": ("Fluent 2", r"\b(?:fluent (?:2|ui|design|system)|winui|mica|acrylic material)\b",
               r"\bwindows (?:1[01]|app|desktop|native)\b", "Segoe UI Variable",
               "Comes with Windows 11; elsewhere fall back to the platform's own font, do not ship the file"),
    "material": ("Material 3 Expressive (Mobile)",
                 r"\b(?:material (?:design|3|you|ui|expressive)|m3 expressive|mui|jetpack compose|wear os)\b",
                 r"\bandroid\b", "Roboto Flex",
                 "Material default. Generate the color roles from the product's own seed color, not the baseline purple"),
}


def platform(query):
    """(ad, sistem adıyla mı istendi) veya `None`. Tanıtım sitesi, uygulaması iOS için olsa da platform sayılmaz."""
    query = query or ""
    if os.environ.get("UUPM_ORIJINAL") == "1":
        return None
    site = bool(_LANDING.search(strip_not_landing(query)))
    for name, (_, named, native, *_rest) in PLATFORMS.items():
        if re.search(named, query, re.I) and not (site and name == "apple"):
            return name, True
    if not site:
        for name, (_, _named, native, *_rest) in PLATFORMS.items():
            if re.search(native, query, re.I):
                return name, False
    return None


def requested_styles(query):
    if os.environ.get("UUPM_ORIJINAL") == "1":
        return []
    found = platform(query)
    if found and found[1]:
        return [PLATFORMS[found[0]][0]]
    if re.search(_NO_LIGHT, query or "", re.I):
        return ["Dark Mode (OLED)"]
    return [s for s in ("Liquid Glass", *RESTRICTED) if s != "Dark Mode (OLED)" and style_requested(s, query)][:1]


def style_filter(domain, query, other=None):
    """Arama sonuçlarını sıralamadan sonra eleyen süzgeç; `other` orijinalin kendi süzgecidir."""
    if domain != "style" or os.environ.get("UUPM_ORIJINAL") == "1":
        return other
    return lambda row: style_ok(row, query) and (other is None or other(row))


def prefer_light(category, wants_dark, query=""):
    no_light = re.search(_NO_LIGHT, query or "", re.I)
    return not wants_dark and not no_light and category not in DARK_OK and os.environ.get("UUPM_ORIJINAL") != "1"


def _styles_for(text, product, sep):
    allowed = ALLOWED.get(product, set()) | ({"Dark Mode (OLED)"} if product in DARK_OK else set())
    kept = [s.strip() for s in text.split(sep) if s.strip() and (s.strip() not in RESTRICTED or s.strip() in allowed)]
    return f" {sep.strip()} ".join(kept)


def _drop(text, sep, fallback):
    return sep.join(c.strip() for c in text.split(sep.strip()) if c.strip() and not _TIRED_WORDS.search(c)) or fallback


def _reasoning(rows):
    out = []
    for r in rows:
        r, product = dict(r), r["UI_Category"]
        r["Style_Priority"] = _styles_for(r["Style_Priority"], product, "+") or INSTEAD.get(product, "Minimalism & Swiss Style + Flat Design")
        rules = json.loads(r["Decision_Rules"] or "{}")
        rules = {k: [a for a in (v if isinstance(v, list) else [v]) if a not in ("style:glassmorphism", "style:liquid-glass")]
                 for k, v in rules.items()}
        r["Decision_Rules"] = json.dumps({k: v for k, v in rules.items() if v})
        r["Key_Effects"] = _drop(r["Key_Effects"], " + ", "State changes only")
        r["Color_Mood"] = _drop(r["Color_Mood"], " + ", "Colors taken from the product itself")
        avoid = [c.strip() for c in r["Anti_Patterns"].split("+") if c.strip()]
        if product not in DARK_OK:
            avoid = [c for c in avoid if not c.lower().startswith("light mode")]
            if not any("dark mode" in c.lower() for c in avoid):
                avoid.append("Dark mode by default")
        r["Anti_Patterns"] = " + ".join(avoid + list(AVOID))
        out.append(r)
    return out


# Genel font aramaları boş dönmesin diye tabloda duran sözler; sonuçta gösterilmez.
_SEARCH_ONLY = " general heading font body font typography pairing"

# İstek bir tanıtım sayfası değil de ekran istiyorsa. Sıra önemli: ilk eşleşen kazanır.
_LANDING = re.compile(r"\b(?:landing|marketing|home ?page|web ?site|waitlist|coming soon|app store)\b"
                      r"|tanıtım|açılış sayfası|web sitesi|ana sayfa", re.I)
_NOT_LANDING = re.compile(r"\b(?:not|no|without)\b (?:an? )?(?:landing|marketing|home)(?: ?page)?"
                          r"|(?:tanıtım|açılış)(?: sayfası)? (?:değil|olmasın|istemiyorum)", re.I)
SCREENS = (
    (re.compile(r"\b(?:log ?in|sign ?in|sign ?up|register|registration form|settings|preferences|checkout|onboarding)\b"
                r"|\bgiriş (?:ekranı|sayfası)|\bkayıt (?:ekranı|formu|sayfası)|\bayar(?:lar)?\b|\bödeme (?:ekranı|sayfası)", re.I), {
        "Pattern Name": "Form Screen",
        "Section Order": "What this screen is for (one line) > Fields in the order people know the answers > "
                         "Problem and fix next to the field > One main action",
        "Primary CTA Placement": "Directly after the last field",
        "Color Strategy": "Neutral surface; color only for the main action, focus and errors",
        "Conversion Optimization": "Fewest fields that still do the job. Keep what was typed when something fails.",
    }),
    (re.compile(r"\b(?:dashboards?|monitoring|control room|admin|analytics|status board|kitchen display)\b"
                r"|\bpano(?:su|lar|ları)?\b|\bpanel(?:i|ler|leri)?\b|\bgösterge", re.I), {
        "Pattern Name": "Dashboard Screen",
        "Section Order": "What needs attention now > Main table or chart > Detail of the selected item > Filters and time range",
        "Primary CTA Placement": "Next to the item it acts on; no marketing hero",
        "Color Strategy": "Neutral surfaces; status colors only for status, always with text or shape",
        "Conversion Optimization": "Answer the user's first question without scrolling. Show a number only if someone acts on it.",
    }),
    (re.compile(r"\b(?:apps?|application|editor|ide|tool|tracker|system|software|client|player|manager|planner|calculator)\b"
                r"|\buygulama(?:sı|ları)?\b|\beditör(?:ü|ler)?\b|\barac?(?:ı|ç)\b|\bprogram(?:ı)?\b|\bsistem(?:i)?\b|\btakip", re.I), {
        "Pattern Name": "App Screen",
        "Section Order": "The thing the user works on > Actions on it > Navigation to the rest > Empty and error states",
        "Primary CTA Placement": "Beside the content it changes; no marketing hero",
        "Color Strategy": "Neutral surfaces; one color for the main action and the current place",
        "Conversion Optimization": "Open where the user left off. The most frequent action takes one step.",
    }),
)


def strip_not_landing(query):
    """"not a landing page" sözü aramada tanıtım sayfası gibi okunmasın."""
    if os.environ.get("UUPM_ORIJINAL") == "1":
        return query
    return " ".join(_NOT_LANDING.sub(" ", query or "").split()) or query


def screen_pattern(query):
    """İstek bir uygulama ekranıysa onun düzeni, tanıtım sayfasıysa `None`."""
    query = query or ""
    if os.environ.get("UUPM_ORIJINAL") == "1":
        return None
    rest = strip_not_landing(query)
    if _LANDING.search(rest):
        return None
    found = next((pattern for words, pattern in SCREENS if words.search(rest)), None)
    return found or (SCREENS[-1][1] if rest != query else None)


def finish(domain, rows):
    """Sonuçları aramadan sonra düzeltir; ürünleri önce düzeltmek eşleşmeyi bozar."""
    if os.environ.get("UUPM_ORIJINAL") == "1":
        return rows
    if domain == "typography":
        return [{k: v.replace(_SEARCH_ONLY, "") if isinstance(v, str) else v for k, v in r.items()} for r in rows]
    if domain != "product":
        return rows
    out = []
    for r in rows:
        r, product = dict(r), r["Product Type"]
        r["Primary Style Recommendation"] = (_styles_for(r["Primary Style Recommendation"], product, "+")
                                             or INSTEAD.get(product, "Minimalism & Swiss Style + Flat Design"))
        r["Secondary Styles"] = _styles_for(r["Secondary Styles"], product, ",") or "Flat Design"
        r["Color Palette Focus"] = _drop(r["Color Palette Focus"], " + ", "Colors taken from the product itself")
        out.append(r)
    return out


def _landing(rows):
    """İçeriği uydurmaya iten bölümler çıkar; konusu SSS olan sayfa dışında SSS de."""
    out = []
    for r in rows:
        r = dict(r)
        parts = [p.strip() for p in r["Section Order"].split(">")]
        if "FAQ" not in r["Pattern Name"]:
            parts = [p for p in parts if not re.fullmatch(r"FAQ( section)?", p)]
        parts = [p for p in parts if not re.match(r"Social proof", p, re.I)]
        parts = [re.sub(r"(Testimonials carousel|Tailored testimonials|Reviews/ratings|Client Logos|Proof \([^)]*\))",
                        r"\1 [only real ones; otherwise leave out]", p) for p in parts]
        r["Section Order"] = " > ".join(parts)
        r["Color Strategy"] = " ".join(s for s in re.split(r"(?<=\.) ", r["Color Strategy"])
                                       if not re.search(r"dark mode|dark background|neon|glass|gradient", s, re.I)) \
            or "One brand color, used flat."
        out.append(r)
    return out


# Stack adı -> (güncel sürüm, veride yazan sürüm, istekteki yazılışı)
STACKS = {"solid": ((2,), "solid 2.0.x", r"solid(?:\.?js)?"),
          "vanilla-js": (None, "vanilla-js current", None),
          "product-3d": (None, "product-3d current", None)}


def add_stacks(config, versions, applicability, query_names):
    """Fork'un stack'lerini orijinal tablolara ekler."""
    if os.environ.get("UUPM_ORIJINAL") == "1":
        return
    for name, (version, applies, query_name) in STACKS.items():
        config[name] = {"file": f"ozel/stacks/{name}.csv"}
        applicability[name] = applies
        if version:
            versions[name], query_names[name] = version, query_name


# İstek yazının türünü söylüyorsa o tür; söylediği tür havuzda yoksa arama sonucu kalır.
_KINDS = (("slab", r"\bslab\b"), ("narrow", r"\b(?:condensed|narrow)\b|\bdar (?:yazı|harf)"),
          ("sans", r"\bsans\b|\btırnaksız\b"), ("serif", r"\bserif\b|\btırnaklı\b"))
_KEEP_FONTS = re.compile(r"\b(?:mono|monospace|terminal|typewriter|pixel|8-?bit|gothic|blackletter|handwrit\w*|dyslexi\w*"
                         r"|low vision|kids?|child\w*|daktilo|piksel|gotik|el yazısı|çocuk\w*|disleksi)\b", re.I)

# Bilgi aranan ve form doldurulan yerlerde başlık da sakin ve okunaklı kalır.
_READ_FIRST = re.compile(r"\b(?:portal|docs?|documentation|status page|patient|health\w*|medical|clinic|hospital|government"
                         r"|municipal\w*|tax|insurance|bank\w*|belge\w*|hasta\w*|sağlık|klinik|belediye|devlet|vergi|sigorta|banka\w*)\b", re.I)


@lru_cache(maxsize=1)
def _pool():
    pool = {}
    with open(DIR / "yazi-havuzu.txt", encoding="utf-8") as f:
        for line in f:
            if line.strip() and not line.startswith("#"):
                kind, family, weights = line.strip().split("|")
                if font_ok(family):
                    pool.setdefault(kind, []).append((family, weights))
    return pool


# İmza için bakış yerleri. Aynı konu herkese aynı ilk fikri verir (oyun -> yol, fiyat -> hesap fişi, ay -> takvim);
# proje adı farklı bir yerden başlatır. Hazır fikir değil, konuya sorulacak sorulardır.
ANGLES = (
    "what a hand does with it", "the tool someone who works there reaches for first", "the mistake people make most",
    "what it looks like cut open or taken apart", "the marks it leaves behind", "how it changes with age or use",
    "the smallest thing anyone counts in it", "the first question asked at the counter", "what an expert checks before trusting it",
    "how it is packed, carried or stored", "what is agreed and what is still argued about", "what happens before anyone arrives",
    "two things people always put side by side", "what limits it: weight, heat, time, room or law",
    "who else is involved without being seen", "the moment it goes from not ready to ready",
)


def signature(query, project_name=None):
    """İmza aramaya başlanacak iki yer; aynı proje hep aynısını alır."""
    if os.environ.get("UUPM_ORIJINAL") == "1":
        return {}
    seed = hashlib.sha256(("imza " + (project_name or query or "").strip().casefold()).encode("utf-8")).digest()
    first = seed[0] % len(ANGLES)
    second = (first + 1 + seed[1] % (len(ANGLES) - 1)) % len(ANGLES)
    return {"signature": f"Look at the subject from two sides: {ANGLES[first]}; {ANGLES[second]}. "
                         "Write three ideas and leave out the one that came first. Show the chosen one large on the first screen."}


def fresh_typography(row, query, project_name=None):
    """Sabit çift yerine her projeye farklı adaylar; aynı proje hep aynısını alır.

    Konudan yazı tipi türetmek (kahveci -> sıcak slab) klişe ürettiği için seçim konuya bakmaz.
    Asıl kararı ajan verir: adaylar yalnızca başlangıçtır.
    """
    query = query or ""
    if (os.environ.get("UUPM_ORIJINAL") == "1" or _KEEP_FONTS.search(query)
            or row.get("Heading Font") in OTHER_SCRIPTS):
        return row
    found = platform(query)
    if found:
        face, note = PLATFORMS[found[0]][3:]
        url = "https://fonts.googleapis.com/css2?family=Roboto+Flex:wght@400;500;700&display=swap" if found[0] == "material" else ""
        return {
            "Font Pairing Name": f"{face} (platform)", "Category": "platform system font",
            "Heading Font": face, "Body Font": face, "Mood/Style Keywords": note,
            "Best For": "Apps that follow the platform's own design system",
            "Google Fonts URL": url, "CSS Import": f"@import url('{url}');" if url else "",
            "Tailwind Config": f"fontFamily: {{ heading: ['{face}', 'system-ui', 'sans-serif'], body: ['{face}', 'system-ui', 'sans-serif'] }}",
        }
    seed = hashlib.sha256((project_name or query).strip().casefold().encode("utf-8")).digest()
    # Başka projelerde kullanılan yazılar yeniden önerilmez; tür tükenirse kural gevşer.
    taken = projects.used_faces(project_name)
    pool = {kind: [f for f in faces if f[0] not in taken] or faces for kind, faces in _pool().items()}
    bodies = pool["body"]
    kinds = [k for k in pool if k != "body"]
    asked = next((k for k, words in _KINDS if re.search(words, query, re.I)), None)
    if screen_pattern(query) or _READ_FIRST.search(query):
        asked = asked or "sans"  # Her gün çalışılan ekran okunaklı ve sade kalır.
    first = kinds.index(asked) if asked else seed[0] % len(kinds)
    order = kinds[first:] + kinds[:first]
    if not asked:  # Son projelerin başlık türü sona kalır.
        worn = projects.recent_kinds(project_name)
        order.sort(key=lambda kind: kind in worn)
    heads = [(kind, *pool[kind][int.from_bytes(seed[2 + 2 * i:4 + 2 * i], "big") % len(pool[kind])])
             for i, kind in enumerate(order)]
    others = []
    for step in range(len(bodies)):
        candidate = bodies[(int.from_bytes(seed[20:22], "big") + step * 7) % len(bodies)]
        if candidate[0] not in {h[1] for h in heads}:
            others.append(candidate)
        if len(others) == 3:
            break
    body = others[0]
    kind, head, weights = heads[0]
    families = "&".join(f"family={name.replace(' ', '+')}:wght@{w}" for name, w in ((head, weights), body))
    url = f"https://fonts.googleapis.com/css2?{families}&display=swap"
    generic = "serif" if kind in ("serif", "slab") else "sans-serif"
    return {
        "Font Pairing Name": f"{head} + {body[0]}", "Category": f"{kind} + sans",
        "Heading Font": head, "Body Font": body[0],
        "Mood/Style Keywords": "Starting point, not a decision. Keep a face only if letters like it already exist around the subject",
        "Best For": "Compare headings " + ", ".join(f"{name} ({k})" for k, name, _ in heads[1:])
                    + "; body " + ", ".join(name for name, _ in others[1:]),
        "Google Fonts URL": url, "CSS Import": f"@import url('{url}');",
        "Tailwind Config": f"fontFamily: {{ heading: ['{head}', '{generic}'], body: ['{body[0]}', 'sans-serif'] }}",
    }


def _styles(rows):
    """Yorgun stil adıyla istenince de eski tarifle gelmez; kaynak satırın kalan sütunları korunur."""
    own = {r["Style Category"]: {k: v for k, v in r.items() if v} for r in _rows("stil-tarifleri.csv")}
    return [{**r, **own[r["Style Category"]]} if r["Style Category"] in own else _without_worn(r) for r in rows]


# Kendi dönemini canlandıran stillerde ışıma konunun parçasıdır.
PERIOD = frozenset(("Retro-Futurism", "Vaporwave", "Y2K Aesthetic", "HUD / Sci-Fi FUI", "Cyberpunk Mobile HUD", "Liquid Glass",
                    "Apple Native Experience"))
_RECIPE = ("Keywords", "Secondary Colors", "Effects & Animation", "AI Prompt Keywords", "CSS/Technical Keywords",
           "Implementation Checklist", "Design System Variables")
_WORN = re.compile(r"glass|frosted|backdrop|blurview|light blob|ambient blob|blob oscillation|glow|gradient text|background-clip|aurora"
                   r"|#6366F1|#8B5CF6|#7C3AED|#A78BFA|border-left color", re.I)


def _without_worn(row):
    """Adı başka olan stillerin tarifindeki cam, ışıma ve mor parçalarını çıkarır."""
    if row["Style Category"] in PERIOD:
        return row
    row = dict(row)
    for column in _RECIPE:
        text = row.get(column) or ""
        if _WORN.search(text):
            parts = re.split(r"([,;]\s+(?![^(]*\)))", text)
            kept = [p for p in parts[::2] if not _WORN.search(p)]
            row[column] = ", ".join(p.strip() for p in kept if p.strip()) or text if kept else ""
    return row


RULES = {"styles.csv": _styles, "ui-reasoning.csv": _reasoning, "landing.csv": _landing,
         "typography.csv": _typography, "colors.csv": _colors, "google-fonts.csv": _google_fonts}


def apply(filepath, rows):
    """`filepath` tablosunun özelleştirilmiş satırları."""
    path = Path(filepath)
    rule = RULES.get(path.name)
    if not rule or not rows or path.parent != DIR.parent or not DIR.is_dir() or os.environ.get("UUPM_ORIJINAL") == "1":
        return rows
    return rule(rows)
