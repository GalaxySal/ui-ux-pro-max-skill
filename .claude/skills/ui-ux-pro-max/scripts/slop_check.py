#!/usr/bin/env python3
"""Delivery check: look for leftover signs of a generated design in finished files.

    python scripts/slop_check.py <file or folder> [--json]

FIX  = remove it. LOOK = fine with a reason, otherwise remove it.
Accept one finding by writing `slop-ok: <reason>` in a comment on the same line or the line above.
Exit code 1 when a FIX is left. The list follows the tells that Slop Bench (daily.dev, CC BY 4.0)
measured most often, plus the house rules of this fork. A clean result does not mean a good design.
"""
import argparse
import colorsys
import json
import os
import re
import sys
from pathlib import Path

TIRED = Path(__file__).resolve().parent.parent / "data" / "ozel" / "yorgun-fontlar.txt"
SUFFIXES = {".html", ".htm", ".css", ".scss", ".less", ".astro", ".jsx", ".tsx", ".vue", ".svelte", ".js", ".ts", ".mjs", ".php", ".mdx"}
SKIP = {"node_modules", "dist", "build", "out", "vendor", "coverage", "__pycache__", ".git", ".next", ".astro", ".nuxt", ".svelte-kit"}
MARKUP = {".html", ".htm", ".astro", ".jsx", ".tsx", ".vue", ".svelte", ".php", ".mdx"}
OK_MARK = re.compile(r"slop-ok:\s*\S")
NEUTRAL = re.compile(r"\b(?:transparent|none|currentcolor|inherit|0)\b", re.I)
HEX = re.compile(r"#[0-9a-f]{3,8}\b", re.I)

# (id, severity, pattern, message)
RULES = [(name, level, re.compile(pattern, re.I | re.S), message) for name, level, pattern, message in (
    ("gradient-text", "FIX", r"background-clip\s*:\s*text|\bbg-clip-text\b", "Gradient text. Use one solid color."),
    ("eyebrow-pill", "FIX", r"<(?:span|p|div|a)\b[^>]*class(?:Name)?=[\"'][^\"']*(?:badge|pill|eyebrow|kicker|rounded-full)[^\"']*[\"'][^>]*>"
                            r"(?:(?!</?(?:h[1-6]|section|main|header|div)\b).){0,220}</(?:span|p|div|a)>\s*<h1\b",
     "Pill or small label above the headline. Remove it or put the fact in the text."),
    ("gradient", "LOOK", r"(?:linear|radial|conic)-gradient\(|\bbg-(?:gradient|linear|radial|conic)-(?:to-|\d|\[)",
     "Gradient. Keep it only if it means something: a data scale, sky, light on a real object."),
    ("glass", "LOOK", r"backdrop-filter\s*:\s*(?!none)|\bbackdrop-blur\b", "Glass effect. Only when the user or the platform asks for it."),
    ("glass-card", "FIX", r"[^{};]*(?:card|tile|feature|stat|pricing|testimonial)[^{};]*\{[^{}]*backdrop-filter\s*:\s*(?!none)"
                          r"|class(?:Name)?=[\"'](?=[^\"']*\bbackdrop-blur)(?=[^\"']*\brounded-(?:xl|2xl|3xl))(?=[^\"']*\bp-\d)(?![^\"']*\b(?:fixed|sticky|absolute)\b)[^\"']*",
     "Glass card. Glass belongs to what floats over content, such as a bar, a menu or controls on a photo. Give cards a solid surface."),
    ("glass-card", "LOOK", r"\{(?=[^{}]*backdrop-filter\s*:\s*(?!none))(?=[^{}]*border-radius)(?=[^{}]*padding)(?![^{}]*position\s*:\s*(?:fixed|sticky|absolute))[^{}]*\}",
     "Rounded glass box that does not float. If it is a card, give it a solid surface."),
    ("light-blob", "LOOK", r"(?<![-\w])filter\s*:\s*blur\(\s*(?:[4-9]\d|\d{3,})px|(?<![-\w])blur-(?:2xl|3xl|\[(?:[4-9]\d|\d{3,})px\])",
     "Blurred color blob. It only fills an empty background."),
    ("fake-liveness", "FIX", r"\b\d+\s+(?:kişi|people|users|visitors)\s+(?:şu an(?:da)?\s+|are\s+|currently\s+)*(?:bakıyor|inceliyor|görüntülüyor|viewing|looking|watching)",
     "Live viewer count. Remove it unless it comes from real data."),
    ("countdown", "LOOK", r"\bcountdown\b|geri ?sayım", "Countdown. Only for a real deadline."),
    ("lorem", "FIX", r"lorem ipsum", "Placeholder text."),
    ("custom-cursor", "FIX", r"\bcursor\s*:\s*none\b|\bcursor-none\b", "Hidden or replaced mouse pointer."),
    ("scroll-hijack", "FIX", r"addEventListener\(\s*[\"'](?:wheel|mousewheel)[\"'](?:(?!addEventListener).){0,400}preventDefault|\bfrom\s+[\"'](?:lenis|locomotive-scroll|fullpage\.js)[\"']",
     "The page takes over scrolling."),
    ("3d-cliche", "LOOK", r"\bTorusKnotGeometry\b|\biridescence\s*[:=]\s*(?:0?\.\d*[1-9]|[1-9])|<MeshDistortMaterial\b|<Sparkles\b|<Stars\b",
     "Worn-out 3D look. Show the subject itself or leave 3D out."),
    ("3d-no-poster", "FIX", r"<model-viewer\b(?![^>]*\bposter=)[^>]*>", "3D model without a poster image: the space stays empty while it loads."),
    ("3d-self-spin", "LOOK", r"<model-viewer\b[^>]*\sauto-rotate\b|\bautoRotate\s*=\s*(?:true|\{true\})", "The model turns by itself. Let the visitor turn it."),
    ("3d-foreign-model", "FIX", r"https?://[^\s\"'`]+\.(?:glb|gltf|hdr|exr)\b", "3D file on someone else's server. Host it with the project and note its license."),
    ("3d-old-api", "FIX", r"\bnew\s+THREE\.Clock\(|\bPCFSoftShadowMap\b", "Deprecated in three.js: use Timer (r183) and PCFShadowMap (r186)."),
    ("spaced-caps", "LOOK", r"\{(?=[^{}]*text-transform\s*:\s*uppercase)(?=[^{}]*letter-spacing\s*:\s*(?!-|0[;\s}]|normal))[^{}]*\}|class(?:Name)?=[\"'](?=[^\"']*\buppercase\b)(?=[^\"']*\btracking-(?:wide|\[))[^\"']*",
     "Spaced small capitals. Does the label say anything the layout does not?"),
    ("accent-word", "LOOK", r"<h1\b[^>]*>\s*[^<\s][^<]*<(?:span|em|i|mark|strong)\b|<h1\b[^>]*>\s*<(?:span|em|i|mark|strong)\b[^>]*>[^<]*</\w+>\s*[^<\s.,!?][^<]*</h1>",
     "Part of the headline is styled differently. Let the sentence do it, unless it is a title or a term."),
    ("emoji-icon", "FIX", r"<(?:h[1-4]|button|dt)\b[^>]*>\s*(?:<(?:span|i|div)\b[^>]*>\s*)?[\U0001F300-\U0001FAFF\u26A1\u2728]", "Emoji used as an icon."),
    ("ai-icon", "LOOK", r"\bimport\s*\{[^}]*\b(?:Sparkles?|Zap|Brain\w*|Rocket|Wand\w*)\b[^}]*\}\s*from\s*[\"'][^\"']*(?:lucide|heroicons|tabler|phosphor|react-icons)",
     "Sparkles, lightning, brain or rocket icon. Show the real thing or use words."),
    ("auto-carousel", "FIX", r"\bautoplay\s*:\s*(?:true|\{)|\bdata-bs-ride=|setInterval\(\s*(?:\(\)\s*=>\s*)?\{?\s*(?:next|show|go(?:To)?|change)_?(?:Next)?Slide\b",
     "Slides that change by themselves. Show the most important one, or let people move them."),
    ("self-opening-window", "FIX", r"setTimeout\((?:(?!setTimeout|\n\s*\n).){0,160}?(?:\.showModal\(|(?:open|show|set)\w*(?:Modal|Popup|Dialog|Newsletter)\w*\()|addEventListener\(\s*[\"']mouseleave[\"'](?:(?!addEventListener).){0,200}?(?:\.showModal\(|(?:open|show|set)\w*(?:Modal|Popup|Newsletter))",
     "A window that opens by itself."),
    ("placeholder-image", "FIX", r"https?://(?:picsum\.photos|placehold\.co|via\.placeholder\.com|placekitten\.com|i\.pravatar\.cc)", "Placeholder image."),
    ("stock-photo", "LOOK", r"https?://(?:images\.unsplash\.com|images\.pexels\.com|cdn\.pixabay\.com)", "Stock photo. Prefer what only this owner can show."),
    ("moving-strip", "LOOK", r"<marquee\b|@keyframes\s+[\w-]*(?:marquee|ticker)|\banimate-marquee\b", "Moving text strip. Only for short live content that can be paused."),
    ("opening-screen", "LOOK", r"(?:id|class(?:Name)?)=[\"'][^\"']*\b(?:preloader|page-loader|loading-screen|splash-screen)\b", "Screen that hides the page while it loads."),
    ("endless-video", "LOOK", r"<video\b(?=[^>]*\bautoplay)(?=[^>]*\bloop)(?![^>]*\bcontrols)[^>]*>",
     "Video that plays forever without a stop button. Let people stop it, and do not start it under reduced motion."),
    ("video-no-poster", "LOOK", r"<video\b(?=[^>]*\bautoplay)(?![^>]*\bposter)[^>]*>",
     "Video without a poster: until it loads, light text on it stands on nothing. Give it a poster and the box a background color."),
    ("changing-word", "LOOK", r"\b(?:typewriter|typed\.js|react-type-animation|TypeAnimation|FlipWords|WordRotate|(?:morph|rotat\w*|flip|cycl\w*|chang\w*)-(?:word|text)s?)\b",
     "A word in the headline keeps changing. Nobody reads the whole list; write the sentence."),
    ("bento", "LOOK", r"class(?:Name)?=[\"'][^\"']*\bbento\b", "Bento grid. Do the pieces differ in size because their content does?"),
    ("ask-instead-of-undo", "LOOK", r"(?<![\w.])(?:window\.)?confirm\(", "Asks for confirmation. Prefer doing it with an undo, unless it cannot be undone."),
)]
STRIPE = re.compile(r"\bborder-(left|right|top|inline-start|inline-end|block-start)\s*:\s*([^;}{]+)", re.I)
STRIPE_TW = re.compile(r"\bborder-(?:l|r|s|e|t)-(?:[3-9]|\[[3-9]px\])(?![\d.])")
GLOW = re.compile(r"box-shadow\s*:\s*([^;}{]+)", re.I)
FAMILY = re.compile(r"font-family\s*:\s*([^;}{]+)|fonts\.googleapis\.com/css2?\?([^\"')\s]+)", re.I)
TEXT = re.compile(r">([^<>{}]{1,40})<")
STEP = re.compile(r"^(?:adım|step)?\s*0?(\d)\s*[.)]?$", re.I)
FIGURE = re.compile(r"^[+~%$€₺]?\s?\d[\d.,]*\s?(?:[%+xkmb]|bin|mn|milyon|sn|ms|/7|/24)?\+?$", re.I)
ROOT_BACK = re.compile(r"(?<![\w.#-])(?:html|body|:root)\b[^{}]*\{([^{}]*)\}", re.I)


def _rgb(text):
    found = HEX.search(text)
    if not found:
        return None
    value = found[0][1:]
    if len(value) in (3, 4):
        value = "".join(c * 2 for c in value)
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _saturation(rgb):
    return colorsys.rgb_to_hls(*rgb)[2] if rgb else None


def _variables(texts):
    """Custom property values, so that var(--accent) can be judged."""
    values = {}
    for text in texts:
        for name, value in re.findall(r"(--[\w-]+)\s*:\s*([^;}{]+)", text):
            values.setdefault(name, value.strip())
    return values


def _resolve(value, variables, depth=0):
    if depth > 4:
        return value
    return re.sub(r"var\((--[\w-]+)[^)]*\)", lambda m: _resolve(variables.get(m[1], ""), variables, depth + 1), value)


def _tired():
    if not TIRED.is_file():
        return {}
    lines = TIRED.read_text(encoding="utf-8").splitlines()
    return {line.split("|")[0].replace(" ", "").lower(): line.split("|")[0] for line in lines if line.strip() and line[0] != "#"}


def _stripes(text, variables):
    for m in STRIPE.finditer(text):
        value = _resolve(m[2], variables)
        width = re.search(r"(\d*\.?\d+)(px|rem|em)", value)
        if not width or NEUTRAL.search(value.replace(width[0], "")):
            continue
        pixels = float(width[1]) * (1 if width[2] == "px" else 16)
        saturation = _saturation(_rgb(value))
        if pixels >= 3 and (saturation is None or saturation > .2):
            selector = text[max(text.rfind("}", 0, m.start()), 0):m.start()]
            quiet = re.search(r"blockquote|aria-current|aria-selected|\btab|\bnav", selector, re.I)
            yield m.start(), "LOOK" if quiet else "FIX"
    for m in STRIPE_TW.finditer(text):
        yield m.start(), "FIX"


def _runs(text):
    """Numbered steps and rows of big figures, judged from short texts between tags."""
    clean = re.sub(r"<(script|style|table|select|datalist|time|svg|ol)\b.*?</\1>", lambda m: " " * len(m[0]), text, flags=re.I | re.S)
    items = [(m.start(1), m[1].strip()) for m in TEXT.finditer(clean) if m[1].strip()]
    expected, start = 1, None
    for position, value in items:
        step = STEP.match(value)
        if step and int(step[1]) == expected:
            start = position if expected == 1 else start
            expected += 1
            if expected == 4:
                yield start, "numbered-steps", "Numbered steps. Keep the numbers only if the order matters."
                break
        elif step and int(step[1]) == 1:
            expected, start = 2, position
    figures = [p for p, value in items if FIGURE.match(value) and not STEP.match(value)]
    for a, b in zip(figures, figures[2:]):
        if b - a < 700:
            yield a, "stat-row", "Row of big figures. Keep it only if people act on these numbers and they are real."
            break


def _colors(text, variables):
    for m in HEX.finditer(_resolve(text, variables)):
        yield colorsys.rgb_to_hls(*_rgb(m[0]))


def _worn_palettes(text, variables):
    """Cream with terracotta, and near-black with one acid color, judged from the page background."""
    for m in ROOT_BACK.finditer(text):
        back = re.search(r"(?:^|;|\s)background(?:-color)?\s*:\s*([^;]+)", m[1])
        rgb = _rgb(_resolve(back[1], variables)) if back else None
        if not rgb:
            continue
        colors = [(h * 360, l, s) for h, l, s in _colors(text, variables)]
        if rgb[0] >= rgb[1] > rgb[2] and rgb[0] > .92 and .03 < rgb[0] - rgb[2] < .16 \
                and any(6 <= h <= 24 and .35 < l < .66 and s > .4 for h, l, s in colors):
            return m.start(1), "Cream with terracotta. Which colors are physically there in this subject?"
        if max(rgb) < .12 and any(62 <= h <= 95 and l > .4 and s > .75 for h, l, s in colors):
            return m.start(1), "Near-black with one acid color. Which colors are physically there in this subject?"
    return None


def _sameness(text):
    radii = re.findall(r"border-radius\s*:\s*([^;}{]+)", text)
    shadows = re.findall(r"box-shadow\s*:\s*([^;}{]+)", text)
    if len(radii) >= 5 and len({r.strip() for r in radii}) == 1 and len(shadows) >= 3 and len({s.strip() for s in shadows}) == 1:
        return text.index("border-radius"), "One radius and one shadow on everything. What is pressed, what only groups, what truly floats?"
    return None


ICON_CARD = re.compile(r"(?:</svg>|<i\b[^>]*></i>|<[\w.]*Icon\b[^>]*/>|[\U0001F300-\U0001FAFF\u26A1\u2728])\s*(?:</(?:div|span)>\s*){0,2}<h[2-4]\b", re.I)


PROP_CARD = re.compile(r"<(?:\w*(?:Card|Feature|Benefit|Tile)\w*)\b[^<>]*?\bicon=(?:[\"']([^\"']+)[\"']|\{\s*<?\s*([\w.]+))")


def _prop_cards(text):
    """Cards that get their icon from outside: icon="rocket", icon={<Lock />}."""
    found = [(m.start(), m[1] or m[2]) for m in PROP_CARD.finditer(text)]
    if len(found) < 3:
        return None
    if len({icon for _, icon in found}) == 1:
        return found[0][0], f"All {len(found)} cards carry the same icon ({found[0][1]}), so it says nothing. Leave it out."
    return found[0][0], "Equal cards with an icon each. Are these things really equal, and which one do people come for?"


CSS_RULE = re.compile(r"([^{};]*)\{([^{}]*)")
PASSING = re.compile(r"toast|tooltip|menu|dialog|modal|popover|dropdown|spinner|loader|ripple|ping|pulse|skeleton|::?(?:before|after|backdrop)", re.I)
CONTENT = re.compile(r"(?<![\w-])h1\b|hero|title|headline|reveal|fade|animate|scroll|section|feature", re.I)


def _hidden_until_motion(text):
    """Content that is invisible until an animation or a script shows it."""
    for m in CSS_RULE.finditer(text):
        selector, body = m[1], m[2]
        if not re.search(r"(?<![\w-])opacity\s*:\s*0(?![.\d])", body) or PASSING.search(selector) or re.search(r"(?:^|\s)(?:from|to|\d+%)\s*$", selector):
            continue
        if re.search(r"(?<![\w-])animation(?:-name)?\s*:", body) or CONTENT.search(selector) and re.search(r"(?<![\w-])(?:transform|translate)\s*:", body):
            return m.start(1) + len(selector) - len(selector.lstrip())
    m = re.search(r"\binitial=\{\{[^}]*\bopacity:\s*0(?![.\d])|\bdata-aos=", text)
    return m.start() if m else None


GLASS = re.compile(r"backdrop-filter\s*:\s*(?!none)|(?<![-\w])backdrop-blur")
MOTION = re.compile(r"@keyframes\b|\bfrom\s+[\"'](?:framer-motion|motion/react|gsap|animejs)[\"']")


def _icon_cards(text):
    places = [m.start() for m in ICON_CARD.finditer(text)]
    if len(places) >= 3 or any(re.search(r"\.map\((?:(?!\.map\().)*$", text[max(0, p - 500):p], re.S) for p in places):
        return places[0], "Equal cards with an icon on top. Are these things really equal, and which one do people come for?"
    return None


def _centered(text):
    whole = re.search(r"(?:^|[}\s,;>])(?:body|main|section)\s*\{[^{}]*text-align\s*:\s*center", text, re.I)
    if whole:
        return whole.start(), "The whole page is centered. Where does the eye land when someone looks for one fact?"
    places = [m.start() for m in re.finditer(r"text-align\s*:\s*center|\btext-center\b", text)]
    if len(places) >= 6:
        return places[0], "Almost everything is centered. Where does the eye land when someone looks for one fact?"
    return None


def check_text(text, suffix, variables, tired):
    found = [(m.start(), name, level, message) for name, level, pattern, message in RULES for m in pattern.finditer(text)]
    found += [(p, "edge-stripe", level, "Colored stripe on one edge. Show the difference with place, title or background.")
              for p, level in _stripes(text, variables)]
    for m in GLOW.finditer(text):
        value = _resolve(m[1], variables)
        if re.search(r"(?:^|,)\s*0(?:px)?\s+0(?:px)?\s+[1-9]\d+px", value) and (_saturation(_rgb(value)) or 0) > .35:
            found.append((m.start(), "glow", "FIX", "Colored glow."))
    for m in FAMILY.finditer(text):
        names = [_resolve(m[1], variables).split(",")[0]] if m[1] else re.findall(r"family=([^:&]+)", m[2])
        for name in names:
            face = tired.get(re.sub(r"[\s+\"'_-]|%20", "", name).lower())
            if face:
                found.append((m.start(), "tired-font", "FIX", f"{face} is on the worn-out list. Fine only in a platform app or when the project chose it."))
    if not re.search(r"prefers-color-scheme|color-scheme\s*:\s*light", text):
        for m in ROOT_BACK.finditer(text):
            back = re.search(r"(?:^|;|\s)background(?:-color)?\s*:\s*([^;]+)", m[1])
            rgb = _rgb(_resolve(back[1], variables)) if back else None
            if rgb and max(rgb) < .2:
                found.append((m.start(1), "always-dark", "LOOK", "Always dark. Needs a reason: used in the dark, or images come first."))
                break
    for name, judge in (("worn-palette", lambda t: _worn_palettes(t, variables)), ("sameness", _sameness), ("centered", _centered)):
        hit = judge(text)
        if hit:
            found.append((hit[0], name, "LOOK", hit[1]))
    hidden = _hidden_until_motion(text)
    if hidden is not None:
        found.append((hidden, "hidden-until-motion", "LOOK", "Content stays invisible until it has moved in. Show it at once and let motion be extra."))
    if suffix in MARKUP:
        hit = _icon_cards(text) or _prop_cards(text)
        if hit:
            found.append((hit[0], "icon-cards", "LOOK", hit[1]))
        found += [(p, name, "LOOK", message) for p, name, message in _runs(text)]
        if len(re.findall(r"<details\b", text, re.I)) >= 3 and re.search(r"sık(?:ça)? sorulan|\bfaq\b|frequently asked", text, re.I):
            found.append((text.lower().find("<details"), "faq", "LOOK", "FAQ accordion. Did the brief ask for it?"))
        if re.search(r"<html\b(?![^>]*\blang=)", text, re.I):
            found.append((text.lower().find("<html"), "no-lang", "FIX", "Set lang on <html>; capital letters and hyphenation depend on it."))
    if re.search(r"lang=[\"']tr", text) or re.search(r"[ığşİĞŞ]", text):
        found += [(m.start(), "turkish-case", "LOOK", "Turkish text: use toLocaleUpperCase('tr') / toLocaleLowerCase('tr'), otherwise i and ı go wrong.")
                  for m in re.finditer(r"\.to(?:Upper|Lower)Case\(\)", text)]
    return found


def project_files(target):
    """Text of the finished files, without dependencies, builds and tests."""
    target = Path(target)
    if target.is_file():
        files = [target]
    else:
        files = sorted(Path(folder) / name for folder, folders, names in os.walk(target)
                       if not folders.__setitem__(slice(None), [f for f in folders if f not in SKIP and f[0] != "."])
                       for name in names if Path(name).suffix.lower() in SUFFIXES and not re.search(r"\.(?:min|test|spec)\.", name))
    return {path: path.read_text(encoding="utf-8", errors="replace") for path in files if path.stat().st_size < 1_500_000}


def check(target):
    texts = project_files(target)
    variables, tired, results = _variables(texts.values()), _tired(), []
    for path, text in texts.items():
        lines = text.split("\n")
        seen, blocks = set(), {}
        for position, name, level, message in sorted(check_text(text, path.suffix.lower(), variables, tired)):
            line = text.count("\n", 0, max(position, 0)) + 1
            if (name, line) in seen or any(OK_MARK.search(lines[i]) for i in (line - 1, line - 2) if 0 <= i < len(lines)):
                continue
            seen.add((name, line))
            result = {"level": level, "rule": name, "file": str(path), "line": line, "message": message}
            if name in ("gradient", "glass"):  # Layers of one rule are one finding.
                block = (name, max(text.rfind("{", 0, position), text.rfind("<", 0, position)))
                if block in blocks:
                    blocks[block]["layers"] = blocks[block].get("layers", 1) + 1
                    continue
                blocks[block] = result
            results.append(result)
    whole = "\n".join(texts.values())
    glass = next(((p, m) for p, t in texts.items() for m in [GLASS.search(t)] if m), None)
    if glass and "prefers-reduced-transparency" not in whole:
        path, m = glass
        results.append({"level": "LOOK", "rule": "glass-without-solid", "file": str(path), "line": texts[path].count("\n", 0, m.start()) + 1,
                        "message": "Glass without a solid version for prefers-reduced-transparency. Not every browser knows it, so keep the glass at least 70% opaque too."})
    first = next(((p, m) for p, t in texts.items() for m in [MOTION.search(t)] if m), None)
    if first and not re.search(r"prefers-reduced-motion|useReducedMotion|reducedMotion|\bmotion-(?:reduce|safe):", whole):
        path, m = first
        results.append({"level": "FIX", "rule": "no-reduced-motion", "file": str(path), "line": texts[path].count("\n", 0, m.start()) + 1,
                        "message": "The project moves things but never checks prefers-reduced-motion."})
    return len(texts), results


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("target")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    if not Path(args.target).exists():
        parser.error(f"not found: {args.target}")
    count, results = check(args.target)
    fixes = sum(r["level"] == "FIX" for r in results)
    if args.json:
        print(json.dumps({"files": count, "results": results}, ensure_ascii=False, indent=2))
    else:
        for r in sorted(results, key=lambda r: r["level"]):
            print(f"{r['level']:4} {r['file']}:{r['line']}  {r['rule']}: {r['message']}")
        print(f"{count} files, {fixes} to fix, {len(results) - fixes} to look at. Clean does not mean good: look at the screen too.")
        design = Path(args.target) / "DESIGN.md"
        if design.is_file():
            print(f'Then compare with your earlier projects: python scripts/projects.py save "{design}"')
    return 1 if fixes or not count else 0


if __name__ == "__main__":
    raise SystemExit(main())
