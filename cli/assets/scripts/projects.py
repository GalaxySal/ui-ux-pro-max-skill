#!/usr/bin/env python3
"""Remember the faces, main color, layout and dividers of past projects, so that the next one looks different.

    python scripts/projects.py save DESIGN.md   # record a project and warn about look-alikes; again when the pages are built
    python scripts/projects.py list
    python scripts/projects.py forget "Project Name"

Only the project name, faces, main color and first sentence of the Layout section, plus how
the built pages look (lines, cards or space; ground; picture or not), are kept, in one file on this computer:
~/.ui-ux-pro-max/projects.json. UUPM_HISTORY=off turns it off; another value is used as the path.
"""
import colorsys
import csv
import json
import os
import re
import sys
from pathlib import Path

import slop_check

DATA = Path(__file__).resolve().parent.parent / "data"
RECENT = 2  # How many earlier projects a habit is compared with.
# Narrow faces whose name does not say so.
NARROW = {"Francois One", "Oswald", "Anton", "Antonio", "Bebas Neue", "League Gothic", "Fjalla One", "Pathway Gothic One",
          "Teko", "Khand", "Big Shoulders", "Big Shoulders Display", "Alumni Sans", "Six Caps", "Staatliches", "Archivo Narrow"}


def store():
    setting = os.environ.get("UUPM_HISTORY", "")
    if setting.lower() == "off" or os.environ.get("UUPM_ORIJINAL") == "1":
        return None
    return Path(setting) if setting else Path.home() / ".ui-ux-pro-max" / "projects.json"


def load():
    path = store()
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path else {}
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in data.items() if isinstance(v, dict)} if isinstance(data, dict) else {}


def _key(name):
    return " ".join(str(name).split()).casefold()


def used_faces(except_project=None):
    """Faces of the other projects."""
    return {face for key, entry in load().items() if key != _key(except_project or "")
            for face in entry.get("faces", []) if isinstance(face, str)}


def read_design(text):
    """Name, faces and main color from the front matter of a DESIGN.md."""
    layout = re.search(r"^##\s*(?:Layout|Yerleşim|Düzen)\b[^\n]*\n+(?!#)(.+)", text, re.M | re.I)
    front = re.match(r"\ufeff?---\s*\n(.*?)\n---", text, re.S)
    front = front[1] if front else text
    value = lambda key: re.search(rf"^\s*{key}\s*:\s*[\"']?([^\"'\n#]+|#[0-9a-fA-F]{{3,8}})", front, re.M)
    name, main = value("name"), value("primary")
    faces = [f.split(",")[0].strip(" \"'") for f in re.findall(r"^\s*fontFamily\s*:\s*(.+)$", front, re.M)]
    return {"name": name[1].strip() if name else "", "faces": list(dict.fromkeys(f for f in faces if f)),
            "color": main[1].strip() if main and main[1].startswith("#") else "",
            "layout": re.split(r"(?<=[.!?])\s", layout[1].strip(" -*"))[0][:200] if layout else ""}


def kind_of(face):
    """serif, slab, sans, narrow or display; empty when the face is unknown."""
    if face in NARROW or re.search(r"\b(?:Condensed|Narrow|Compressed)\b", face):
        return "narrow"
    try:
        for line in (DATA / "ozel" / "yazi-havuzu.txt").read_text(encoding="utf-8").splitlines():
            kind, _, rest = line.partition("|")
            if rest.split("|")[0] == face and kind != "body":
                return kind
        with open(DATA / "google-fonts.csv", encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file):
                if row["Family"] == face:
                    look = f"{row['Category']} {row['Stroke']}".lower()
                    return next((k for k in ("slab", "display", "sans", "serif") if k in look), "")
    except (OSError, KeyError):
        pass
    return ""


def dividers(folder):
    """How the built pages separate things, measured from the code: lines, cards, space, or empty without pages."""
    texts = [t for p, t in slop_check.project_files(folder).items() if p.suffix.lower() not in (".js", ".ts", ".mjs")]
    if not texts:
        return ""
    text = "\n".join(texts)
    lines = len(re.findall(r"\bborder-(?:top|bottom|block(?:-start|-end)?)\s*:\s*(?!0|none)[^;}]*\b(?:solid|dashed|dotted|double)|(?<![\w-])(?:border-[tby]|divide-y)(?![\w-])", text))
    cards = len(re.findall(r"\{(?=[^{}]*border-radius\s*:\s*(?!0))(?=[^{}]*(?:box-shadow\s*:(?!\s*none)|border\s*:(?!\s*(?:0|none))))[^{}]*padding[^{}]*\}", text))
    cards += len(re.findall(r"class(?:Name)?=[\"'](?=[^\"']*\brounded-(?:md|lg|xl|2xl|3xl))(?=[^\"']*\b(?:border|shadow))(?=[^\"']*\bp-\d)", text))
    return "space" if max(lines, cards) < 2 else "lines" if lines >= cards else "cards"


def skeleton(folder):
    """Ground of the built pages (pale, dark or color) and whether they show any picture."""
    texts = {p: t for p, t in slop_check.project_files(folder).items()}
    pages = "\n".join(t for p, t in texts.items() if p.suffix.lower() in slop_check.MARKUP)
    if not pages:
        return {}
    whole = "\n".join(texts.values())
    back = [m[1] for m in slop_check.ROOT_BACK.finditer(whole)]
    back = [b[1] for b in (re.search(r"(?:^|;|\s)background(?:-color)?\s*:\s*([^;]+)", rule) for rule in back) if b]
    rgb = slop_check._rgb(slop_check._resolve(back[0], slop_check._variables(texts.values()))) if back else (1, 1, 1)
    if not rgb:
        ground = ""
    else:
        light, spread = sum(rgb) / 3, max(rgb) - min(rgb)
        ground = "dark" if light < .25 else "pale" if light > .84 and spread < .16 else "color"
    picture = bool(re.search(r"<(?:img|picture|canvas|video|model-viewer|Image)\b|<svg\b(?=[^>]*viewBox)|background(?:-image)?\s*:[^;}]*url\(", whole))
    return {"ground": ground, "picture": picture}


def recent(except_project=None):
    """The latest other projects, newest first."""
    return [e for k, e in reversed(load().items()) if k != _key(except_project or "")][:RECENT]


def recent_kinds(except_project=None):
    """Kinds of headline face in the latest other projects."""
    return {kind_of(e["faces"][0]) for e in recent(except_project) if e.get("faces")} - {""}


def habits(design):
    """What this project shares with the latest ones without sharing a name: kind of headline face, dividers."""
    notes = []
    kind = kind_of(design["faces"][0])
    same = [e["name"] for e in recent(design["name"]) if kind and e.get("faces") and kind_of(e["faces"][0]) == kind]
    if same:
        notes.append(f"{', '.join(same)} also has a {kind} headline face.")
    way = design.get("dividers")
    same = [e["name"] for e in recent(design["name"]) if way in ("lines", "cards") and e.get("dividers") == way]
    if same:
        notes.append(f"{', '.join(same)} also separates things with {way}.")
    plain = lambda entry: entry.get("ground") == "pale" and entry.get("picture") is False
    same = [e["name"] for e in recent(design["name"]) if plain(e)]
    if same and plain(design):
        notes.append(f"{', '.join(same)} is also text on a pale ground without any picture. Is the signature large enough to be seen?")
    return notes


def _hue(color):
    digits = color.lstrip("#")
    digits = "".join(c * 2 for c in digits) if len(digits) == 3 else digits[:6]
    try:
        hue, _, saturation = colorsys.rgb_to_hls(*(int(digits[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    except ValueError:
        return None
    return hue * 360 if saturation > .12 else None


def look_alikes(design):
    notes, hue = [], _hue(design["color"])
    for key, entry in load().items():
        if key == _key(design["name"]):
            continue
        same = [f for f in design["faces"] if f in entry.get("faces", [])]
        other = _hue(entry.get("color", ""))
        close = hue is not None and other is not None and min(abs(hue - other), 360 - abs(hue - other)) < 15
        if same or close:
            parts = ([f"face {', '.join(same)}"] if same else []) + (["a nearly identical main color"] if close else [])
            notes.append(f"{entry.get('name', key)} already uses {' and '.join(parts)}.")
    return notes


def save(design):
    path = store()
    if not path:
        return False
    data = load()
    data.pop(_key(design["name"]), None)  # The newest project stands last.
    data[_key(design["name"])] = design
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    if len(argv) == 2 and argv[0] == "save":
        try:
            design = read_design(Path(argv[1]).read_text(encoding="utf-8"))
        except OSError as error:
            print(f"Cannot read {argv[1]}: {error.strerror}", file=sys.stderr)
            return 1
        if not design["name"] or not design["faces"]:
            print("DESIGN.md needs `name` and at least one `fontFamily` in its front matter.", file=sys.stderr)
            return 1
        design["dividers"] = dividers(Path(argv[1]).resolve().parent)
        design.update(skeleton(Path(argv[1]).resolve().parent))
        for note in look_alikes(design):
            print(f"LOOK {note} Change it, unless the projects belong together.")
        for note in habits(design):
            print(f"LOOK {note} A habit, not a choice? Change it, or name the reason from the subject.")
        if design["layout"]:
            for entry in load().values():
                if entry.get("layout") and _key(entry.get("name", "")) != _key(design["name"]):
                    print(f"Earlier layout, {entry['name']}: {entry['layout']}")
        print(f"Saved {design['name']}." if save(design) else "History is off, nothing saved.")
        return 0
    if argv == ["list"]:
        for entry in load().values():
            print(f"{entry.get('name')}: {', '.join(entry.get('faces', []))} {entry.get('color', '')}".rstrip())
            if entry.get("layout"):
                print(f"  layout: {entry['layout']}")
            habit = [kind_of(entry["faces"][0]) + " headline"] if entry.get("faces") and kind_of(entry["faces"][0]) else []
            habit += [f"separated by {entry['dividers']}"] if entry.get("dividers") else []
            if habit:
                print(f"  {', '.join(habit)}")
        return 0
    if len(argv) == 2 and argv[0] == "forget":
        data, path = load(), store()
        if path and data.pop(_key(argv[1]), None):
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print("Forgotten.")
            return 0
        print("No such project.", file=sys.stderr)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
