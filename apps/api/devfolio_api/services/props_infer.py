"""Guess a component's props schema from its source, without AI.

A pasted component usually declares its props in one of a few shapes:

    export default function Hero({ name, role = "Engineer", links = [] }) {...}
    const Hero = ({ name, role }) => ...
    defineProps({ name: String, projects: Array })          # Vue
    defineProps<{ name: string; projects?: Project[] }>()    # Vue + TS

We read those, guess a type from the default value or the name, and suggest a
profile binding (name -> basics.name) so the component fills itself in.
"""
import re

# Profile (JSON Resume) paths suggested for common prop names.
BINDINGS: dict[str, str] = {
    "name": "basics.name",
    "fullname": "basics.name",
    "title": "basics.label",
    "role": "basics.label",
    "label": "basics.label",
    "headline": "basics.label",
    "tagline": "basics.label",
    "email": "basics.email",
    "phone": "basics.phone",
    "website": "basics.url",
    "url": "basics.url",
    "bio": "basics.summary",
    "summary": "basics.summary",
    "about": "basics.summary",
    "description": "basics.summary",
    "avatar": "basics.image",
    "image": "basics.image",
    "photo": "basics.image",
    "location": "basics.location.city",
    "city": "basics.location.city",
    "links": "basics.profiles",
    "socials": "basics.profiles",
    "profiles": "basics.profiles",
    "projects": "projects",
    "work": "work",
    "experience": "work",
    "jobs": "work",
    "skills": "skills",
    "education": "education",
    "awards": "awards",
    "certificates": "certificates",
    "publications": "publications",
    "testimonials": "references",
    "references": "references",
    "languages": "languages",
    "interests": "interests",
    "volunteer": "volunteer",
}

_LIST_NAMES = {"links", "socials", "profiles", "projects", "work", "experience", "jobs", "skills", "education",
               "awards", "certificates", "publications", "testimonials", "references", "languages", "interests",
               "volunteer", "items", "posts", "stats"}
_TEXT_NAMES = {"bio", "summary", "about", "description", "body", "content", "intro"}
_IMAGE_NAMES = {"avatar", "image", "photo", "logo", "cover", "picture", "thumbnail"}
_URL_NAMES = {"url", "href", "link", "website", "resume", "cv"}
_COLOR_NAMES = {"color", "accent", "background", "tint"}

_REACT_PATTERNS = [
    re.compile(r"export\s+default\s+function\s+\w*\s*\(\s*\{(?P<body>.*?)\}\s*(?::[^)]*)?\)", re.S),
    re.compile(r"function\s+[A-Z]\w*\s*\(\s*\{(?P<body>.*?)\}\s*(?::[^)]*)?\)", re.S),
    re.compile(r"const\s+[A-Z]\w*\s*(?::[^=]+)?=\s*\(\s*\{(?P<body>.*?)\}\s*(?::[^)]*)?\)\s*=>", re.S),
]
_VUE_OBJECT = re.compile(r"defineProps\s*\(\s*\{(?P<body>.*?)\}\s*\)", re.S)
_VUE_ARRAY = re.compile(r"defineProps\s*\(\s*\[(?P<body>.*?)\]\s*\)", re.S)
_VUE_TS = re.compile(r"defineProps\s*<\s*\{(?P<body>.*?)\}\s*>\s*\(", re.S)


def _split_top_level(body: str) -> list[str]:
    """Split on commas that are not inside brackets, braces, parens or strings."""
    parts, depth, current, quote = [], 0, [], None
    for ch in body:
        if quote:
            current.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in "'\"`":
            quote = ch
        elif ch in "([{<":
            depth += 1
        elif ch in ")]}>":
            depth -= 1
        if ch in ",;\n" and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    parts.append("".join(current))
    return [p.strip() for p in parts if p.strip() and not p.strip().startswith("//")]


def _parse_default(raw: str):
    raw = raw.strip()
    if not raw:
        return None, None
    if raw[0] in "'\"`" and raw[-1] == raw[0]:
        return raw[1:-1], "string"
    if raw in ("true", "false"):
        return raw == "true", "boolean"
    if re.fullmatch(r"-?\d+(\.\d+)?", raw):
        return float(raw) if "." in raw else int(raw), "number"
    if raw.startswith("["):
        return [], "list"
    if raw.startswith("{"):
        return {}, "object"
    return None, None


def _guess_type(name: str, declared: str | None) -> str:
    low = name.lower()
    if declared:
        return declared
    if low in _IMAGE_NAMES or low.endswith(("image", "avatar", "logo")):
        return "image"
    if low in _URL_NAMES or low.endswith(("url", "href")):
        return "url"
    if low in _COLOR_NAMES or low.endswith("color"):
        return "color"
    if low in _TEXT_NAMES:
        return "text"
    if low in _LIST_NAMES:
        return "list"
    if low.startswith(("show", "is", "has", "enable")):
        return "boolean"
    if low.startswith(("count", "max", "min", "num")) or low.endswith(("count", "speed", "delay")):
        return "number"
    return "string"


def _vue_type(raw: str) -> str | None:
    raw = raw.strip()
    m = re.match(r"\{.*type\s*:\s*(\w+)", raw, re.S)
    if m:
        raw = m.group(1)
    raw_low = raw.lower().rstrip("?").strip()
    if raw_low.startswith("string"):
        return "string"
    if raw_low.startswith("number"):
        return "number"
    if raw_low.startswith("boolean"):
        return "boolean"
    if raw_low.startswith("array") or raw_low.endswith("[]"):
        return "list"
    if raw_low.startswith("object"):
        return "object"
    return None


def _label(name: str) -> str:
    words = re.sub(r"(?<!^)(?=[A-Z])", " ", name).replace("_", " ").split()
    return " ".join(words).capitalize() if words else name


def _prop(name: str, default=None, declared: str | None = None) -> dict:
    ptype = _guess_type(name, declared)
    prop = {"name": name, "type": ptype, "label": _label(name)}
    if default is not None:
        prop["default"] = default
    bind = BINDINGS.get(name.lower())
    if bind:
        prop["bind"] = bind
    return prop


def infer_props(source: str, framework: str = "react") -> dict:
    """Return {"props": [...], "found": bool}. Never raises on odd input."""
    props: list[dict] = []
    if framework == "vue":
        m = _VUE_TS.search(source)
        if m:
            for part in _split_top_level(m.group("body")):
                if ":" in part:
                    key, typ = part.split(":", 1)
                    props.append(_prop(key.strip().rstrip("?"), declared=_vue_type(typ)))
        elif (m := _VUE_OBJECT.search(source)):
            for part in _split_top_level(m.group("body")):
                if ":" in part:
                    key, typ = part.split(":", 1)
                    props.append(_prop(key.strip().strip("'\""), declared=_vue_type(typ)))
        elif (m := _VUE_ARRAY.search(source)):
            for part in _split_top_level(m.group("body")):
                props.append(_prop(part.strip().strip("'\"")))
    else:
        for pattern in _REACT_PATTERNS:
            m = pattern.search(source)
            if not m:
                continue
            for part in _split_top_level(m.group("body")):
                if part.startswith("..."):
                    continue
                name, _, raw_default = part.partition("=")
                name = name.split(":")[0].strip()  # `{ a: renamed }` keeps the prop name
                if not re.fullmatch(r"[A-Za-z_]\w*", name):
                    continue
                default, declared = _parse_default(raw_default)
                props.append(_prop(name, default, declared))
            break
    seen, unique = set(), []
    for p in props:
        if p["name"] not in seen and re.fullmatch(r"[A-Za-z_]\w*", p["name"]):
            seen.add(p["name"])
            unique.append(p)
    return {"props": unique, "found": bool(unique)}
