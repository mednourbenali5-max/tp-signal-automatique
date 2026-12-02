"""Copie les ressources statiques (polices, KaTeX) depuis tools/node_modules vers assets/.

A lancer une seule fois apres `npm install` dans tools/ :
    python tools/setup_assets.py

- assets/fonts/            : woff2 des polices (Source Serif 4, Bricolage Grotesque, Barlow Semi Condensed
                             pour les schemas-blocs, Source Code Pro)
- assets/css/fonts.css     : regles @font-face reecrites vers assets/fonts/
- assets/vendor/katex/     : katex.min.css + polices woff2 (rendu des formules hors ligne)
- tools/fonts/             : polices TTF Barlow Semi Condensed pour matplotlib (figures)
"""
from __future__ import annotations

import re
import shutil
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NM = ROOT / "tools" / "node_modules"
FONTS_OUT = ROOT / "assets" / "fonts"
KATEX_OUT = ROOT / "assets" / "vendor" / "katex"

# (fichier css fontsource, sous-ensembles retenus, alias de famille)
SOURCES = [
    (NM / "@fontsource-variable/source-serif-4/opsz.css", ["latin", "latin-ext", "greek"], "Source Serif 4"),
    (NM / "@fontsource-variable/source-serif-4/opsz-italic.css", ["latin", "latin-ext", "greek"], "Source Serif 4"),
    (NM / "@fontsource-variable/bricolage-grotesque/standard.css", ["latin", "latin-ext"], "Bricolage Grotesque"),
    (NM / "@fontsource/barlow-semi-condensed/400.css", ["latin", "latin-ext"], "Barlow Semi Condensed"),
    (NM / "@fontsource/barlow-semi-condensed/500.css", ["latin", "latin-ext"], "Barlow Semi Condensed"),
    (NM / "@fontsource/barlow-semi-condensed/600.css", ["latin", "latin-ext"], "Barlow Semi Condensed"),
    (NM / "@fontsource-variable/source-code-pro/wght.css", ["latin", "latin-ext"], "Source Code Pro"),
]

BLOCK = re.compile(r"/\*\s*([\w-]+)\s*\*/\s*(@font-face\s*\{[^}]*\})", re.S)
TTF_BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/barlowsemicondensed/"
TTF_FILES = ["BarlowSemiCondensed-Regular.ttf", "BarlowSemiCondensed-Medium.ttf",
             "BarlowSemiCondensed-SemiBold.ttf", "BarlowSemiCondensed-Italic.ttf"]


def subset_of(name: str) -> str:
    """Extrait le sous-ensemble unicode du nom de bloc fontsource."""
    for s in ("latin-ext", "cyrillic-ext", "greek-ext", "vietnamese", "cyrillic", "greek", "latin"):
        if f"-{s}-" in name:
            return s
    return ""


def main() -> None:
    FONTS_OUT.mkdir(parents=True, exist_ok=True)
    rules: list[str] = []
    for css_path, subsets, family in SOURCES:
        css = css_path.read_text(encoding="utf-8")
        for name, block in BLOCK.findall(css):
            if subset_of(name) not in subsets:
                continue
            url = re.search(r"url\(\./files/([^)]+\.woff2)\)", block).group(1)
            shutil.copy2(css_path.parent / "files" / url, FONTS_OUT / url)
            block = re.sub(r"font-family:\s*'[^']+'", f"font-family: '{family}'", block)
            block = re.sub(r"src:[^;]+;", f"src: url(../fonts/{url}) format('woff2');", block)
            rules.append(f"/* {name} */\n{block}")
    (ROOT / "assets" / "css" / "fonts.css").write_text(
        "/* Genere par tools/setup_assets.py - polices auto-hebergees (licence SIL OFL) */\n"
        + "\n".join(rules) + "\n", encoding="utf-8")

    # KaTeX : feuille de style + polices woff2 uniquement
    (KATEX_OUT / "fonts").mkdir(parents=True, exist_ok=True)
    kd = NM / "katex" / "dist"
    shutil.copy2(kd / "katex.min.css", KATEX_OUT / "katex.min.css")
    for f in (kd / "fonts").glob("*.woff2"):
        shutil.copy2(f, KATEX_OUT / "fonts" / f.name)

    # Polices TTF pour matplotlib
    ttf_dir = ROOT / "tools" / "fonts"
    ttf_dir.mkdir(parents=True, exist_ok=True)
    for fn in TTF_FILES:
        dest = ttf_dir / fn
        if not dest.exists():
            urllib.request.urlretrieve(TTF_BASE + fn, dest)
    print(f"{len(rules)} regles @font-face, KaTeX copie, {len(TTF_FILES)} TTF prets.")


if __name__ == "__main__":
    main()
