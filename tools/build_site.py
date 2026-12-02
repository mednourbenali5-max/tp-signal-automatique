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
    "ts": {"nom": "Traitement du signal", "dossier": "traitement-signal",
           "desc": "Signaux discrets, convolution, transformée de Fourier discrète et filtres numériques"},
    "ae": {"nom": "Automatique échantillonnée", "dossier": "automatique-echantillonnee",
           "desc": "Simulink, discrétisation, stabilité et précision, correcteurs PID"},
}
RES = {k: json.loads((DATA / f"{k}.json").read_text(encoding="utf-8")) for k in ("ts", "ae")}
ID = SITE["identite"]


def liste_noms(noms: list[str], balise: str = "") -> str:
    """« A et B », « A, B et C » ; chaque nom peut etre entoure d'une balise de classe nm."""
    items = [f'<{balise} class="nm">{n}</{balise}>' if balise else n for n in noms]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " et " + items[-1]


NOMS = liste_noms(ID["etudiants"])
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
    "bulb": _i('<path d="M9.5 18h5M10.5 21h3"/><path d="M12 3.5a5.8 5.8 0 0 0-3.4 10.5c.7.5 1.1 1.3 1.1 2.1v.4h4.6v-.4'
               'c0-.8.4-1.6 1.1-2.1A5.8 5.8 0 0 0 12 3.5z"/>'),
    "info": _i('<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5M12 7.6v.2"/>'),
}
# Logo : un petit ecran d'oscilloscope, sinusoide (voie cyan) et ses echantillons (voie magenta)
LOGO = ('<svg class="logo" viewBox="0 0 32 32" width="30" height="30" aria-hidden="true">'
        '<rect class="lg-bg" x="1" y="2" width="30" height="28" rx="8"/>'
        '<path d="M5 16H27" stroke="#ffffff" stroke-opacity=".22" stroke-width="1"/>'
        '<path d="M5 16Q8.5 6 12 16T19 16T26 16" fill="none" stroke="#4fd8e4" stroke-width="2" stroke-linecap="round"/>'
        '<path d="M8.5 16V11M15.5 16V21M22.5 16V11" stroke="#ff6fa8" stroke-width="1.6" stroke-linecap="round"/>'
        '<circle cx="8.5" cy="11" r="1.9" fill="#ff6fa8"/><circle cx="15.5" cy="21" r="1.9" fill="#ff6fa8"/>'
        '<circle cx="22.5" cy="11" r="1.9" fill="#ff6fa8"/></svg>')


# --------------------------------------------------------------------------- vignettes des TP
def glyph(body: str) -> str:
    return ('<svg class="glyph" viewBox="0 0 48 48" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')


def _stems(base: float, pts) -> str:
    return "".join(f'<path d="M{x} {base}V{y}"/><circle cx="{x}" cy="{y}" r="2.6" fill="currentColor" stroke="none"/>'
                   for x, y in pts)


_FAINT = 'stroke-opacity=".4"'
_DOT = 'r="2.6" fill="currentColor" stroke="none"'
GLYPHS = {
    # signaux discrets : une sinusoide echantillonnee
    "ts-tp1": glyph(f'<path d="M4 28H44" {_FAINT}/>'
                    + _stems(28, [(8, 21.7), (14.5, 14.7), (21, 17.5), (27.5, 31.5), (34, 39.9), (40.5, 36.4)])),
    # convolution : fenetre glissante et triangle resultant
    "ts-tp2": glyph(f'<path d="M4 37H44" {_FAINT}/><path d="M8 37L24 13L40 37"/>'
                    '<path d="M17 37V25H31V37" stroke-dasharray="3.2 3.2" stroke-width="1.8"/>'),
    # TFD : raie principale et fuite spectrale
    "ts-tp3": glyph(f'<path d="M4 39H44" {_FAINT}/>'
                    + "".join(f'<path d="M{x} 39V{y}" stroke-width="3"/>'
                              for x, y in [(9, 36), (14, 34), (19, 29), (24, 13), (29, 29), (34, 34), (39, 36)])
                    + f'<circle cx="24" cy="13" {_DOT}/>'),
    # filtres numeriques : gain d'un passe-bas et point a -3 dB
    "ts-tp4": glyph(f'<path d="M7 7V40H44" {_FAINT}/><path d="M8 14H18C24 14 26 15.5 28 19C31 25 34 34 43 37"/>'
                    f'<circle cx="26.6" cy="17.2" {_DOT}/>'),
    # Simulink : un bloc du premier ordre
    "ae-tp1": glyph('<path d="M3 24H12M8.5 20.5L12 24L8.5 27.5"/><rect x="13" y="14" width="22" height="20" rx="4"/>'
                    '<path d="M16.5 30C19 22 23 19.5 31.5 19"/><path d="M35 24H45M41.5 20.5L45 24L41.5 27.5"/>'),
    # discretisation : escalier du bloqueur sur le signal continu
    "ae-tp2": glyph(f'<path d="M6 38C16 37 26 23 42 11" {_FAINT}/>'
                    '<path d="M6 38H12V35.5H18V30.5H24V24.5H30V18.5H36V13.5H42"/>'),
    # stabilite : poles dans le cercle unite
    "ae-tp3": glyph(f'<path d="M4 24H44M24 4V44" {_FAINT}/><circle cx="24" cy="24" r="16"/>'
                    '<path d="M29 15L33 19M33 15L29 19M29 29L33 33M33 29L29 33"/><circle cx="15" cy="24" r="2.6"/>'),
    # PID : reponse indicielle avec depassement
    "ae-tp4": glyph(f'<path d="M6 17H44" stroke-dasharray="3 3" {_FAINT}/>'
                    '<path d="M6 40C11 40 12 12 18 12C23 12 24 20 28 19.5C32 19 34 16.5 38 17C40 17.2 42 17 44 17"/>'),
}
MOD_GLYPHS = {
    "ts": glyph(f'<path d="M4 24H44" {_FAINT}/><path d="M4 24Q10 8 16 24T28 24T40 24"/>'
                + _stems(24, [(10, 16), (22, 32), (34, 16)])),
    "ae": glyph('<circle cx="11" cy="20" r="4"/><path d="M2 20H7M15 20H20"/><rect x="20" y="13" width="14" height="14" rx="3"/>'
                '<path d="M34 20H46M40 20V35H11V24"/>'),
}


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
                                             f'<p class="interp-label">{ICON["bulb"]}Interprétation et conclusion</p>')
        if name == "note":
            return "</aside>" if close else (f'<aside class="note"><p class="note-label">{ICON["info"]}'
                                             f'{args[0] if args else "Remarque"}</p>')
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
    # une formule en ligne reste collee a sa ponctuation : ni virgule ni deux-points en debut de
    # ligne. Chrome coupe apres un bloc en ligne meme devant une virgule (le word joiner n'y fait
    # rien) : seul nowrap tient. Les formules longues redeviennent secables sur petit ecran.
    def glue(m):
        tex, display = maths[int(m.group(2))]
        if display or not (m.group(1) or m.group(3)):
            return m.group(0)
        cls = "nobr" if len(tex) <= 32 else "nobr nobr-long"
        return f'<span class="{cls}">{m.group(0)}</span>'

    src = re.sub(r"(\(?)\x00M(\d+)\x00((?:[\u00a0\u202f][:;?!])|[,.)]+)?", glue, src)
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
        out.append(f'<div class="sb-group mod-{mod}"><p class="sb-mod">{info["nom"]}</p><ol class="sb-list">')
        for p in [p for p in pages if p["module"] == mod]:
            cur = ' aria-current="page"' if p["id"] == current else ""
            out.append(f'<li><a href="{root}/pages/{p["id"]}.html"{cur}><span class="sb-n">TP{p["num"]}</span>'
                       f'<span class="sb-t">{p["titre"]}</span></a></li>')
        out.append("</ol></div>")
    out.append(f'<div class="sb-group"><p class="sb-mod sb-plain">Fichiers</p><ul class="sb-files">'
               f'<li><a href="{root}/index.html#fichiers">Scripts MATLAB et modèles Simulink</a></li>'
               f'<li><a href="{SITE["depot"]}">Dépôt GitHub (code source)</a></li></ul></div>')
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


def cartouche(p: dict, root: str) -> str:
    mod = MODULES[p["module"]]["nom"]
    scripts = "".join(f'<a href="{root}/{s}" download>{Path(s).name}</a>' for s in p["scripts"])
    slx = ""
    if p.get("slx"):
        slx = (f'<div class="ct-cell ct-full"><span class="ct-k">Modèles Simulink</span><span class="ct-v ct-files">'
               + "".join(f'<span>{s}</span>' for s in p["slx"])
               + f'<a href="{root}/{p["generateur"]}" download>{Path(p["generateur"]).name}</a></span></div>')
    return f"""<div class="cartouche" role="group" aria-label="Cartouche du compte rendu">
<div class="ct-cell ct-3"><span class="ct-k">Module</span><span class="ct-v">{mod}</span></div>
<div class="ct-cell ct-tp"><span class="ct-k">Travaux pratiques</span><span class="ct-v">TP {p['num']}</span></div>
<div class="ct-cell ct-3"><span class="ct-k">Noms et prénoms</span><span class="ct-v">{NOMS}</span></div>
<div class="ct-cell"><span class="ct-k">Groupe</span><span class="ct-v">{ID['groupe']}</span></div>
<div class="ct-cell ct-2"><span class="ct-k">Enseignant</span><span class="ct-v">{ID['enseignant']}</span></div>
<div class="ct-cell ct-2"><span class="ct-k">Scripts MATLAB</span><span class="ct-v ct-files">{scripts}</span></div>
{slx}</div>"""


def footer(root: str) -> str:
    return (f'<footer class="foot"><p class="foot-who">Réalisé par {liste_noms(ID["etudiants"], "strong")}, '
            f'groupe {ID["groupe"]}. Enseignant : {ID["enseignant"]}.</p>'
            f'<p class="foot-tech">Figures recalculées par les scripts Python jumeaux de <code>tools/</code> '
            f'(mêmes algorithmes que les scripts MATLAB), formules rendues avec KaTeX. '
            f'<a href="{SITE["depot"]}">Code source sur GitHub</a>.</p></footer>')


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
    idx = pages.index(p)
    prev_ = pages[idx - 1] if idx > 0 else None
    next_ = pages[idx + 1] if idx + 1 < len(pages) else None
    pn = '<nav class="prevnext" aria-label="TP précédent et suivant">'
    if prev_:
        pn += (f'<a class="pn-prev mod-{prev_["module"]}" href="{prev_["id"]}.html"><span class="pn-k">Précédent</span>'
               f'<span class="pn-t">{MODULES[prev_["module"]]["nom"]}, TP {prev_["num"]} : {prev_["titre"]}</span></a>')
    if next_:
        pn += (f'<a class="pn-next mod-{next_["module"]}" href="{next_["id"]}.html"><span class="pn-k">Suivant</span>'
               f'<span class="pn-t">{MODULES[next_["module"]]["nom"]}, TP {next_["num"]} : {next_["titre"]}</span></a>')
    pn += "</nav>"
    title = f"TP {p['num']} : {p['titre']} | {mod['nom']}"
    return (head(title, root, p["resume"]) + f'<body class="page-cr mod-{p["module"]}">' + topbar(root, crumbs, True)
            + '<div class="layout">' + sidebar(root, pages, p["id"])
            + '<main class="article" id="contenu"><header class="cr-head"><div class="cr-top">'
            + f'<span class="medal medal-lg">{GLYPHS.get(p["id"], MOD_GLYPHS[p["module"]])}</span><div class="cr-titles">'
            + f'<p class="cr-mod">{mod["nom"]}, TP {p["num"]}</p>'
            + f'<h1>{p["titre"]}</h1>'
            + f'<p class="cr-sub">{p["sous_titre"]}</p></div></div>'
            + cartouche(p, root) + "</header>" + body + pn + "</main>"
            + toc_html(toc) + "</div>" + footer(root) + dialogs(root) + "</body></html>\n")


# --------------------------------------------------------------------------- tableau de bord
# Oscilloscope de l'accueil : sinusoide de f0 Hz, echantillons a fe, sortie du bloqueur d'ordre zero.
# Le curseur (site.js) recalcule les traces ; ce rendu initial sert aussi sans JavaScript.
SCOPE = {"f0": 2.0, "phi": 0.5, "twin": 2.0, "fe": [1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8, 10, 12, 16, 20, 25], "defaut": 10}


def fr_hz(v: float) -> str:
    return f"{v:g}".replace(".", ",")


def scope_status(fe: float) -> str:
    """Texte d'etat du cas fe > 2 f0 (meme phrase que celle de site.js)."""
    f0 = SCOPE["f0"]
    return (f"f<sub>e</sub> = {fr_hz(fe)} Hz, soit {fr_hz(fe / f0)} échantillons par période : "
            f"la condition de Shannon (f<sub>e</sub> &gt; 2f<sub>0</sub> = {fr_hz(2 * f0)} Hz) est respectée "
            "et le bloqueur suit le signal.")


def scope_html() -> str:
    import math
    f0, phi, tw, fe = SCOPE["f0"], SCOPE["phi"], SCOPE["twin"], SCOPE["defaut"]
    W, H, YC, A = 600, 300, 150, 100

    def X(t: float) -> str:
        return f"{W * t / tw:.1f}"

    def Y(v: float) -> str:
        return f"{YC - A * v:.1f}"

    grid = ("".join(f"M{60 * i} 0V{H}" for i in range(1, 10) if i != 5)
            + "".join(f"M0 {50 * j}H{W}" for j in range(1, 6) if j != 3))
    ticks = ("".join(f"M{12 * i} {YC - 4}V{YC + 4}" for i in range(1, 50) if i % 5)
             + "".join(f"M{W // 2 - 4} {10 * j}H{W // 2 + 4}" for j in range(1, 30) if j % 5))
    sig = "M" + "L".join(f"{X(tw * i / 400)},{Y(math.sin(2 * math.pi * f0 * tw * i / 400 + phi))}" for i in range(401))
    stems, stair = [], []
    for k in range(int(tw * fe + 1e-9) + 1):
        t = k / fe
        v = math.sin(2 * math.pi * f0 * t + phi)
        stems.append(f'<g class="hs" style="--i:{k}"><line x1="{X(t)}" y1="{YC}" x2="{X(t)}" y2="{Y(v)}"/>'
                     f'<circle cx="{X(t)}" cy="{Y(v)}" r="4.2"/></g>')
        stair.append((f"H{X(t)}V" if k else f"M{X(t)},") + Y(v))
    stair.append(f"H{W}")
    svg = (f'<svg class="scope-svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="scope-t">'
           f'<title id="scope-t">Écran d\'oscilloscope : une sinusoïde de {fr_hz(f0)} Hz, ses échantillons '
           'et la sortie du bloqueur d\'ordre zéro</title>'
           '<defs><filter id="glow" x="-5%" y="-10%" width="110%" height="120%"><feGaussianBlur stdDeviation="2.2" result="b"/>'
           '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
           f'<rect class="sc-bg" width="{W}" height="{H}" rx="10"/>'
           f'<path class="sc-grid" d="{grid}"/>'
           f'<path class="sc-axis" d="M{W // 2} 0V{H}M0 {YC}H{W}{ticks}"/>'
           '<g filter="url(#glow)">'
           f'<path class="tr1" d="{sig}" pathLength="1"/>'
           f'<path class="tr3" d="{"".join(stair)}" pathLength="1"/>'
           '<path class="tr4"/>'
           f'<g class="tr2">{"".join(stems)}</g></g></svg>')
    data = html.escape(json.dumps({k: SCOPE[k] for k in ("f0", "phi", "twin", "fe")}), quote=True)
    idx = SCOPE["fe"].index(fe)
    return (f'<div class="scope" id="scope" data-scope="{data}">{svg}'
            '<div class="scope-legend">'
            f'<span class="ch ch-1">x(t), sinusoïde de {fr_hz(f0)} Hz</span><span class="ch ch-2">x[n], échantillons</span>'
            '<span class="ch ch-3">sortie du bloqueur</span><span class="ch ch-4">sinusoïde apparente</span></div>'
            '<div class="scope-ctl" hidden><label for="fe-range">Fréquence d\'échantillonnage</label>'
            f'<input id="fe-range" type="range" min="0" max="{len(SCOPE["fe"]) - 1}" step="1" value="{idx}" '
            f'aria-valuetext="{fr_hz(fe)} Hz"><output id="fe-out" for="fe-range">f<sub>e</sub> = {fr_hz(fe)} Hz</output></div>'
            f'<p class="scope-status" id="scope-status" aria-live="polite">{scope_status(fe)}</p></div>')


def stem_height(words: int, wmax: int) -> float:
    """Hauteur d'une tige du tableau de bord, proportionnelle a la longueur de la reponse."""
    return 6 + 42 * words / wmax


def index_html(pages: list[dict]) -> str:
    root = "."
    wmax = max(max(p["qwords"].values()) for p in pages)
    rows = []
    for mod, info in MODULES.items():
        mp = [p for p in pages if p["module"] == mod]
        rows.append(f'<section class="mod mod-{mod}" id="{mod}"><header class="mod-head">'
                    f'<span class="medal">{MOD_GLYPHS[mod]}</span><div><h2>{info["nom"]}</h2>'
                    f'<p class="mod-desc">{info["desc"]} : {len(mp)} TP, {sum(len(p["qwords"]) for p in mp)} questions, '
                    f'{sum(p["nfig"] for p in mp)} figures.</p></div></header><ol class="tp-rows">')
        for p in mp:
            qs = [t for t in p["toc"] if t["kind"] == "q"]
            stems = "".join(f'<a class="st" href="pages/{p["id"]}.html#{t["id"]}" '
                            f'style="--h:{stem_height(p["qwords"][t["id"]], wmax):.0f}px" title="Question {t["n"]} : '
                            f'{html.escape(t["title_plain"], quote=True)}"><span class="st-l"></span>'
                            f'<span class="st-d"></span></a>' for t in qs)
            notions = " ".join(f'<span class="tag">{n}</span>' for n in p["notions"][:6])
            files = "".join(f'<a href="{s}" download>{Path(s).name}</a>' for s in p["scripts"])
            if p.get("generateur"):
                files += f'<a href="{p["generateur"]}" download>{Path(p["generateur"]).name}</a>'
            rows.append(
                f'<li class="tp-row" data-page="{p["id"]}" data-notions="{html.escape(norm(" ".join(p["notions"])), quote=True)}" '
                f'data-text="{html.escape(norm(p["titre"] + " " + p["sous_titre"]), quote=True)}">'
                f'<a class="tp-main" href="pages/{p["id"]}.html"><span class="medal">{GLYPHS.get(p["id"], MOD_GLYPHS[mod])}</span>'
                f'<span class="tp-n">TP {p["num"]}</span><span class="tp-t">{p["titre"]}</span>'
                f'<span class="tp-s">{p["sous_titre"]}</span></a>'
                f'<div class="tp-stems" aria-label="{len(qs)} questions ; la hauteur de chaque tige suit la longueur de la réponse">'
                f'{stems}<span class="tp-count">{len(qs)} questions, {p["nfig"]} figures</span></div>'
                f'<div class="tp-notions">{notions}</div><div class="tp-files">{files}</div></li>')
        rows.append("</ol></section>")

    def chip(c: str) -> str:
        nc = norm(c)
        mods = sorted({p["module"] for p in pages
                       if nc in norm(" ".join(p["notions"]) + " " + p["titre"] + " " + p["sous_titre"])})
        if len(mods) == 1:
            cls, dots = f" mod-{mods[0]}", '<span class="dot"></span>'
        elif mods:
            cls, dots = " both", '<span class="dot dot-ts"></span><span class="dot dot-ae"></span>'
        else:
            cls, dots = "", ""
        return f'<button type="button" class="chip{cls}" data-notion="{html.escape(nc, quote=True)}">{dots}{c}</button>'

    chips = "".join(chip(c) for c in SITE["notions_filtres"])
    total_q = sum(len(p["qwords"]) for p in pages)
    total_f = sum(p["nfig"] for p in pages)
    n_slx = sum(len(p.get("slx") or []) for p in pages)
    files_rows = []
    for p in pages:
        mcell = f'<td><span class="mdot mod-{p["module"]}"></span>{MODULES[p["module"]]["nom"]}</td>'
        for s in p["scripts"]:
            files_rows.append(f'<tr>{mcell}<td>TP {p["num"]}</td>'
                              f'<td><a href="{s}" download>{Path(s).name}</a></td><td>Script d\'analyse, une section par question</td></tr>')
        if p.get("generateur"):
            files_rows.append(f'<tr>{mcell}<td>TP {p["num"]}</td>'
                              f'<td><a href="{p["generateur"]}" download>{Path(p["generateur"]).name}</a></td>'
                              f'<td>Génère {", ".join(p["slx"])}</td></tr>')
    files_rows.append('<tr><td><span class="mdot mod-ae"></span>Automatique échantillonnée</td><td>TP 1 à 4</td>'
                      '<td><a href="automatique-echantillonnee/run_all_generate_slx.m" download>run_all_generate_slx.m</a></td>'
                      f'<td>Génère les {n_slx} modèles Simulink en une commande</td></tr>')
    body = f"""<body class="page-home">{topbar(root, '<span aria-current="page">Accueil</span>', False)}
<main class="home">
<section class="hero">
<div class="hero-text">
<h1>Comptes rendus de travaux pratiques</h1>
<p class="byline">Réalisé par {liste_noms(ID["etudiants"], "span")}</p>
<p class="byline-sub"><span>Groupe <b>{ID["groupe"]}</b></span><span>Enseignant : <b>{ID["enseignant"]}</b></span></p>
<p class="lede">Traitement du signal et automatique échantillonnée : {len(pages)} TP rédigés question par question, chaque réponse suivie de son interprétation, avec les scripts MATLAB et les modèles Simulink qui les produisent.</p>
<p class="hero-meta"><span class="hm-ts">{total_q} questions traitées</span><span class="hm-ae">{total_f} figures</span><span class="hm-am">{n_slx} modèles Simulink générés par script</span></p>
</div>
<figure class="hero-fig">{scope_html()}<figcaption>Échantillonner puis bloquer : le fil commun des deux modules.</figcaption></figure>
</section>
<section class="finder" aria-label="Recherche par notion">
<div class="finder-box">{ICON["search"]}<input id="home-search" type="search" autocomplete="off" placeholder="Chercher une notion, un TP, une question" aria-label="Chercher une notion, un TP, une question"></div>
<div class="chips" role="group" aria-label="Filtrer par notion">{chips}</div>
<ol class="home-results" id="home-results" hidden></ol>
</section>
<div class="mods"><p class="stems-legend"><span class="sl-ico" aria-hidden="true"><i style="--h:8px"></i><i style="--h:17px"></i><i style="--h:12px"></i></span>Chaque tige est une question : sa hauteur suit la longueur de la réponse, un clic ouvre la question.</p>{"".join(rows)}</div>
<section class="files" id="fichiers"><h2>Scripts MATLAB et modèles Simulink</h2>
<p>MATLAB n'étant pas installé sur la machine de rédaction, les fichiers <code>.slx</code> ne sont pas versionnés : ils se génèrent en une commande depuis MATLAB. Les figures des comptes rendus viennent des scripts Python jumeaux de <code>tools/</code>, qui appliquent les mêmes algorithmes.</p>
<pre class="cmd"><code>&gt;&gt; cd automatique-echantillonnee
&gt;&gt; run_all_generate_slx          % crée les {n_slx} modèles .slx
&gt;&gt; run_all_generate_slx(true)    % et exécute les 4 scripts d'analyse</code></pre>
<div class="tbl-wrap"><table class="tbl"><tr><th>Module</th><th>TP</th><th>Fichier</th><th>Rôle</th></tr>{"".join(files_rows)}</table></div>
<p class="files-more">Le <a href="{SITE["depot"]}">dépôt GitHub</a> contient le README et l'historique des modifications.</p>
</section>
</main>{footer(root)}{dialogs(root)}</body></html>
"""
    return head("Comptes rendus de TP : traitement du signal et automatique échantillonnée", root,
                "Comptes rendus des TP de traitement du signal et d'automatique échantillonnée, "
                f"par {NOMS} (groupe {ID['groupe']}) : scripts MATLAB et modèles Simulink.") + body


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
        p["qwords"] = {}
        for t in toc:
            chunk = next((s for s in sections if f'id="{t["id"]}"' in s[:80]), "")
            txt = re.sub(r"<h3>.*?</h3>|<h2[^>]*>.*?</h2>", " ", chunk, flags=re.S)
            txt = re.sub(r'<span class="katex-mathml">.*?</span>', " ", txt, flags=re.S)
            txt = re.sub(r'<div class="code".*?</code></pre></div>', " ", txt, flags=re.S)
            full = plain(txt)
            if t["kind"] == "q":
                p["qwords"][t["id"]] = len(full.split())
            index.append({"href": f"pages/{p['id']}.html#{t['id']}", "mod": MODULES[p["module"]]["nom"],
                          "m": p["module"], "tp": f"TP {p['num']}", "page": p["titre"],
                          "q": (f"Question {t['n']}" if t["kind"] == "q" else "Partie"),
                          "title": t["title_plain"], "text": full[:600],
                          "notions": " ".join(p["notions"])})
        print(f"  {p['id']}: {sum(1 for t in toc if t['kind'] == 'q')} questions, {nf} figures")
    (ROOT / "index.html").write_text(index_html(pages), encoding="utf-8")
    (ROOT / "assets" / "js" / "search-index.js").write_text(
        "/* Genere par tools/build_site.py */\nwindow.TP_INDEX = " + json.dumps(index, ensure_ascii=False) + ";\n",
        encoding="utf-8")
    print(f"Site genere : {len(pages)} comptes rendus, {len(index)} entrees de recherche.")


if __name__ == "__main__":
    main()
