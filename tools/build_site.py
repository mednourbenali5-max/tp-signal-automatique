"""Generateur du site statique : index.html, pages/*.html, assets/js/search-index.js.

Sources : traitement-signal/TPx/compte-rendu.src.html et automatique-echantillonnee/TPx/compte-rendu.src.html
(fragments HTML + codes courts), tools/data/*.json
(valeurs calculees par ts_compute.py et ae_compute.py), scripts .m des dossiers
traitement-signal/ et automatique-echantillonnee/ (le code affiche est lu dans ces
fichiers, avec leurs vrais numeros de ligne).

    python tools/build_site.py

Codes courts disponibles dans les sources :
    [[part ID "Titre"]]                     partie (h2, entree de sommaire)
    [[q ID "N" "Titre"]] ... [[/q]]         question (section, entree de sommaire)
    [[enonce]] ... [[/enonce]]              rappel de l'enonce du fascicule
    [[interp]] ... [[/interp]]              bloc Interpretation et conclusion
    [[note "Titre"]] ... [[/note]]          remarque (coquille de l'enonce, convention...)
    [[code FICHIER "Section"]]              section %% d'un script .m (ou fn:nom pour une fonction)
    [[fig CHEMIN "Legende" narrow id=x]]    figure SVG numerotee, zoomable
    [[schema CHEMIN "Legende" id=x]]        schema-bloc SVG insere dans la page
    [[ref x]]                               renvoi « figure n »
    [[table NOM]]                           tableau genere a partir des resultats
    {{chemin.dans.json|.4f}}                valeur calculee (virgule decimale)
    $...$ et $$...$$                        formules (KaTeX, rendu au build)
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path

from pygments.lexers import MatlabLexer
from pygments.token import STANDARD_TYPES, Token

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tools" / "data"
PAGES = ROOT / "pages"
SITE = json.loads((ROOT / "tools" / "site.json").read_text(encoding="utf-8"))

MODULES = {
    "ts": {"nom": "Traitement du signal", "dossier": "traitement-signal"},
    "ae": {"nom": "Automatique échantillonnée", "dossier": "automatique-echantillonnee"},
}
RES = {k: json.loads((DATA / f"{k}.json").read_text(encoding="utf-8")) for k in ("ts", "ae")}
NBSP, NNBSP = " ", " "


# --------------------------------------------------------------------------- formats
def fr_num(v, spec: str = "", math: bool = False) -> str:
    """Nombre au format francais (virgule, espace fine pour les milliers, vrai signe moins)."""
    if isinstance(v, bool):
        return "oui" if v else "non"
    if isinstance(v, str):
        return v
    if isinstance(v, int) and not spec:
        spec = "d"
    spec = spec or ".4g"
    if spec.endswith("e"):
        mant, ex = format(v, spec).split("e")
        mant = mant.replace(".", "{,}" if math else ",")
        ex = int(ex)
        if math:
            return f"{mant}\\times 10^{{{ex}}}"
        return f"{mant.replace('-', '−')}{NBSP}×{NBSP}10<sup>{str(ex).replace('-', '−')}</sup>"
    m = re.match(r"\.(\d+)f", spec)
    if m and abs(v) < 0.5 * 10 ** (-int(m.group(1))):
        v = 0.0
    s = format(v, spec)
    neg = s.startswith("-")
    s = s.lstrip("-")
    ip, _, dp = s.partition(".")
    if len(ip) >= 5 and ip.isdigit():
        groups = []
        while len(ip) > 3:
            groups.insert(0, ip[-3:])
            ip = ip[:-3]
        groups.insert(0, ip)
        ip = ("\\," if math else NNBSP).join(groups)
    out = ip + (("{,}" if math else ",") + dp if dp else "")
    if neg:
        out = ("-" if math else "−") + out
    return out


def lookup(path: str):
    node = RES
    for key in path.strip().split("."):
        if isinstance(node, list):
            node = node[int(key)]
        else:
            node = node[key]
    return node


VAL = re.compile(r"\{\{([^}|]+)(?:\|([^}]*))?\}\}")


def subst_vals(text: str, math: bool) -> str:
    return VAL.sub(lambda m: fr_num(lookup(m.group(1)), (m.group(2) or "").strip(), math), text)


def plain(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\x00M\d+\x00", "", s)
    return html.unescape(re.sub(r"\s+", " ", s)).strip()


def norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def typo(text: str) -> str:
    """Espaces insecables francaises devant : ; ? ! et a l'interieur des guillemets."""
    parts = re.split(r"(<[^>]+>|\x00[PM]\d+\x00)", text)
    for i in range(0, len(parts), 2):
        t = parts[i]
        t = re.sub(r" :(?=\s|$|<)", NBSP + ":", t)
        t = re.sub(r" ([;?!])", NNBSP + r"\1", t)
        t = t.replace("« ", "«" + NNBSP).replace(" »", NNBSP + "»")
        parts[i] = t
    return "".join(parts)


# --------------------------------------------------------------------------- code MATLAB
TOK_CLASS = {}


def tok_class(tt) -> str:
    while tt not in STANDARD_TYPES and tt.parent is not None:
        tt = tt.parent
    return STANDARD_TYPES.get(tt, "")


def highlight_lines(lines: list[str]) -> list[str]:
    src = "\n".join(lines) + "\n"
    out, cur = [], []
    for tt, val in MatlabLexer().get_tokens(src):
        cls = tok_class(tt)
        pieces = val.split("\n")
        for j, piece in enumerate(pieces):
            if piece:
                esc = html.escape(piece, quote=False)
                cur.append(f'<span class="{cls}">{esc}</span>' if cls else esc)
            if j < len(pieces) - 1:
                out.append("".join(cur))
                cur = []
    if cur:
        out.append("".join(cur))
    return out[: len(lines)]


def extract_code(rel: str, which: str):
    path = ROOT / rel
    lines = path.read_text(encoding="utf-8").splitlines()
    if which.startswith("fn:"):
        name = which[3:]
        start = next(i for i, l in enumerate(lines) if re.match(rf"function\s+.*\b{name}\s*\(", l))
        end = next(i for i in range(start + 1, len(lines)) if lines[i].rstrip() == "end")
    else:
        start = next(i for i, l in enumerate(lines) if l.startswith("%% ") and l[3:].startswith(which))
        end = len(lines) - 1
        for i in range(start + 1, len(lines)):
            if lines[i].startswith("%% ") or lines[i].startswith("function "):
                end = i - 1
                break
        while end > start and not lines[end].strip():
            end -= 1
    return start + 1, lines[start: end + 1], path.name


def code_block(rel: str, which: str, root: str) -> str:
    first, lines, name = extract_code(rel, which)
    hl = highlight_lines(lines)
    body = "".join(f'<span class="ln" data-n="{first + i}"></span>{h}\n' for i, h in enumerate(hl))
    last = first + len(lines) - 1
    return (f'<div class="code" data-file="{name}">'
            f'<div class="code-head"><span class="code-file">{name}</span>'
            f'<span class="code-lines">lignes {first} à {last}</span>'
            f'<span class="code-actions"><button type="button" class="btn-copy" aria-label="Copier le code">'
            f'{ICON["copy"]}<span>Copier</span></button>'
            f'<a class="btn-dl" href="{root}/{rel}" download aria-label="Télécharger {name}">{ICON["download"]}<span>Télécharger le .m</span></a>'
            f'</span></div><pre><code>{body}</code></pre></div>')


# --------------------------------------------------------------------------- icones
def _i(path: str) -> str:
    return (f'<svg class="ico" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" '
            f'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{path}</svg>')


ICON = {
    "search": _i('<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>'),
    "theme": _i('<circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 0 0 16z" fill="currentColor"/>'),
    "print": _i('<path d="M7 9V4h10v5"/><rect x="4" y="9" width="16" height="7" rx="1.5"/><path d="M7 14h10v6H7z"/>'),
    "menu": _i('<path d="M4 7h16M4 12h16M4 17h16"/>'),
    "toc": _i('<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1.2"/><circle cx="4.5" cy="12" r="1.2"/><circle cx="4.5" cy="18" r="1.2"/>'),
    "copy": _i('<rect x="8" y="8" width="12" height="12" rx="1.5"/><path d="M16 8V5.5A1.5 1.5 0 0 0 14.5 4h-9A1.5 1.5 0 0 0 4 5.5v9A1.5 1.5 0 0 0 5.5 16H8"/>'),
    "download": _i('<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>'),
    "close": _i('<path d="M6 6l12 12M18 6L6 18"/>'),
}
LOGO = ('<svg class="logo" viewBox="0 0 32 32" width="28" height="28" aria-hidden="true">'
        '<circle cx="16" cy="16" r="11.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-dasharray="2.2 2.2"/>'
        '<path d="M2 16h28M16 2v28" stroke="currentColor" stroke-width="1" opacity=".45"/>'
        '<path d="M19.2 9.2l4.2 4.2M23.4 9.2l-4.2 4.2" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/>'
        '<circle cx="10.5" cy="19" r="2.6" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>')


# --------------------------------------------------------------------------- tableaux generes
def pid_table(rows, unit, cons, cible=None):
    head = ("<tr><th>kp</th><th>ki</th><th>kd</th><th>Valeur finale</th><th>Erreur statique</th>"
            "<th>Montée 10-90 %</th><th>Étab. 5 %</th><th>Étab. 2 %</th><th>Dépassement</th><th>Commande max</th></tr>")
    body = []
    for r in rows:
        mark = ' class="sel"' if cible and (r["kp"], r["ki"], r["kd"]) == cible else ""
        body.append(
            f"<tr{mark}><td>{fr_num(r['kp'], 'g')}</td><td>{fr_num(r['ki'], 'g')}</td><td>{fr_num(r['kd'], 'g')}</td>"
            f"<td>{fr_num(r['yfinal'], '.3f')} {unit}</td><td>{fr_num(r['erreur'], '.3f')} {unit} ({fr_num(r['erreur_pct'], '.1f')} %)</td>"
            f"<td>{fr_num(r['tr'], '.3g')} s</td><td>{fr_num(r['t5'], '.3g')} s</td><td>{fr_num(r['ts2'], '.3g')} s</td>"
            f"<td>{fr_num(r['Overshoot'], '.1f')} %</td><td>{fr_num(r['umax'], '.4g')}</td></tr>")
    return f'<div class="tbl-wrap"><table class="tbl num">{head}{"".join(body)}</table></div>'


TABLES = {
    "ae4_res_P": lambda: pid_table(lookup("ae.tp4.III.P"), "m", 2),
    "ae4_res_PI": lambda: pid_table(lookup("ae.tp4.III.PI"), "m", 2, (4, 0.08, 0)),
    "ae4_res_PID": lambda: pid_table(lookup("ae.tp4.III.PID"), "m", 2, (4, 0.08, 0)),
    "ae4_mcc_P": lambda: pid_table(lookup("ae.tp4.IV.P"), "rad/s", 10),
    "ae4_mcc_PI": lambda: pid_table(lookup("ae.tp4.IV.PI"), "rad/s", 10),
    "ae4_mcc_PID": lambda: pid_table(lookup("ae.tp4.IV.PID"), "rad/s", 10, (2, 60, 0.02)),
}


# --------------------------------------------------------------------------- rendu d'une page
ARGS = re.compile(r'"([^"]*)"|(\S+)')
SC = re.compile(r"\[\[(/?)(\w+)\s*(.*?)\]\]")


def parse_args(s: str):
    pos, kw = [], {}
    for q, w in ARGS.findall(s):
        if w and "=" in w:
            k, v = w.split("=", 1)
            kw[k] = v
        else:
            pos.append(q if q or not w else w)
    return pos, kw


def render_math(items: list[tuple[str, bool]]) -> list[str]:
    if not items:
        return []
    with tempfile.TemporaryDirectory() as tdir:
        fin, fout = Path(tdir) / "in.json", Path(tdir) / "out.json"
        fin.write_text(json.dumps([{"tex": t, "display": d} for t, d in items]), encoding="utf-8")
        subprocess.run(["node", str(ROOT / "tools" / "katex_render.mjs"), str(fin), str(fout)], check=True)
        return json.loads(fout.read_text(encoding="utf-8"))


def build_body(src: str, page: dict, root: str):
    protected: list[str] = []

    def protect(m):
        protected.append(m.group(0))
        return f"\x00P{len(protected) - 1}\x00"

    src = re.sub(r"\[\[(code|schema)\s[^\]]*\]\]", protect, src)
    maths: list[tuple[str, bool]] = []

    def take(m, display):
        maths.append((subst_vals(m.group(1).strip(), True), display))
        return f"\x00M{len(maths) - 1}\x00"

    src = re.sub(r"\$\$(.+?)\$\$", lambda m: take(m, True), src, flags=re.S)
    src = re.sub(r"(?<![\\$])\$(?!\$)(.+?)(?<!\\)\$", lambda m: take(m, False), src, flags=re.S)
    src = src.replace("\\$", "$")
    src = subst_vals(src, False)
    src = typo(src)

    toc, figs, labels = [], [0], {}

    def fig_html(kind, args, kw):
        figs[0] += 1
        n = figs[0]
        if "id" in kw:
            labels[kw["id"]] = n
        cap = args[1] if len(args) > 1 else ""
        fid = f' id="{kw["id"]}"' if "id" in kw else ""
        if kind == "fig":
            cls = "fig " + " ".join(a for a in args[2:] if a in ("narrow", "wide"))
            alt = html.escape(plain(cap), quote=True)
            return (f'<figure class="{cls.strip()}"{fid}><a class="zoom" href="{root}/assets/figures/{args[0]}">'
                    f'<img src="{root}/assets/figures/{args[0]}" alt="{alt}" loading="lazy"></a>'
                    f'<figcaption><span class="fig-n">Figure {n}</span> {cap}</figcaption></figure>')
        svg = (ROOT / "assets" / "figures" / args[0]).read_text(encoding="utf-8")
        return (f'<figure class="fig schema"{fid}><div class="schema-svg">{svg}</div>'
                f'<figcaption><span class="fig-n">Figure {n}</span> {cap}</figcaption></figure>')

    def expand(m):
        close, name, rest = m.group(1), m.group(2), m.group(3)
        args, kw = parse_args(rest)
        if name == "part":
            toc.append({"id": args[0], "kind": "part", "title": args[1]})
            return f'<h2 class="part" id="{args[0]}">{args[1]}</h2>'
        if name == "q":
            if close:
                return "</section>"
            toc.append({"id": args[0], "kind": "q", "n": args[1], "title": args[2]})
            return (f'<section class="q" id="{args[0]}"><h3><span class="qn">Question {args[1]}</span>'
                    f'<span class="qt">{args[2]}</span></h3>')
        if name == "enonce":
            return "</div>" if close else '<div class="enonce"><p class="enonce-label">Énoncé</p>'
        if name == "interp":
            return "</aside>" if close else ('<aside class="interp" aria-label="Interprétation et conclusion">'
                                             '<p class="interp-label">Interprétation et conclusion</p>')
        if name == "note":
            return "</aside>" if close else (f'<aside class="note"><p class="note-label">{args[0] if args else "Remarque"}</p>')
        if name in ("fig", "schema"):
            return fig_html(name, args, kw)
        if name == "table":
            return TABLES[args[0]]()
        if name == "ref":
            return f"\x00R{args[0]}\x00"
        raise ValueError(f"code court inconnu : {name}")

    def expand_all(text):
        out, pos = [], 0
        for m in SC.finditer(text):
            out.append(text[pos:m.start()])
            out.append(expand(m))
            pos = m.end()
        out.append(text[pos:])
        return "".join(out)

    src = expand_all(src)

    def unprotect(m):
        sc = protected[int(m.group(1))]
        mm = SC.match(sc)
        args, kw = parse_args(mm.group(3))
        if mm.group(2) == "code":
            return code_block(args[0], args[1], root)
        return fig_html("schema", args, kw)

    src = re.sub(r"\x00P(\d+)\x00", unprotect, src)
    src = re.sub(r"\x00R([\w-]+)\x00", lambda m: f'<a class="xref" href="#{m.group(1)}">figure {labels[m.group(1)]}</a>', src)
    src = re.sub(r"(\x00M\d+\x00)([\u00a0\u202f][:;?!])", r'<span class="nobr">\1\2</span>', src)
    rendered = render_math(maths)
    page["_math_plain"] = [t for t, _ in maths]
    src = re.sub(r"\x00M(\d+)\x00", lambda m: rendered[int(m.group(1))], src)
    for t in toc:
        t["title_html"] = re.sub(r"\x00M(\d+)\x00", lambda m: rendered[int(m.group(1))], t["title"])
        t["title_plain"] = plain(re.sub(r"\x00M(\d+)\x00", lambda m: maths[int(m.group(1))][0], t["title"]))
    return src, toc, figs[0]


# --------------------------------------------------------------------------- gabarits
def asset_version() -> str:
    import hashlib
    h = hashlib.sha1()
    for rel in ("assets/css/site.css", "assets/js/site.js", "assets/css/fonts.css"):
        h.update((ROOT / rel).read_bytes())
    return h.hexdigest()[:10]


VERSION = asset_version()


def head(title: str, root: str, desc: str) -> str:
    v = VERSION
    return f"""<!doctype html>
<html lang="fr" data-theme="light" data-root="{root}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc, quote=True)}">
<meta name="color-scheme" content="light dark">
<script>try{{var t=localStorage.getItem("tp-theme");if(t)document.documentElement.setAttribute("data-theme",t)}}catch(e){{}}</script>
<link rel="icon" href="{root}/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}/assets/css/fonts.css">
<link rel="stylesheet" href="{root}/assets/vendor/katex/katex.min.css">
<link rel="stylesheet" href="{root}/assets/css/site.css?v={v}">
<script defer src="{root}/assets/js/search-index.js?v={v}"></script>
<script defer src="{root}/assets/js/site.js?v={v}"></script>
</head>
"""


def topbar(root: str, crumbs: str, page_tools: bool) -> str:
    tools = ""
    if page_tools:
        tools = (f'<button type="button" class="tb-btn only-narrow" data-open="sidebar" aria-label="Ouvrir la liste des TP">{ICON["menu"]}</button>')
    right = (f'<button type="button" class="tb-btn tb-search" data-action="search" aria-label="Rechercher">{ICON["search"]}'
             f'<span class="tb-label">Rechercher</span><kbd>/</kbd></button>'
             f'<button type="button" class="tb-btn" data-action="theme" aria-label="Basculer le thème clair ou sombre">{ICON["theme"]}</button>')
    if page_tools:
        right += (f'<button type="button" class="tb-btn" data-action="print" aria-label="Imprimer ou exporter en PDF">{ICON["print"]}'
                  f'<span class="tb-label">Imprimer / PDF</span></button>'
                  f'<button type="button" class="tb-btn only-medium" data-open="toc" aria-label="Ouvrir le sommaire">{ICON["toc"]}</button>')
    return (f'<header class="topbar"><div class="tb-left">{tools}<a class="brand" href="{root}/index.html">{LOGO}'
            f'<span>Comptes rendus de TP</span></a><nav class="crumbs" aria-label="Fil d\'Ariane">{crumbs}</nav></div>'
            f'<div class="tb-right">{right}</div></header>')


def sidebar(root: str, pages: list[dict], current: str | None) -> str:
    out = ['<nav class="sidebar" id="sidebar" aria-label="Travaux pratiques"><div class="sb-inner">']
    for mod, info in MODULES.items():
        out.append(f'<p class="sb-mod">{info["nom"]}</p><ol class="sb-list">')
        for p in [p for p in pages if p["module"] == mod]:
            cur = ' aria-current="page"' if p["id"] == current else ""
            out.append(f'<li><a href="{root}/pages/{p["id"]}.html"{cur}><span class="sb-n">TP{p["num"]}</span>'
                       f'<span class="sb-t">{p["titre"]}</span></a></li>')
        out.append("</ol>")
    out.append(f'<p class="sb-mod">Fichiers</p><ul class="sb-files">'
               f'<li><a href="{root}/index.html#fichiers">Scripts MATLAB et modèles Simulink</a></li>'
               f'<li><a href="{root}/pages/audit.html">Rapport d\'audit des TP de traitement du signal</a></li>'
               f'<li><a href="{SITE["depot"]}">Dépôt GitHub (code source)</a></li></ul>')
    out.append("</div></nav>")
    return "".join(out)


def toc_html(toc: list[dict]) -> str:
    items = []
    for t in toc:
        if t["kind"] == "part":
            items.append(f'<li class="toc-part"><a href="#{t["id"]}">{t["title_html"]}</a></li>')
        else:
            items.append(f'<li class="toc-q"><a href="#{t["id"]}"><span class="toc-n">Q{t["n"]}</span>'
                         f'<span class="toc-t">{t["title_html"]}</span></a></li>')
    return ('<aside class="toc" id="toc" aria-label="Sommaire du compte rendu"><div class="toc-inner">'
            '<p class="toc-title">Sommaire</p><ol class="toc-list">' + "".join(items) + "</ol></div></aside>")


def cartouche(p: dict, nq: int, nf: int, root: str) -> str:
    mod = MODULES[p["module"]]["nom"]
    scripts = "".join(f'<a href="{root}/{s}" download>{Path(s).name}</a>' for s in p["scripts"])
    slx = ""
    if p.get("slx"):
        slx = (f'<div class="ct-cell ct-full"><span class="ct-k">Modèles Simulink</span><span class="ct-v ct-files">'
               + "".join(f'<span>{s}</span>' for s in p["slx"])
               + f'<a href="{root}/{p["generateur"]}" download>{Path(p["generateur"]).name}</a></span></div>')
    f = SITE["identite"]
    return f"""<div class="cartouche" role="group" aria-label="Cartouche du compte rendu">
<div class="ct-cell ct-wide"><span class="ct-k">Module</span><span class="ct-v">{mod}</span></div>
<div class="ct-cell"><span class="ct-k">Travaux pratiques</span><span class="ct-v">TP {p['num']}</span></div>
<div class="ct-cell ct-wide2"><span class="ct-k">Noms et prénoms</span><span class="ct-v ct-fill">{f['noms']}</span></div>
<div class="ct-cell"><span class="ct-k">Groupe</span><span class="ct-v ct-fill">{f['groupe']}</span></div>
<div class="ct-cell ct-wide"><span class="ct-k">Enseignant</span><span class="ct-v ct-fill">{f['enseignant']}</span></div>
<div class="ct-cell"><span class="ct-k">Date</span><span class="ct-v ct-fill">{f['date']}</span></div>
<div class="ct-cell ct-wide"><span class="ct-k">Scripts MATLAB</span><span class="ct-v ct-files">{scripts}</span></div>
<div class="ct-cell"><span class="ct-k">Contenu</span><span class="ct-v">{nq} questions, {nf} figures</span></div>
{slx}</div>"""


def footer(root: str) -> str:
    return (f'<footer class="foot"><p>Figures recalculées par les scripts Python jumeaux de <code>tools/</code> '
            f'(mêmes algorithmes que les scripts MATLAB). Formules rendues avec KaTeX, code coloré au build. '
            f'Généré le {dt.date.today().strftime("%d/%m/%Y")}. <a href="{SITE["depot"]}">Code source sur GitHub</a>.</p></footer>')


def dialogs(root: str) -> str:
    return (f'<div class="search-dlg" id="search-dlg" hidden><div class="sd-box" role="dialog" aria-modal="true" aria-label="Recherche">'
            f'<div class="sd-head">{ICON["search"]}<input id="sd-input" type="search" autocomplete="off" '
            f'placeholder="Notion, TP ou question (Shannon, Jury, PID, MCC...)" aria-label="Rechercher">'
            f'<button type="button" class="tb-btn" data-action="close-search" aria-label="Fermer">{ICON["close"]}</button></div>'
            f'<ol class="sd-results" id="sd-results"></ol><p class="sd-hint">Entrée pour ouvrir, Échap pour fermer</p></div></div>'
            f'<div class="lightbox" id="lightbox" hidden><button type="button" class="lb-close" aria-label="Fermer la figure">{ICON["close"]}</button>'
            f'<div class="lb-stage"><img alt=""></div><p class="lb-cap"></p></div>')


def page_html(p: dict, body: str, toc: list[dict], nf: int, pages: list[dict]) -> str:
    root = ".."
    mod = MODULES[p["module"]]
    crumbs = (f'<a href="{root}/index.html">Accueil</a><span aria-hidden="true">/</span>'
              f'<a href="{root}/index.html#{p["module"]}">{mod["nom"]}</a><span aria-hidden="true">/</span>'
              f'<span aria-current="page">TP {p["num"]}</span>')
    nq = sum(1 for t in toc if t["kind"] == "q")
    idx = pages.index(p)
    prev_ = pages[idx - 1] if idx > 0 else None
    next_ = pages[idx + 1] if idx + 1 < len(pages) else None
    pn = '<nav class="prevnext" aria-label="TP précédent et suivant">'
    if prev_:
        pn += (f'<a class="pn-prev" href="{prev_["id"]}.html"><span class="pn-k">Précédent</span>'
               f'<span class="pn-t">{MODULES[prev_["module"]]["nom"]}, TP {prev_["num"]} : {prev_["titre"]}</span></a>')
    if next_:
        pn += (f'<a class="pn-next" href="{next_["id"]}.html"><span class="pn-k">Suivant</span>'
               f'<span class="pn-t">{MODULES[next_["module"]]["nom"]}, TP {next_["num"]} : {next_["titre"]}</span></a>')
    pn += "</nav>"
    title = f"TP {p['num']} : {p['titre']} | {mod['nom']}"
    return (head(title, root, p["resume"]) + '<body class="page-cr">' + topbar(root, crumbs, True)
            + '<div class="layout">' + sidebar(root, pages, p["id"])
            + f'<main class="article" id="contenu"><header class="cr-head"><p class="cr-mod">{mod["nom"]}, TP {p["num"]}</p>'
            + f'<h1>{p["titre"]}</h1>'
            + f'<p class="cr-sub">{p["sous_titre"]}</p>'
            + cartouche(p, nq, nf, root) + "</header>" + body + pn + "</main>"
            + toc_html(toc) + "</div>" + footer(root) + dialogs(root) + "</body></html>\n")


# --------------------------------------------------------------------------- tableau de bord
def hero_svg() -> str:
    import math
    W, H, x0, y0, A = 560, 230, 30, 120, 78
    tmax = 4 * math.pi
    sx = (W - 2 * x0) / tmax
    pts = [(x0 + t * sx, y0 - A * math.sin(t) * math.exp(-0.06 * t)) for t in [i * tmax / 400 for i in range(401)]]
    sine = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    T = tmax / 22
    stems, stair = [], []
    prev = None
    for k in range(23):
        t = k * T
        v = math.sin(t) * math.exp(-0.06 * t)
        x, y = x0 + t * sx, y0 - A * v
        stems.append(f'<g class="hs" style="--i:{k}"><line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y:.1f}"/>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6"/></g>')
        if prev is None:
            stair.append(f"M{x:.1f},{y:.1f}")
        else:
            stair.append(f"H{x:.1f} V{y:.1f}")
        prev = y
    stair.append(f"H{x0 + tmax * sx:.1f}")
    return (f'<svg class="hero-svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="hero-t">'
            f'<title id="hero-t">Un signal continu, ses échantillons et la sortie du bloqueur d\'ordre zéro</title>'
            f'<line class="h-axis" x1="{x0}" y1="{y0}" x2="{W - 10}" y2="{y0}"/>'
            f'<path class="h-sine" d="{sine}" pathLength="1"/>'
            f'<path class="h-stair" d="{" ".join(stair)}" pathLength="1"/>'
            f'<g class="h-stems">{"".join(stems)}</g>'
            f'<text class="h-lab" x="{W - 12}" y="{y0 + 18}" text-anchor="end">t</text>'
            f'<text class="h-lab" x="{x0 + 6}" y="26">x(t), x[n] et sortie du bloqueur</text></svg>')


def index_html(pages: list[dict]) -> str:
    root = "."
    rows = []
    for mod, info in MODULES.items():
        rows.append(f'<section class="mod" id="{mod}"><h2>{info["nom"]}</h2><ol class="tp-rows">')
        for p in [p for p in pages if p["module"] == mod]:
            qs = [t for t in p["toc"] if t["kind"] == "q"]
            stems = "".join(f'<a class="st" href="pages/{p["id"]}.html#{t["id"]}" title="Question {t["n"]} : '
                            f'{html.escape(t["title_plain"], quote=True)}"><span class="st-l"></span>'
                            f'<span class="st-d"></span></a>' for t in qs)
            notions = " ".join(f'<span class="tag">{n}</span>' for n in p["notions"][:6])
            files = "".join(f'<a href="{s}" download>{Path(s).name}</a>' for s in p["scripts"])
            if p.get("generateur"):
                files += f'<a href="{p["generateur"]}" download>{Path(p["generateur"]).name}</a>'
            rows.append(
                f'<li class="tp-row" data-page="{p["id"]}" data-notions="{html.escape(norm(" ".join(p["notions"])), quote=True)}" '
                f'data-text="{html.escape(norm(p["titre"] + " " + p["sous_titre"]), quote=True)}">'
                f'<a class="tp-main" href="pages/{p["id"]}.html"><span class="tp-n">TP {p["num"]}</span>'
                f'<span class="tp-t">{p["titre"]}</span><span class="tp-s">{p["sous_titre"]}</span></a>'
                f'<div class="tp-stems" aria-label="{len(qs)} questions, chacune suivie de son interprétation">{stems}'
                f'<span class="tp-count">{len(qs)} questions, {p["nfig"]} figures</span></div>'
                f'<div class="tp-notions">{notions}</div><div class="tp-files">{files}</div></li>')
        rows.append("</ol></section>")
    chips = "".join(f'<button type="button" class="chip" data-notion="{html.escape(norm(c), quote=True)}">{c}</button>'
                    for c in SITE["notions_filtres"])
    total_q = sum(sum(1 for t in p["toc"] if t["kind"] == "q") for p in pages)
    total_f = sum(p["nfig"] for p in pages)
    files_rows = []
    for p in pages:
        for s in p["scripts"]:
            files_rows.append(f'<tr><td>{MODULES[p["module"]]["nom"]}</td><td>TP {p["num"]}</td>'
                              f'<td><a href="{s}" download>{Path(s).name}</a></td><td>Script d\'analyse, une section par question</td></tr>')
        if p.get("generateur"):
            files_rows.append(f'<tr><td>{MODULES[p["module"]]["nom"]}</td><td>TP {p["num"]}</td>'
                              f'<td><a href="{p["generateur"]}" download>{Path(p["generateur"]).name}</a></td>'
                              f'<td>Génère {", ".join(p["slx"])}</td></tr>')
    files_rows.append('<tr><td>Automatique échantillonnée</td><td>TP 1 à 4</td><td><a href="automatique-echantillonnee/run_all_generate_slx.m" download>run_all_generate_slx.m</a></td>'
                      '<td>Génère les 8 modèles Simulink en une commande</td></tr>')
    body = f"""<body class="page-home">{topbar(root, '<span aria-current="page">Accueil</span>', False)}
<main class="home">
<section class="hero">
<div class="hero-text">
<h1>Comptes rendus de travaux pratiques</h1>
<p class="lede">Traitement du signal et automatique échantillonnée : {len(pages)} TP rédigés question par question, chaque réponse suivie de son interprétation, avec les scripts MATLAB et les modèles Simulink qui les produisent.</p>
<p class="hero-meta"><span>{total_q} questions traitées</span><span>{total_f} figures</span><span>8 modèles Simulink générés par script</span></p>
</div>
<figure class="hero-fig">{hero_svg()}<figcaption>Échantillonner puis bloquer : le fil commun des deux modules.</figcaption></figure>
</section>
<section class="finder" aria-label="Recherche par notion">
<div class="finder-box">{ICON["search"]}<input id="home-search" type="search" autocomplete="off" placeholder="Chercher une notion, un TP, une question" aria-label="Chercher une notion, un TP, une question"></div>
<div class="chips" role="group" aria-label="Filtrer par notion">{chips}</div>
<ol class="home-results" id="home-results" hidden></ol>
</section>
<div class="mods">{"".join(rows)}</div>
<section class="files" id="fichiers"><h2>Scripts MATLAB et modèles Simulink</h2>
<p>MATLAB n'étant pas installé sur la machine de rédaction, les fichiers <code>.slx</code> ne sont pas versionnés : ils se génèrent en une commande depuis MATLAB. Les figures des comptes rendus viennent des scripts Python jumeaux de <code>tools/</code>, qui appliquent les mêmes algorithmes.</p>
<pre class="cmd"><code>&gt;&gt; cd automatique-echantillonnee
&gt;&gt; run_all_generate_slx          % crée les 8 modèles .slx
&gt;&gt; run_all_generate_slx(true)    % et exécute les 4 scripts d'analyse</code></pre>
<div class="tbl-wrap"><table class="tbl"><tr><th>Module</th><th>TP</th><th>Fichier</th><th>Rôle</th></tr>{"".join(files_rows)}</table></div>
<p class="files-more"><a href="pages/audit.html">Rapport d'audit des TP de traitement du signal</a> et <a href="{SITE["depot"]}">dépôt GitHub</a> (README et historique des modifications).</p>
</section>
</main>{footer(root)}{dialogs(root)}</body></html>
"""
    return head("Comptes rendus de TP : traitement du signal et automatique échantillonnée", root,
                "Comptes rendus des TP de traitement du signal et d'automatique échantillonnée, scripts MATLAB et modèles Simulink.") + body


def audit_html(pages: list[dict]) -> str:
    """Rapport d'audit (AUDIT.md) mis en page avec le gabarit du site."""
    import markdown
    md = (ROOT / "AUDIT.md").read_text(encoding="utf-8")
    body = markdown.markdown(md, extensions=["tables"])
    body = body.replace("<table>", '<div class="tbl-wrap"><table class="tbl">').replace("</table>", "</table></div>")
    body = re.sub(r"<h1>.*?</h1>", "", body, count=1, flags=re.S)
    body = typo(body)
    root = ".."
    crumbs = (f'<a href="{root}/index.html">Accueil</a><span aria-hidden="true">/</span>'
              f'<span aria-current="page">Rapport d\'audit</span>')
    return (head("Rapport d'audit des TP de traitement du signal", root,
                 "Audit des comptes rendus et des scripts MATLAB des TP de traitement du signal.")
            + '<body class="page-cr page-audit">' + topbar(root, crumbs, False)
            + '<div class="layout layout-audit">' + sidebar(root, pages, None)
            + '<main class="article audit" id="contenu"><header class="cr-head">'
            + '<p class="cr-mod">Traitement du signal, TP 1 à 4</p><h1>Rapport d\'audit</h1>'
            + '<p class="cr-sub">Vérification des comptes rendus et des scripts MATLAB, corrections appliquées</p></header>'
            + body + "</main></div>" + footer(root) + dialogs(root) + "</body></html>\n")


# --------------------------------------------------------------------------- principal
def main() -> None:
    pages = []
    sources = sorted(ROOT.glob("traitement-signal/TP*/compte-rendu.src.html")) + sorted(
        ROOT.glob("automatique-echantillonnee/TP*/compte-rendu.src.html"))
    for path in sources:
        txt = path.read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---\n(.*)", txt, re.S)
        meta = {}
        for line in m.group(1).splitlines():
            if ":" in line:
                k, _, v = line.partition(":")
                meta[k.strip()] = v.strip()
        meta["num"] = int(meta["num"])
        meta["scripts"] = [s.strip() for s in meta["scripts"].split(",")]
        meta["slx"] = [s.strip() for s in meta.get("slx", "").split(",") if s.strip()]
        meta["notions"] = [s.strip() for s in meta["notions"].split(",")]
        meta["src"] = m.group(2)
        pages.append(meta)
    order = {"ts": 0, "ae": 1}
    pages.sort(key=lambda p: (order[p["module"]], p["num"]))
    PAGES.mkdir(exist_ok=True)
    index = []
    for p in pages:
        body, toc, nf = build_body(p["src"], p, "..")
        p["toc"], p["nfig"] = toc, nf
        (PAGES / f"{p['id']}.html").write_text(page_html(p, body, toc, nf, pages), encoding="utf-8")
        sections = re.split(r'(?=<section class="q" id=")|(?=<h2 class="part" id=")', body)
        for t in toc:
            chunk = next((s for s in sections if f'id="{t["id"]}"' in s[:80]), "")
            txt = re.sub(r"<h3>.*?</h3>|<h2[^>]*>.*?</h2>", " ", chunk, flags=re.S)
            txt = re.sub(r'<span class="katex-mathml">.*?</span>', " ", txt, flags=re.S)
            txt = re.sub(r'<div class="code".*?</div></pre></div>', " ", txt, flags=re.S)
            index.append({"href": f"pages/{p['id']}.html#{t['id']}", "mod": MODULES[p["module"]]["nom"],
                          "tp": f"TP {p['num']}", "page": p["titre"],
                          "q": (f"Question {t['n']}" if t["kind"] == "q" else "Partie"),
                          "title": t["title_plain"], "text": plain(txt)[:600],
                          "notions": " ".join(p["notions"])})
        print(f"  {p['id']}: {sum(1 for t in toc if t['kind'] == 'q')} questions, {nf} figures")
    (ROOT / "index.html").write_text(index_html(pages), encoding="utf-8")
    (PAGES / "audit.html").write_text(audit_html(pages), encoding="utf-8")
    (ROOT / "assets" / "js" / "search-index.js").write_text(
        "/* Genere par tools/build_site.py */\nwindow.TP_INDEX = " + json.dumps(index, ensure_ascii=False) + ";\n",
        encoding="utf-8")
    print(f"Site genere : {len(pages)} comptes rendus, {len(index)} entrees de recherche.")


if __name__ == "__main__":
    main()
