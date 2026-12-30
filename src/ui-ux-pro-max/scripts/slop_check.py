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
SUFFIXES = {".html", ".htm", ".css", ".scss", ".less", ".astro", ".jsx", ".tsx", ".vue", ".svelte", ".js", ".ts", ".mjs", ".php"}
SKIP = {"node_modules", "dist", "build", "out", "vendor", "coverage", "__pycache__", ".git", ".next", ".astro", ".nuxt", ".svelte-kit"}
MARKUP = {".html", ".htm", ".astro", ".jsx", ".tsx", ".vue", ".svelte", ".php"}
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
    ("ask-instead-of-undo", "LOOK", r"(?<![\w.])(?:window\.)?confirm\(", "Asks for confirmation. Prefer doing it with an undo, unless it cannot be undone."),
)]
STRIPE = re.compile(r"\bborder-(left|right|top|inline-start|inline-end|block-start)\s*:\s*([^;}{]+)", re.I)
STRIPE_TW = re.compile(r"\bborder-(?:l|r|s|e|t)-(?:[3-9]|\[[3-9]px\])(?![\d.])")
GLOW = re.compile(r"box-shadow\s*:\s*([^;}{]+)", re.I)
FAMILY = re.compile(r"font-family\s*:\s*([^;}{]+)|fonts\.googleapis\.com/css2?\?([^\"')\s]+)", re.I)
TEXT = re.compile(r">([^<>{}]{1,40})<")
STEP = re.compile(r"^(?:adım|step)?\s*0?(\d)\s*[.)]?$", re.I)
FIGURE = re.compile(r"^[+~%$€₺]?\s?\d[\d.,]*\s?(?:[%+xkmb]|bin|mn|milyon|sn|ms|/7|/24)?\+?$", re.I)
ROOT_BACK = re.compile(r"(?:^|[}\s,;>])(?:html|body|:root)\b[^{}]*\{([^{}]*)\}", re.I)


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
    if suffix in MARKUP:
        found += [(p, name, "LOOK", message) for p, name, message in _runs(text)]
        if len(re.findall(r"<details\b", text, re.I)) >= 3 and re.search(r"sık(?:ça)? sorulan|\bfaq\b|frequently asked", text, re.I):
            found.append((text.lower().find("<details"), "faq", "LOOK", "FAQ accordion. Did the brief ask for it?"))
        if re.search(r"<html\b(?![^>]*\blang=)", text, re.I):
            found.append((text.lower().find("<html"), "no-lang", "FIX", "Set lang on <html>; capital letters and hyphenation depend on it."))
    if re.search(r"lang=[\"']tr", text) or re.search(r"[ığşİĞŞ]", text):
        found += [(m.start(), "turkish-case", "LOOK", "Turkish text: use toLocaleUpperCase('tr') / toLocaleLowerCase('tr'), otherwise i and ı go wrong.")
                  for m in re.finditer(r"\.to(?:Upper|Lower)Case\(\)", text)]
    return found


def check(target):
    target = Path(target)
    if target.is_file():
        files = [target]
    else:
        files = sorted(Path(folder) / name for folder, folders, names in os.walk(target)
                       if not folders.__setitem__(slice(None), [f for f in folders if f not in SKIP])
                       for name in names if Path(name).suffix.lower() in SUFFIXES and ".min." not in name)
    texts = {path: path.read_text(encoding="utf-8", errors="replace") for path in files if path.stat().st_size < 1_500_000}
    variables, tired, results = _variables(texts.values()), _tired(), []
    for path, text in texts.items():
        lines = text.split("\n")
        seen = set()
        for position, name, level, message in sorted(check_text(text, path.suffix.lower(), variables, tired)):
            line = text.count("\n", 0, max(position, 0)) + 1
            if (name, line) in seen or any(OK_MARK.search(lines[i]) for i in (line - 1, line - 2) if 0 <= i < len(lines)):
                continue
            seen.add((name, line))
            results.append({"level": level, "rule": name, "file": str(path), "line": line, "message": message})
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
    return 1 if fixes or not count else 0


if __name__ == "__main__":
    raise SystemExit(main())
