#!/usr/bin/env python3
"""Remember the faces, main color and layout of past projects, so that the next one looks different.

    python scripts/projects.py save DESIGN.md   # record a project and warn about look-alikes
    python scripts/projects.py list
    python scripts/projects.py forget "Project Name"

Only the project name, faces, main color and first sentence of the Layout section are kept, in one file on this computer:
~/.ui-ux-pro-max/projects.json. UUPM_HISTORY=off turns it off; another value is used as the path.
"""
import colorsys
import json
import os
import re
import sys
from pathlib import Path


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
        for note in look_alikes(design):
            print(f"LOOK {note} Change it, unless the projects belong together.")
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
