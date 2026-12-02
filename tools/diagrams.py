"""Schemas-blocs Simulink en SVG (un par modele .slx genere par les scripts MATLAB).

Les SVG n'ont pas de <style> interne : couleurs par attributs de presentation, que la
feuille de style du site surcharge (classes bd-*) pour suivre le theme clair/sombre.

    python tools/diagrams.py
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "figures" / "ae"
INK = "#1C1E21"
MUTED = "#5B6470"
PAPER = "#FFFFFF"
TINT = "#EEF3F0"
FONT = "Barlow Semi Condensed, Arial Narrow, sans-serif"


class Diagram:
    def __init__(self, name: str, w: int, h: int, title: str):
        self.name, self.w, self.h, self.title = name, w, h, title
        self.el: list[str] = []

    # -- primitives ---------------------------------------------------------------------
    def text(self, x, y, s, size=13, anchor="middle", cls="bd-txt", weight=None, italic=False):
        st = f' font-weight="{weight}"' if weight else ""
        st += ' font-style="italic"' if italic else ""
        fill = MUTED if cls == "bd-cap" else INK
        self.el.append(f'<text class="{cls}" x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}"'
                       f' fill="{fill}" font-family="{FONT}"{st}>{escape(s)}</text>')

    def block(self, x, y, w, h, label=None, frac=None, cap=None, kind="bd-blk", icon=None, dashed=False):
        fill = TINT if kind == "bd-io" else PAPER
        dash = ' stroke-dasharray="5 3"' if dashed else ""
        self.el.append(f'<rect class="{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="2"'
                       f' fill="{fill}" stroke="{INK}" stroke-width="1.2"{dash}/>')
        cx, cy = x + w / 2, y + h / 2
        if frac:
            num, den = frac
            lw = max(len(num), len(den)) * 7.2 + 8
            self.text(cx, cy - 5, num)
            self.el.append(f'<line class="bd-wire" x1="{cx - lw / 2}" y1="{cy}" x2="{cx + lw / 2}" y2="{cy}"'
                           f' stroke="{INK}" stroke-width="1"/>')
            self.text(cx, cy + 15, den)
        elif label:
            self.text(cx, cy + 5, label)
        if icon:
            self.icon(icon, x, y, w, h)
        if cap:
            self.text(cx, y + h + 15, cap, size=11.5, cls="bd-cap")
        return (x, cy), (x + w, cy)

    def icon(self, kind, x, y, w, h):
        cx, cy = x + w / 2, y + h / 2
        if kind == "step":
            d = f"M{cx - 14},{cy + 9} H{cx} V{cy - 9} H{cx + 14}"
        elif kind == "sine":
            d = (f"M{cx - 16},{cy} C{cx - 12},{cy - 16} {cx - 4},{cy - 16} {cx},{cy}"
                 f" S{cx + 12},{cy + 16} {cx + 16},{cy}")
        elif kind == "zoh":
            d = (f"M{cx - 18},{cy + 10} H{cx - 9} V{cy + 2} H{cx} V{cy - 6} H{cx + 9} V{cy - 11} H{cx + 18}")
        elif kind == "scope":
            self.el.append(f'<rect class="bd-wire" x="{cx - 14}" y="{cy - 10}" width="28" height="20" rx="2"'
                           f' fill="none" stroke="{INK}" stroke-width="1"/>')
            d = f"M{cx - 11},{cy + 5} L{cx - 5},{cy - 4} L{cx + 1},{cy + 3} L{cx + 6},{cy - 6} L{cx + 11},{cy - 2}"
        else:
            return
        self.el.append(f'<path class="bd-wire" d="{d}" fill="none" stroke="{INK}" stroke-width="1.3"/>')

    def gain(self, x, y, w, h, label, cap=None, left=False):
        if left:
            pts = f"{x + w},{y} {x},{y + h / 2} {x + w},{y + h}"
            tx = x + w * 0.58
        else:
            pts = f"{x},{y} {x + w},{y + h / 2} {x},{y + h}"
            tx = x + w * 0.4
        self.el.append(f'<polygon class="bd-blk" points="{pts}" fill="{PAPER}" stroke="{INK}" stroke-width="1.2"/>')
        self.text(tx, y + h / 2 + 5, label, size=12.5)
        if cap:
            self.text(x + w / 2, y + h + 15, cap, size=11.5, cls="bd-cap")

    def mux(self, x, y, h, cap="Mux"):
        self.el.append(f'<rect class="bd-mux" x="{x}" y="{y}" width="7" height="{h}" fill="{INK}"/>')
        self.text(x + 3.5, y + h + 15, cap, size=11.5, cls="bd-cap")

    def sum(self, cx, cy, signs: dict, r=11, cap=None):
        self.el.append(f'<circle class="bd-blk" cx="{cx}" cy="{cy}" r="{r}" fill="{PAPER}" stroke="{INK}" stroke-width="1.2"/>')
        off = {"w": (-r - 7, -5), "s": (-9, r + 13), "n": (-9, -r - 4), "e": (r + 4, -5)}
        for pos, sg in signs.items():
            dx, dy = off[pos]
            self.text(cx + dx, cy + dy, sg, size=13, anchor="middle")
        if cap:
            self.text(cx, cy - r - 8 if "n" not in signs else cy + r + 26, cap, size=11.5, cls="bd-cap")

    def dot(self, x, y):
        self.el.append(f'<circle class="bd-dot" cx="{x}" cy="{y}" r="2.6" fill="{INK}"/>')

    def wire(self, *pts, arrow=True):
        d = "M" + " L".join(f"{px},{py}" for px, py in pts)
        mk = f' marker-end="url(#ah-{self.name})"' if arrow else ""
        self.el.append(f'<path class="bd-wire" d="{d}" fill="none" stroke="{INK}" stroke-width="1.2"{mk}/>')

    def svg(self) -> str:
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" class="bd" viewBox="0 0 {self.w} {self.h}"'
                f' width="{self.w}" height="{self.h}" role="img" aria-labelledby="t-{self.name}">'
                f'<title id="t-{self.name}">{escape(self.title)}</title>'
                f'<defs><marker id="ah-{self.name}" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="7"'
                f' markerHeight="7" orient="auto-start-reverse"><path class="bd-head" d="M0,0 L10,5 L0,10 z"'
                f' fill="{INK}"/></marker></defs>'
                f'<rect class="bd-bg" x="0" y="0" width="{self.w}" height="{self.h}" fill="{PAPER}"/>')
        return head + "".join(self.el) + "</svg>\n"

    def save(self, rel: str):
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.svg(), encoding="utf-8")


# ----------------------------------------------------------------------------- TP1
def tp1():
    d = Diagram("ae1", 560, 210, "Modèle Simulink TP1_premier_ordre : Step, Sum, Transfer Fcn 9/(s+9), Mux, Scope, retour unitaire")
    d.block(20, 58, 56, 44, icon="step", cap="Step (A)", kind="bd-io")
    d.sum(140, 80, {"w": "+", "s": "−"}, cap="Sum")
    d.block(190, 58, 100, 44, frac=("9", "s + 9"), cap="Transfer Fcn")
    d.mux(420, 36, 88)
    d.block(470, 58, 60, 44, icon="scope", cap="Scope", kind="bd-io")
    d.wire((76, 80), (129, 80))
    d.dot(100, 80)
    d.wire((100, 80), (100, 182), (390, 182), (390, 102), (420, 102))
    d.wire((151, 80), (190, 80))
    d.wire((290, 80), (380, 80), (380, 58), (420, 58))
    d.dot(330, 80)
    d.wire((330, 80), (330, 146), (140, 146), (140, 91))
    d.wire((427, 80), (470, 80))
    d.text(312, 72, "y(t)", size=12, italic=True)
    d.text(168, 72, "ε(t)", size=12, italic=True)
    d.text(240, 140, "retour unitaire", size=11.5, cls="bd-cap")
    d.save("tp1/schema01.svg")


# ----------------------------------------------------------------------------- TP2
def tp2():
    d = Diagram("ae2a", 520, 190, "Modèle TP2_II_BOZ_sinus : Sine Wave, Zero-Order Hold, Mux, Scope")
    d.block(20, 58, 64, 44, icon="sine", cap="Sine Wave (1 rad/s)", kind="bd-io")
    d.block(160, 58, 90, 44, icon="zoh", cap="Zero-Order Hold (T)")
    d.mux(330, 36, 88)
    d.block(380, 58, 60, 44, icon="scope", cap="Scope", kind="bd-io")
    d.wire((84, 80), (160, 80))
    d.dot(116, 80)
    d.wire((116, 80), (116, 150), (300, 150), (300, 102), (330, 102))
    d.wire((250, 80), (290, 80), (290, 58), (330, 58))
    d.wire((337, 80), (380, 80))
    d.save("tp2/schema01.svg")

    d = Diagram("ae2b", 640, 300, "Modèle TP2_III_premier_ordre_BOZ : trois branches attaquées par le même échelon")
    d.block(20, 128, 56, 44, icon="step", cap="Step", kind="bd-io")
    d.block(150, 38, 90, 44, icon="zoh", cap="Zero-Order Hold (T)")
    d.block(290, 38, 100, 44, frac=("9", "s + 9"), cap="Transfer Fcn")
    d.block(290, 128, 100, 44, frac=("9", "(s + 9)"), cap="Zero-Pole (continu)")
    d.block(260, 218, 160, 44, frac=("0,3624", "z − 0,6376"), cap="Discrete Transfer Fcn G(z), T = 0,05 s")
    d.mux(490, 40, 220)
    d.block(550, 128, 60, 44, icon="scope", cap="Scope", kind="bd-io")
    d.wire((76, 150), (290, 150))
    d.dot(110, 150)
    d.wire((110, 150), (110, 60), (150, 60))
    d.wire((110, 150), (110, 240), (260, 240))
    d.wire((240, 60), (290, 60))
    d.wire((390, 60), (490, 60))
    d.wire((390, 150), (490, 150))
    d.wire((420, 240), (490, 240))
    d.wire((497, 150), (550, 150))
    d.text(445, 52, "avec BOZ", size=11.5, cls="bd-cap")
    d.text(445, 142, "continu", size=11.5, cls="bd-cap")
    d.text(460, 232, "G(z)", size=11.5, cls="bd-cap")
    d.save("tp2/schema02.svg")

    d = Diagram("ae2c", 820, 250, "Modèle TP2_IV_MCC : équations électrique et mécanique du moteur à courant continu")
    d.block(20, 78, 56, 44, icon="step", cap="Step U = 200 V", kind="bd-io")
    d.block(106, 78, 84, 44, icon="zoh", cap="Zero-Order Hold", dashed=True)
    d.sum(240, 100, {"w": "+", "s": "−"}, cap="Sum1")
    d.block(285, 78, 110, 44, frac=("1", "L s + R"), cap="Transfer Fcn (électrique)")
    d.gain(425, 80, 48, 40, "kc", cap="Gain kc")
    d.sum(520, 100, {"w": "+", "n": "−"})
    d.block(565, 78, 110, 44, frac=("1", "J s + f"), cap="Transfer Fcn (mécanique)")
    d.block(745, 78, 56, 44, icon="scope", cap="Scope", kind="bd-io")
    d.block(492, 6, 56, 34, icon="step", kind="bd-io")
    d.text(575, 28, "Cr", size=12, anchor="start", italic=True)
    d.wire((520, 40), (520, 89))
    d.wire((76, 100), (106, 100))
    d.wire((190, 100), (229, 100))
    d.wire((251, 100), (285, 100))
    d.wire((395, 100), (425, 100))
    d.wire((473, 100), (509, 100))
    d.wire((531, 100), (565, 100))
    d.wire((675, 100), (745, 100))
    d.dot(710, 100)
    d.wire((710, 100), (710, 196), (500, 196))
    d.gain(452, 176, 48, 40, "kem", left=True)
    d.wire((452, 196), (240, 196), (240, 111))
    d.text(410, 230, "Gain kem (f.é.m.)", size=11.5, cls="bd-cap")
    d.text(410, 92, "I", size=12, italic=True)
    d.text(722, 92, "Ω", size=12, italic=True)
    d.text(203, 92, "U", size=12, italic=True)
    d.save("tp2/schema03.svg")


# ----------------------------------------------------------------------------- TP3
def loop_sampled(name, rel, title, ref_cap, plant, gain_lab, out_lab, ref_lab):
    d = Diagram(name, 640, 200, title)
    d.block(20, 58, 56, 44, icon="step", cap=ref_cap, kind="bd-io")
    d.sum(135, 80, {"w": "+", "s": "−"}, cap="Sum")
    d.block(180, 58, 90, 44, icon="zoh", cap="Zero-Order Hold (T)")
    d.gain(300, 60, 52, 40, gain_lab, cap="Gain (C = K)")
    d.block(385, 58, 120, 44, frac=plant, cap="Transfer Fcn")
    d.block(560, 58, 56, 44, icon="scope", cap="Scope", kind="bd-io")
    d.wire((76, 80), (124, 80))
    d.wire((146, 80), (180, 80))
    d.wire((270, 80), (300, 80))
    d.wire((352, 80), (385, 80))
    d.wire((505, 80), (560, 80))
    d.dot(530, 80)
    d.wire((530, 80), (530, 160), (135, 160), (135, 91))
    d.text(163, 72, "ε", size=12, italic=True)
    d.text(542, 72, out_lab, size=12, italic=True, anchor="start")
    d.text(96, 72, ref_lab, size=12, italic=True)
    d.text(330, 176, "échantillonneur + bloqueur d'ordre zéro avant le correcteur numérique", size=11.5, cls="bd-cap")
    d.save(rel)


def tp3():
    loop_sampled("ae3a", "tp3/schema01.svg", "Modèle TP3_II_boucle_echantillonnee : C = K, BOZ, G1(s) = 1/(s+1)",
                 "Step e(t)", ("1", "s + 1"), "K", "s(t)", "e")
    loop_sampled("ae3b", "tp3/schema02.svg", "Modèle TP3_III_reservoir : C = K, BOZ, G1(s) = 12,5/(50s+1)",
                 "Step : consigne 2 m", ("12,5", "50 s + 1"), "K", "H(t)", "Qe")


# ----------------------------------------------------------------------------- TP4
def tp4():
    d = Diagram("ae4a", 620, 200, "Modèle TP4_III_reservoir_PID : PID Controller et réservoir 12,5/(50s+1)")
    d.block(20, 58, 56, 44, icon="step", cap="Step : 2 m", kind="bd-io")
    d.sum(135, 80, {"w": "+", "s": "−"}, cap="Sum")
    d.block(180, 58, 96, 44, label="PID(s)", cap="PID Controller (kp, ki, kd, N)")
    d.block(330, 58, 120, 44, frac=("12,5", "50 s + 1"), cap="Transfer Fcn (réservoir)")
    d.block(540, 58, 56, 44, icon="scope", cap="Scope", kind="bd-io")
    d.wire((76, 80), (124, 80))
    d.wire((146, 80), (180, 80))
    d.wire((276, 80), (330, 80))
    d.wire((450, 80), (540, 80))
    d.dot(490, 80)
    d.wire((490, 80), (490, 160), (135, 160), (135, 91))
    d.text(163, 72, "ε", size=12, italic=True)
    d.text(302, 72, "Qe", size=12, italic=True)
    d.text(502, 72, "H(t)", size=12, italic=True, anchor="start")
    d.save("tp4/schema01.svg")

    d = Diagram("ae4b", 900, 270, "Modèle TP4_IV_MCC_PID : boucle de vitesse avec PID autour du modèle du moteur")
    d.block(14, 88, 56, 44, icon="step", cap="Step : 10 rad/s", kind="bd-io")
    d.sum(110, 110, {"w": "+", "s": "−"})
    d.block(146, 88, 82, 44, label="PID(s)", cap="PID Controller")
    d.sum(290, 110, {"w": "+", "s": "−"}, cap="Sum1")
    d.block(330, 88, 104, 44, frac=("1", "L s + R"), cap="Transfer Fcn")
    d.gain(458, 90, 46, 40, "kc", cap="Gain kc")
    d.sum(565, 110, {"w": "+", "n": "−"})
    d.block(605, 88, 104, 44, frac=("1", "J s + f"), cap="Transfer Fcn")
    d.block(820, 88, 56, 44, icon="scope", cap="Scope", kind="bd-io")
    d.block(537, 14, 56, 34, icon="step", kind="bd-io")
    d.text(600, 36, "Cr", size=12, anchor="start", italic=True)
    d.wire((565, 48), (565, 99))
    d.wire((70, 110), (99, 110))
    d.wire((121, 110), (146, 110))
    d.wire((228, 110), (279, 110))
    d.wire((301, 110), (330, 110))
    d.wire((434, 110), (458, 110))
    d.wire((504, 110), (554, 110))
    d.wire((576, 110), (605, 110))
    d.wire((709, 110), (820, 110))
    d.dot(745, 110)
    d.wire((745, 110), (745, 186), (545, 186))
    d.gain(499, 166, 46, 40, "kem", left=True)
    d.wire((499, 186), (290, 186), (290, 121))
    d.dot(785, 110)
    d.wire((785, 110), (785, 240), (110, 240), (110, 121))
    d.text(252, 102, "U", size=12, italic=True)
    d.text(757, 102, "Ω", size=12, italic=True)
    d.text(450, 256, "retour de vitesse (capteur unitaire)", size=11.5, cls="bd-cap")
    d.text(400, 216, "Gain kem (f.é.m.)", size=11.5, cls="bd-cap")
    d.save("tp4/schema02.svg")


if __name__ == "__main__":
    tp1()
    tp2()
    tp3()
    tp4()
    print("schemas-blocs ecrits dans assets/figures/ae/tpX/schemaNN.svg")
