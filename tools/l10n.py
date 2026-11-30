#!/usr/bin/env python3
"""Outils du dépôt de traductions.

  python3 tools/l10n.py check            vérifie app/*.json et widgets/values-*/strings.xml (utilisé sur les PR)
  python3 tools/l10n.py build _site      prépare le site publié (fichiers + languages.json)

Format de app/<code>.json : { "<texte français>": "<traduction>" }, comme app/en.json (la source).
"""
import hashlib, json, pathlib, re, sys, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
THRESHOLD = 0.10          # part minimale de textes traduits pour publier une langue
MAX_VALUE = 2000          # longueur maximale d'une traduction

# code -> (nom dans la langue, nom en anglais, pays du drapeau)
LANGUAGES = {
    "ar": ("العربية", "Arabic", "SA"), "bg": ("Български", "Bulgarian", "BG"),
    "ca": ("Català", "Catalan", "ES"), "cs": ("Čeština", "Czech", "CZ"),
    "da": ("Dansk", "Danish", "DK"), "de": ("Deutsch", "German", "DE"),
    "el": ("Ελληνικά", "Greek", "GR"), "es": ("Español", "Spanish", "ES"),
    "et": ("Eesti", "Estonian", "EE"), "fi": ("Suomi", "Finnish", "FI"),
    "he": ("עברית", "Hebrew", "IL"), "hi": ("हिन्दी", "Hindi", "IN"),
    "hr": ("Hrvatski", "Croatian", "HR"), "hu": ("Magyar", "Hungarian", "HU"),
    "id": ("Bahasa Indonesia", "Indonesian", "ID"), "it": ("Italiano", "Italian", "IT"),
    "ja": ("日本語", "Japanese", "JP"), "ko": ("한국어", "Korean", "KR"),
    "lt": ("Lietuvių", "Lithuanian", "LT"), "lv": ("Latviešu", "Latvian", "LV"),
    "nl": ("Nederlands", "Dutch", "NL"), "no": ("Norsk", "Norwegian", "NO"),
    "pl": ("Polski", "Polish", "PL"), "pt": ("Português", "Portuguese", "PT"),
    "ro": ("Română", "Romanian", "RO"), "ru": ("Русский", "Russian", "RU"),
    "sk": ("Slovenčina", "Slovak", "SK"), "sl": ("Slovenščina", "Slovenian", "SI"),
    "sv": ("Svenska", "Swedish", "SE"), "tr": ("Türkçe", "Turkish", "TR"),
    "uk": ("Українська", "Ukrainian", "UA"), "vi": ("Tiếng Việt", "Vietnamese", "VN"),
    "zh": ("中文", "Chinese", "CN"),
}
PLACEHOLDER = re.compile(r"\{\w+\}")


def load(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("le fichier doit être un objet JSON")
    return data


def problems(code, data, source):
    errors, warnings = [], []
    for key, value in data.items():
        if not isinstance(value, str):
            errors.append(f"{code}: la valeur de {key!r} n'est pas du texte")
            continue
        if not value.strip():
            continue                                   # non traduit : autorisé
        if len(value) > MAX_VALUE:
            errors.append(f"{code}: valeur trop longue pour {key!r}")
        if key not in source:
            warnings.append(f"{code}: clé inconnue (absente de en.json) : {key!r}")
            continue
        if set(PLACEHOLDER.findall(value)) != set(PLACEHOLDER.findall(source[key])):
            errors.append(f"{code}: paramètres différents pour {key!r} : {value!r}")
    return errors, warnings


def files():
    source = load(ROOT / "app" / "en.json")
    others = sorted(p for p in (ROOT / "app").glob("*.json") if p.stem != "en")
    return source, others


def check_comments(source):
    """meta/comments.json : { "<texte français>": "<explication en anglais>" } (lu par le script du serveur Weblate)."""
    path = ROOT / "meta" / "comments.json"
    errors = []
    if not path.exists():
        return errors
    try:
        data = load(path)
    except Exception as exc:
        return [f"meta/comments.json: {exc}"]
    for key, value in data.items():
        if not isinstance(value, str) or not value.strip():
            errors.append(f"meta/comments.json: commentaire vide ou invalide pour {key!r}")
        elif len(value) > 500:
            errors.append(f"meta/comments.json: commentaire trop long pour {key!r}")
        if key not in source:
            print(f"avertissement : meta/comments.json : clé absente de en.json : {key!r}")
    return errors


PRINTF = re.compile(r"%(?:\d+\$)?[sd]")
# Apostrophe ou guillemet non échappé : refusé par la compilation Android (aapt2)
UNESCAPED = re.compile(r"(?<!\\)['\"]")


def widget_strings(path):
    """{ name: texte } d'un widgets/values-<code>/strings.xml."""
    import xml.etree.ElementTree as ET
    root = ET.parse(path).getroot()
    if root.tag != "resources":
        raise ValueError("la racine doit être <resources>")
    return {s.get("name"): "".join(s.itertext()) for s in root.iter("string")}


def check_widgets():
    """widgets/values-<code>/strings.xml : copiés tels quels dans la compilation
    Android de l'app, ils doivent être des ressources Android valides.
    values-en (source) et values-fr (texte d'origine) viennent de l'app."""
    folder = ROOT / "widgets"
    if not folder.exists():
        return []
    try:
        source = widget_strings(folder / "values-en" / "strings.xml")
    except Exception as exc:
        return [f"widgets/values-en: {exc}"]
    errors = []
    for path in sorted(folder.glob("values-*/strings.xml")):
        code = path.parent.name
        if code in ("values-en", "values-fr"):
            continue
        try:
            data = widget_strings(path)
        except Exception as exc:                       # XML invalide
            errors.append(f"widgets/{code}: {exc}")
            continue
        for name, value in data.items():
            if not value.strip():
                continue
            if name not in source:
                print(f"avertissement : widgets/{code} : clé inconnue (absente de values-en) : {name!r}")
                continue
            if sorted(PRINTF.findall(value)) != sorted(PRINTF.findall(source[name])):
                errors.append(f"widgets/{code}: paramètres différents pour {name!r} : {value!r}")
            if UNESCAPED.search(value):
                errors.append(f"widgets/{code}: apostrophe ou guillemet non échappé (\\' ou \\\") pour {name!r} : {value!r}")
            if value.startswith(("@", "?")):
                errors.append(f"widgets/{code}: commence par @ ou ? (pris pour une référence Android) : {name!r}")
    return errors


def check():
    source, others = files()
    errors = check_comments(source) + check_widgets()
    for k, v in source.items():
        if not isinstance(v, str) or not v.strip():
            errors.append(f"en: valeur vide ou invalide pour {k!r}")
    for p in others:
        try:
            e, w = problems(p.stem, load(p), source)
        except Exception as exc:                       # JSON invalide
            errors.append(f"{p.name}: {exc}")
            continue
        errors += e
        for line in w:
            print("avertissement :", line)
    for line in errors:
        print("ERREUR :", line)
    print(f"{len(others)} langue(s) vérifiée(s), {len(errors)} erreur(s)")
    return 1 if errors else 0


def build(out):
    out = pathlib.Path(out)
    (out / "app").mkdir(parents=True, exist_ok=True)
    source, others = files()
    langs = []
    for p in others:
        code = p.stem
        data = load(p)
        e, _ = problems(code, data, source)
        if e:
            print(f"ignorée ({code}) : {len(e)} erreur(s), voir `check`")
            continue
        done = sum(1 for k in source if isinstance(data.get(k), str) and data[k].strip())
        ratio = done / len(source) if source else 0
        if ratio < THRESHOLD:
            print(f"ignorée ({code}) : {ratio:.0%} traduit (< {THRESHOLD:.0%})")
            continue
        if code not in LANGUAGES:
            print(f"ignorée ({code}) : absente de LANGUAGES dans tools/l10n.py, à ajouter")
            continue
        # on ne publie que les textes traduits (les valeurs vides sont retirées)
        clean = {k: v for k, v in data.items() if isinstance(v, str) and v.strip() and k in source}
        raw = json.dumps(clean, ensure_ascii=False, indent=1, sort_keys=False).encode("utf-8")
        (out / "app" / f"{code}.json").write_bytes(raw)
        native, english, flag = LANGUAGES[code]
        langs.append({"code": code, "nativeName": native, "englishName": english, "flag": flag,
                      "progress": round(ratio, 3), "path": f"app/{code}.json",
                      "sha256": hashlib.sha256(raw).hexdigest()[:16]})
        print(f"publiée : {code} ({ratio:.0%})")
    manifest = {"version": 1,
                "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                "languages": langs}
    (out / "languages.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / ".nojekyll").write_text("")
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "check":
        sys.exit(check())
    if len(sys.argv) >= 3 and sys.argv[1] == "build":
        sys.exit(build(sys.argv[2]))
    sys.exit(__doc__)
