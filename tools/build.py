"""Genera los SVG animados del perfil. Todo se construye con cuadrados de contribución,
aguanta, se borra y vuelve a empezar. Uso: python tools/build.py [color] [carpeta]  (requiere Pillow)

El color se elige entre los de PALETTES; DEFAULT es el del perfil. Los datos de GitHub están en data.json.
"""
import base64, colorsys, json, math, random, re, sys
from collections import defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
DATA = json.loads((HERE / "data.json").read_text())
MONO = "ui-monospace,SFMono-Regular,'JetBrains Mono',Consolas,'Liberation Mono',monospace"
# color: (tono 0-360, saturación 0-1)
PALETTES = {"azul": (208, .85), "violeta": (265, .85), "verde": (145, .75), "ambar": (36, .95), "rojo": (356, .85), "turquesa": (176, .8), "rosa": (328, .85), "negro": (0, 0)}
DEFAULT = "negro"

def themes(color):
    if color == "negro":  # blanco y negro puro; los logos del stack conservan su color
        g = lambda l: f"#{round(l*255):02x}" + f"{round(l*255):02x}" * 2
        return {"dark": dict(ramp=[g(.2), g(.36), g(.72), g(.87)], hot=g(1), bg=g(0), tile=g(.07), line=g(.22), empty=g(.12), fg=g(1), mut=g(.56), acc=g(1)),
                "light": dict(ramp=[g(.85), g(.62), g(.3), g(.08)], hot=g(.82), bg=g(1), tile=g(1), line=g(.85), empty=g(.93), fg=g(0), mut=g(.42), acc=g(0))}
    H, S = PALETTES[color]
    def c(l, s=1.0):
        r, g, b = colorsys.hls_to_rgb(H / 360, l, S * s); return f"#{round(r*255):02x}{round(g*255):02x}{round(b*255):02x}"
    return {"dark": dict(ramp=[c(.19), c(.33), c(.5), c(.74)], hot=c(.94), bg=c(.05, .5), tile=c(.085, .45), line=c(.19, .5), empty=c(.135, .45), fg="#f0f6fc", mut=c(.62, .16), acc=c(.67)),
            "light": dict(ramp=[c(.87), c(.71), c(.45), c(.25)], hot=c(.62), bg=c(.98, .6), tile="#ffffff", line=c(.89, .5), empty=c(.925, .4), fg="#1f2328", mut=c(.4, .18), acc=c(.36))}

LOOP = 14  # segundos por ciclo: construir, aguantar, borrar
CSS = f"""
.i,.p,.f,.v,.w,.c,.l,.s,.b,.q{{animation:{LOOP}s linear infinite backwards}}
.i{{animation-name:i}}.p{{animation-name:p;transform-box:fill-box;transform-origin:center}}.f{{animation-name:f}}
.v{{animation-name:v;transform-box:fill-box;transform-origin:top}}.w{{animation-name:w}}.c{{animation-name:c;opacity:0}}
.q{{animation-name:q;opacity:0;transform-box:fill-box;transform-origin:center}}.l{{animation-name:l}}.s{{animation-name:s;opacity:0}}.b{{animation-name:b;animation-duration:1.1s;animation-timing-function:step-end}}
@keyframes i{{0%{{opacity:0}}2.5%,84%{{opacity:1}}88%,100%{{opacity:0}}}}
@keyframes p{{0%{{opacity:0;transform:scale(.2)}}2.5%{{opacity:1;transform:scale(1.14)}}4%,84%{{opacity:1;transform:scale(1)}}88%,100%{{opacity:0;transform:scale(.6)}}}}
@keyframes f{{0%{{opacity:0;transform:translateY(-130px);animation-timing-function:cubic-bezier(.5,0,.9,.6)}}1%{{opacity:.7}}4%{{opacity:1;transform:none}}84%{{opacity:1;transform:none}}88%,100%{{opacity:0;transform:none}}}}
@keyframes v{{0%{{transform:scaleY(0)}}2.5%,84%{{transform:scaleY(1);opacity:1}}88%,100%{{opacity:0}}}}
@keyframes q{{0%{{opacity:0;transform:scale(.2)}}1.5%,6%{{opacity:1;transform:none}}8%,100%{{opacity:0;transform:scale(.3)}}}}
@keyframes w{{0%{{opacity:0}}1.5%,30%{{opacity:1}}31%,100%{{opacity:0}}}}
@keyframes c{{0%,14%{{opacity:1}}16%,97%{{opacity:0}}100%{{opacity:1}}}}
@keyframes l{{0%,13.5%{{opacity:0}}15%,86%{{opacity:1}}90%,100%{{opacity:0}}}}
@keyframes s{{0%,14%{{opacity:0}}15%{{opacity:1}}19%,42%{{opacity:0}}43%{{opacity:1}}46%,66%{{opacity:0}}67%{{opacity:1}}70%,100%{{opacity:0}}}}
@keyframes b{{0%{{opacity:1}}50%{{opacity:.15}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.w,.q{{opacity:0}}}}
""".replace("\n", "")

esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
an = lambda cls, d: f' class="{cls}" style="animation-delay:{d:.2f}s"'

def text(x, y, s, fill, size=15, weight=400, anchor="start", a=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{fill}"{a}>{esc(s)}</text>'

def sq(x, y, w, h=None):
    h = h or w; r = round(min(w, h) * .18, 1); i, j = round(w - 2 * r, 1), round(h - 2 * r, 1)
    return f"M{x+r:.1f} {y:.1f}h{i}q{r} 0 {r} {r}v{j}q0 {r} -{r} {r}h-{i}q-{r} 0 -{r} -{r}v-{j}q0 -{r} {r} -{r}z"

def paths(items):
    """items: (color, clase, retardo, d). Une en un path los que comparten color, clase y retardo."""
    g = defaultdict(list)
    for col, cls, d, p in items: g[col, cls, round(d, 2)].append(p)
    return "".join(f'<path fill="{c}"{an(k, d) if k else ""} d="{"".join(p)}"/>' for (c, k, d), p in g.items())

def panel(x, w, h, T): return f'<rect x="{x+.75}" y=".75" width="{w-1.5}" height="{h-1.5}" rx="10" fill="{T["bg"]}" stroke="{T["line"]}" stroke-width="1.5"/>'
def save(name, theme, w, h, label, body):
    if name in ("streak", "projects"): h += 10  # aire entre paneles
    (OUT / f"{name}-{theme}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label).replace(chr(34), '&quot;')}"><style>{CSS}</style><g font-family="{MONO}">{body}</g></svg>', encoding="utf-8")

# ---------------------------------------------------------------- cabecera: muro -> nombre
FONT = {"G": "01110 10001 10000 10111 10001 10001 01110", "A": "01110 10001 10001 11111 10001 10001 10001", "R": "11110 10001 10001 11110 10100 10010 10001", "Y": "10001 10001 01010 00100 00100 00100 00100"}

def portrait(n=50):
    from PIL import Image, ImageDraw  # solo aquí: la Action no necesita Pillow
    im = Image.open(HERE / "portrait.webp").convert("RGB")
    for p in [(0, 0), (im.width - 1, 0)]: ImageDraw.floodfill(im, p, (255, 0, 255), thresh=40)
    im = im.crop((160, 20, 565, 520)); st = im.width / n; rows = int(im.height / st); px = im.load(); G = {}
    for r in range(rows):
        for c in range(n):
            v = [px[x, y] for y in range(int(r*st), int((r+1)*st)) for x in range(int(c*st), int((c+1)*st))]
            fg = sorted((q for q in v if q != (255, 0, 255)), key=sum)
            if len(fg) >= len(v) * .5: G[c, r] = tuple(sum(q[k] for q in fg) / len(fg) * .65 + fg[len(fg) // 6][k] * .35 for k in range(3))
    return G

def skin(px, theme):
    """Color real del retrato, ajustado lo justo para que el pelo se vea sobre negro y la camisa sobre blanco."""
    lum = sum(px) / 3
    if theme == "dark" and lum < 70: px = [v * .55 + k for v, k in zip(px, (40, 41, 50))]
    if theme == "light" and lum > 190: px = [v * k for v, k in zip(px, (.87, .89, .95))]
    return "#" + "".join(f"{min(255, round(v / 10) * 10):02x}" for v in px)

# Recorrido de la víbora por cada letra (columna, fila); "." marca los cruces entre letras, donde el cuerpo no se queda.
ROUTE = [("G", "03. 13. 23 33 43 44 45 36 26 16 05 04 03 02 01 10 20 30 41 52. 53. 54. 55."),
         ("A", "06 05 04 03 02 01 10 20 30 41 42 43 33 23 13 23 33 44 45 46 56."),
         ("R", "06 05 04 03 02 01 00 10 20 30 41 42 33 23 13 24 35 46 55. 54. 53. 52. 51."),
         ("Y", "00 01 12 23 24 25 26 25 24 23 32 41 40")]
SNAKE = {"dark": ("#2ea043", "#56d364", "#7ee787", "#0d1117"), "light": ("#1a7f37", "#2da44e", "#116329", "#ffffff")}  # escamas, cabeza, ojos

def snake(theme, X, Y, Q):
    path = [(1 + i * 6 + int(p[0]), int(p[1]), p.endswith(".")) for i, (_, r) in enumerate(ROUTE) for p in r.split()]
    want = {(1 + i * 6 + c, r) for i, (ch, _) in enumerate(ROUTE) for r, row in enumerate(FONT[ch].split()) for c, v in enumerate(row) if v == "1"}
    assert {(c, r) for c, r, gap in path if not gap} == want, "el recorrido no cubre las letras"
    s1, s2, hd, eye = SNAKE[theme]; t0, dt, out, dq, end = .3, .055, 12.2, .016, 13.7; pc = lambda t: f"{t / LOOP * 100:.2f}%"
    css, body, seen = [], [], set()
    for k, (c, r, gap) in enumerate(path):
        if not gap and (c, r) in seen: continue
        if not gap: seen.add((c, r))
        on = t0 + k * dt; off = on + 7 * dt if gap else out + k * dq
        css.append(f"@keyframes n{k}{{0%,{pc(on)}{{opacity:0}}{pc(on + .05)},{pc(off)}{{opacity:1}}{pc(off + .08)},100%{{opacity:0}}}}")
        body.append(f'<path fill="{s2 if k % 3 == 0 else s1}"{" opacity=" + chr(34) + "0" + chr(34) if gap else ""} style="animation:n{k} {LOOP}s linear infinite" d="{sq(X + c * Q, Y + r * Q, Q - 3)}"/>')
    ang, last, kf = 0, None, []
    for k, (c, r, _) in enumerate(path):
        if k: a = math.degrees(math.atan2(r - path[k-1][1], c - path[k-1][0])); ang += (a - ang + 180) % 360 - 180
        last = f"transform:translate({X + c * Q + 8}px,{Y + r * Q + 8}px) rotate({ang:.0f}deg)"; kf.append(f"{pc(t0 + k * dt)}{{{last};opacity:1}}")
    tr = f"@keyframes hd{{0%{{{kf[0].split('{')[1].split(';')[0]};opacity:0}}{''.join(kf)}{pc(end - .25)}{{{last};opacity:1}}{pc(end)},100%{{{last};opacity:0}}}}@keyframes tg{{0%,55%,70%,85%,100%{{opacity:0}}60%,66%,75%,81%{{opacity:1}}}}"
    head_ = (f'<g style="{last};animation:hd {LOOP}s linear infinite"><path style="animation:tg 1.8s step-end infinite" d="M11 0h8m0 0l5-4m-5 4l5 4" stroke="#f85149" stroke-width="2" fill="none" stroke-linecap="round"/>'
             f'<path fill="{hd}" d="M-10-7q0-4 4-4h9q10 3 10 11t-10 11h-9q-4 0-4-4z"/><circle cx="4" cy="-5.5" r="2.3" fill="{eye}"/><circle cx="4" cy="5.5" r="2.3" fill="{eye}"/></g>')
    return f"<style>{''.join(css)}{tr}</style>{''.join(body)}{head_}"

def hero(theme, T, G):
    rnd = random.Random(4); P = 5.6; it = []
    for (c, r), px in G.items():
        it.append((skin(px, theme), "i", int(rnd.random() ** 1.3 * 16) / 10, sq(16 + c * P, 14 + r * P, P - .9)))
    X, Y, Q = 343, 84, 19
    b = [panel(0, 312, 362, T), panel(322, 518, 362, T), glow("gh", 322, 518, 362, UI[theme]["green"], UI[theme]["glow"]), paths(it), snake(theme, X, Y, Q)]
    b += [text(X + Q, 262, "Systems Engineer", T["fg"], 24, 700, a=an("i", .6)), f'<g{an("i", 1)}><path fill="{T["acc"]}" d="{sq(X + Q, 284, 11)}"/>{text(X + Q + 20, 295, "Sothis · PLM · Barcelona", T["mut"], 16)}</g>']
    save("hero", theme, 840, 362, "GARY. Systems Engineer. Sothis, PLM, Barcelona", "".join(b))

# ---------------------------------------------------------------- frase: sobre un muro de contribuciones que late
QUOTE = [("Mantengo en pie los sistemas de los que", 27, 700, "fg", 57), ("dependen equipos de ingeniería.", 27, 700, "fg", 95), ("Fiabilidad primero, en servidores y en la nube.", 17, 400, "sub", 131)]

def quote(theme, T):
    """Las letras (JetBrains Mono) van como trazos desde glyphs.json: GitHub no carga fuentes externas."""
    F = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8")); green = SNAKE[theme]; W, H, X, Q = 840, 164, 35, 19; wall = defaultdict(list)
    for c in range(44):
        for r in range(9): wall[(c * 7 + r * 13) % 50].append(sq(4 + c * Q, r * Q - 2, 16))
    b = ["<style>@keyframes tw{0%,100%{opacity:.06}50%{opacity:.34}}</style>", f'<svg x="1.5" y="1.5" width="{W-3}" height="{H-3}" viewBox="1.5 1.5 {W-3} {H-3}">']
    b += [f'<path fill="{green[0]}" opacity=".14" style="animation:tw 5s ease-in-out {-k / 10}s infinite" d="{"".join(d)}"/>' for k, d in sorted(wall.items())]
    b.append(glow("gq", 0, W, H, UI[theme]["green"], UI[theme]["glow"]) + "</svg>"); defs = {}
    for s, size, weight, col, y in QUOTE:
        f = F[str(weight)]; k = size / f["em"]; adv = f["avance"] * k * .97; fill = T["fg"] if col == "fg" else {"dark": "#c9d1d9", "light": "#424a53"}[theme]; use = []
        for i, ch in enumerate(s):
            if ch != " ": defs[weight, ch] = f["letras"][ch]; use.append(f'<use href="#g{weight}-{ord(ch)}" transform="translate({X + i * adv:.1f} {y}) scale({k:.5f} {-k:.5f})"/>')
        halo = f'stroke="{T["bg"]}" stroke-opacity=".75" stroke-width="{5 / k:.0f}" stroke-linejoin="round"'
        b.append(f'<g fill="{T["bg"]}" {halo}>{"".join(use)}</g><g fill="{fill}">{"".join(use)}</g>'); end = X + len(s) * adv; last = y
    b.append(f'<path{an("b", 0)} fill="{green[1]}" d="{sq(end + 5, last - 13, 9, 15)}"/>')
    d = "".join(f'<path id="g{w}-{ord(ch)}" d="{p}"/>' for (w, ch), p in defs.items())
    save("quote", theme, W, H, " ".join(q[0] for q in QUOTE), panel(0, W, H, T) + f"<defs>{d}</defs>" + "".join(b) + f'<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="10" fill="none" stroke="{T["line"]}" stroke-width="1.5"/>')

# ---------------------------------------------------------------- logos del stack
STACK = [("TC", "Teamcenter"), ("TX", "Tecnomatix"), ("windows", "Win Server"), ("linux", "Linux"), ("sqlserver", "SQL Server"), ("tomcat", "Tomcat"), ("apache", "Apache"),
         ("python", "Python"), ("java", "Java"), ("dotnet", ".NET"), ("bash", "Bash"), ("git", "Git"), ("azuredevops", "Az DevOps"), ("docker", "Docker"),
         ("azure", "Azure"), ("aws", "AWS"), ("gcp", "Google Cloud"), ("terraform", "Terraform"), ("kubernetes", "Kubernetes"), ("ghactions", "GH Actions"), ("grafana", "Grafana")]
PIX = {"T": "111 010 010 010 010", "C": "111 100 100 100 111", "X": "101 101 010 101 101"}

def logo(key, x, y, s, T, theme):
    if key in ("TC", "TX"):
        return f'<path fill="{T["acc"]}" d="{"".join(sq(x + 1 + i*22 + c*6.4, y + 4 + r*6.4, 5.4) for i, ch in enumerate(key) for r, row in enumerate(PIX[ch].split()) for c, v in enumerate(row) if v == "1")}"/>'
    raw = (HERE / "logos" / f"{key}.svg").read_text(encoding="utf-8"); raw = re.sub(r"<\?xml.*?\?>|<!--.*?-->", "", raw, flags=re.S)
    for i in set(re.findall(r'\bid="([^"]+)"', raw)):
        raw = raw.replace(f'id="{i}"', f'id="{key}-{i}"').replace(f"url(#{i})", f"url(#{key}-{i})").replace(f'href="#{i}"', f'href="#{key}-{i}"')
    attrs, inner = re.search(r"<svg([^>]*)>(.*)</svg>", raw, re.S).groups()
    if theme == "dark" and key == "aws": inner = inner.replace("#252f3e", "#f0f6fc").replace("#252F3E", "#f0f6fc")
    if theme == "dark" and key == "bash": inner = re.sub(r"#2[0-9a-f]{5}\b", "#c9d6e4", inner, flags=re.I)
    fill = re.search(r'\sfill="[^"]*"', attrs)
    return f'<svg x="{x}" y="{y}" width="{s}" height="{s}" viewBox="0 0 128 128"{fill.group(0) if fill else ""}>{inner}</svg>'

# ---------------------------------------------------------------- racha: calendario de los últimos 6 meses
def streak(theme, T):
    days = DATA["days"]; best = run = 0
    for *_, n, _ in days: run = run + 1 if n else 0; best = max(best, run)
    active = sum(1 for d in days if d[2]); weeks = [[]]
    for d in days:
        if d[1] == 0 and weeks[-1]: weeks.append([])
        weeks[-1].append(d)
    weeks = weeks[-26:]; Q = 21; X, Y = 62, 78; it = []; b = [window(840, 246, T, theme, "contribuciones", "últimos 6 meses", T["bg"])]; prev = None
    top = max(range(26), key=lambda i: sum(d[2] for d in weeks[i]))
    for r, n in [(1, "lun"), (3, "mié"), (5, "vie")]: b.append(text(22, Y + r * Q + 14, n, T["mut"], 13))
    for c, w in enumerate(weeks):
        m = date.fromisoformat(w[0][0]).month
        if m != prev and (c == 0 or c < 25) and not (c == 0 and date.fromisoformat(weeks[1][0][0]).month != m): b.append(text(X + c * Q, Y - 9, "ene feb mar abr may jun jul ago sep oct nov dic".split()[m - 1], T["mut"], 13)); prev = m
        for _, r, _, lv in w:
            it.append((T["empty"], "", 0, sq(X + c * Q, Y + r * Q, Q - 3)))
            if lv: it.append((T["ramp"][lv - 1], "p", .4 + c * .11 + r * .02, sq(X + c * Q, Y + r * Q, Q - 3)))
            it.append((T["hot"], "s", c * .06 - 1.5, sq(X + c * Q, Y + r * Q, Q - 3))) if lv else None
    b.append(paths(it)); b.append(f'<rect x="{X+top*Q-3}" y="{Y-3}" width="{Q+3}" height="{7*Q+3}" rx="5" fill="none" stroke="{T["hot"]}" stroke-width="2"{an("i", 3.6)}/>')
    for i, (v, n) in enumerate([(DATA["total"], "contribuciones en 12 meses"), (active, "días activos"), (best, "días de mejor racha")]):
        y = 92 + i * 54; b.append(f'<g{an("i", 3.4 + i * .3)}>{text(640, y, str(v), T["acc"] if i == 0 else T["fg"], 23, 700)}{text(640, y+19, n, T["mut"], 13)}</g>')
    save("streak", theme, 840, 246, f"{DATA['total']} contribuciones en el último año, {active} días activos, mejor racha de {best} días", "".join(b))

# ---------------------------------------------------------------- proyectos y enlaces
PROJECTS = [("pricehunt", "PriceHunt", ["Rastrea ofertas de tus marcas y guarda", "el historial de precios cada día."], ["Python", "PostgreSQL", "Docker"]), ("cidr", "calculadora-cidr", ["Calcula subredes CIDR y cuántas IP", "puedes usar en una subred de Azure."], ["JavaScript"])]

def cards(theme, T):
    save("projects", theme, 840, 44, "Proyectos", window(840, 44, T, theme, "proyectos", "gh repo list"))
    for k, (slug, name, desc, tech) in enumerate(PROJECTS):
        b = panel(0, 414, 156, T) + f'<path{an("i", .2)} fill="none" stroke="{T["mut"]}" stroke-width="1.8" d="M22 40V25q0-3 3-3h11v18H24.5a2 2 0 0 0 0 5H36v-5"/>' + text(48, 40, name, T["acc"], 18, 700, a=an("i", .3 + k * .15))
        b += paths([(T["ramp"][(j + k) % 4], "p", .8 + j * .15 + k * .1, sq(336 + j * 15, 26, 12)) for j in range(4)])
        b += "".join(text(22, 74 + i * 22, l, T["fg"], 15, a=an("i", .6 + i * .25 + k * .15)) for i, l in enumerate(desc)); x = 40
        b += f'<path{an("p", 1.2 + k * .15)} fill="{T["ramp"][2]}" d="{sq(22, 122, 12)}"/>'
        for i, t in enumerate(tech): b += text(x, 133, t, T["fg"] if i == 0 else T["mut"], 14, 600, a=an("i", 1.3 + i * .2 + k * .15)); x += len(t) * 8 + 18
        save(f"project-{slug}", theme, 414, 156, f"{name}: {' '.join(desc)} {', '.join(tech)}", b)

# ---------------------------------------------------------------- escenas: editor, dominio y pull request
UI = {"dark": dict(green="#3fb950", red="#f85149", violet="#a371f7", glow=.16), "light": dict(green="#1a7f37", red="#cf222e", violet="#8250df", glow=.1)}

class Scene:
    """Animaciones con tiempos propios en segundos. El estado sin animar es siempre el final (prefers-reduced-motion)."""
    def __init__(self, loop=LOOP): self.css, self.loop = [], loop
    def kf(self, pts, extra="linear"):
        n = f"k{len(self.css)}"; self.css.append(f"@keyframes {n}{{" + "".join(f"{min(t / self.loop, 1) * 100:.2f}%{{{s}}}" for t, s in pts) + "}")
        return f"animation:{n} {self.loop}s {extra} infinite"
    def show(self, t0, t1=None, fade=.2):
        pts = [(0, "opacity:0"), (t0, "opacity:0"), (t0 + fade, "opacity:1")]
        if t1: return ' opacity="0" style="' + self.kf(pts + [(t1, "opacity:1"), (t1 + fade, "opacity:0"), (self.loop, "opacity:0")]) + '"'
        return ' style="' + self.kf(pts + [(self.loop, "opacity:1")]) + '"'
    def rise(self, x, y, w, h, t0, inner):
        """El texto sube desde detrás de una máscara."""
        a = self.kf([(0, f"transform:translateY({h}px)"), (t0, f"transform:translateY({h}px);animation-timing-function:cubic-bezier(.16,1,.3,1)"), (t0 + .8, "transform:none"), (LOOP, "transform:none")])
        return f'<svg x="{x}" y="{y}" width="{w}" height="{h}"><g style="{a}">{inner}</g></svg>'
    def wrap(self, body):
        a = self.kf([(0, "opacity:1"), (13.3, "opacity:1"), (13.8, "opacity:0"), (LOOP, "opacity:0")])
        return f'<g style="{a}">{body}</g><style>{"".join(self.css)}</style>'

def glow(i, x, w, h, color, op, a=""):
    return f'<defs><radialGradient id="{i}"><stop offset="0" stop-color="{color}" stop-opacity="{op}"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient></defs><rect x="{x+1.5}" y="1.5" width="{w-3}" height="{h-3}" rx="9" fill="url(#{i})"{a}/>'

def mono(x, y, s, fill, size, adv, weight=400):
    """Texto con cada letra en su columna, para que el ancho no dependa de la fuente."""
    out = []
    for m in re.finditer(r"\S+", s):
        xs = " ".join(f"{x + (m.start() + k) * adv:.1f}" for k in range(len(m[0]))); out.append(f'<text x="{xs}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}">{esc(m[0])}</text>')
    return "".join(out)

def window(W, H, T, theme, tab, right, body=None):
    """Marco de consola: tres cuadrados, pestaña con el nombre y una nota a la derecha."""
    w = 44 + len(tab) * 8.6; g = UI[theme]["green"]
    return panel(0, W, H, T) + f'<rect x="1.5" y="1.5" width="{W-3}" height="{H-3}" rx="9" fill="{body or T["tile"]}"/>' + (f'<path stroke="{T["line"]}" d="M1 42.5H{W-1}"/>' if H > 50 else "") + "".join(f'<path fill="{T["ramp"][1]}" d="{sq(20 + k * 17, 16, 11)}"/>' for k in range(3)) \
        + f'<rect x="86" y="1.5" width="{w:.0f}" height="{min(41, H - 3)}" fill="{T["bg"]}"/><rect x="86" y="1" width="{w:.0f}" height="2" fill="{g}"/><path fill="{g}" d="{sq(99, 17, 10)}"/>' + text(116, 27, tab, T["fg"], 14, 600) + text(W - 20, 27, right, T["mut"], 12, anchor="end")

def typed(S, theme, T, X, y, line, tokens, t, dur, adv=9, bar=None, keep=False):
    """Una línea que se teclea: el texto está debajo de una tapa que se retira letra a letra, con el cursor delante."""
    n, w = len(line), len(line) * adv; hid = "transform:scaleX(1)"; b = [mono(X + s * adv, y, tk, col, 15, adv, wt) for s, tk, col, wt in tokens]
    a = S.kf([(0, hid), (t, hid + f";animation-timing-function:steps({n})"), (t + dur, "transform:scaleX(0)"), (LOOP, "transform:scaleX(0)")])
    b.append(f'<rect x="{X-1}" y="{y-17}" width="{w+3}" height="24" fill="{T["tile"]}" style="transform:scaleX(0);transform-box:fill-box;transform-origin:right;{a}"/>')
    c = S.kf([(0, "transform:none"), (t, f"transform:none;animation-timing-function:steps({n})"), (t + dur, f"transform:translateX({w}px)"), (LOOP, f"transform:translateX({w}px)")])
    hl = f'<rect x="2" y="{y-18}" width="{bar}" height="26" fill="{T["fg"]}" opacity=".06"/>' if bar else ""
    b.append(f'<g{S.show(t, None if keep else t + dur, .01)}>{hl}<g style="transform:translateX({w}px);{c}"><path{an("b", 0) if keep else ""} fill="{SNAKE[theme][1]}" d="{sq(X + 2, y - 13, 9, 16)}"/></g></g>')
    return "".join(b)

FILES = {"editor": ("gary.json", ['{', '  "rol": "Systems Engineer",', '  "empresa": "Sothis (PLM, Barcelona)",', '  "plataformas": ["Siemens Teamcenter", "Tecnomatix"],',
                                  '  "sistemas": ["Windows Server", "Active Directory", "Tomcat", "SQL Server"],', '  "especialización": ["Azure", "AWS", "DevOps"]', '}']),
         "experience": ("experiencia.json", ['{', '  "jul 2023 → hoy": { "empresa": "Sothis", "rol": "Systems Engineer (PLM)" },', '  "abr 2022": { "empresa": "Alten Spain", "rol": "Desarrollador de software" },',
                                             '  "jun 2021": { "empresa": "Clicc", "rol": "Technical Support Help Desk" }', '}']),
         "education": ("estudios.json", ['{', '  "2024 → hoy": { "título": "Grado en Ingeniería Informática", "centro": "UOC" },', '  "2021": { "título": "CFGS DAM", "área": "Desarrollo de aplicaciones" },',
                                         '  "2020": { "título": "CFGS ASIR", "área": "Administración de sistemas" }', '}'])}

def editor(name, theme, T):
    tab, lines = FILES[name]; U, S = UI[theme], Scene(); W, H = 840, 86 + len(lines) * 26; b = []; t = .5
    for n, line in enumerate(lines):
        assert len(line) <= 83, line
        y = 78 + n * 26; dur = max(.12, len(line) * .02); toks = []
        for m in re.finditer(r'"[^"]*"(?=:)|"[^"]*"|[^"]+', line):
            key = line[m.end():m.end() + 1] == ":"; toks.append((m.start(), m[0], T["fg"] if key else U["green"] if m[0][0] == '"' else T["mut"], 600 if key else 400))
        b += [text(44, y, str(n + 1), T["mut"], 13, anchor="end"), typed(S, theme, T, 66, y, line, toks, t, dur, bar=W - 4, keep=n == len(lines) - 1)]; t += dur + .1
    save(name, theme, W, H, tab + ": " + " ".join(l.strip() for l in lines), window(W, H, T, theme, tab, "JSON") + S.wrap("".join(b)))

def prompt(S, theme, T, y, cmd, t, **k):
    return typed(S, theme, T, 22, y, "$ " + cmd, [(0, "$", UI[theme]["green"], 700), (2, cmd, T["fg"], 600)], t, len(cmd) * .03, **k)

def stack(theme, T):
    S = Scene(); W, H = 840, 446; b = []
    for g, folder in enumerate(["sistemas", "desarrollo", "cloud-devops"]):
        y0 = 72 + g * 126; t = .4 + g * 1.5; b.append(prompt(S, theme, T, y0, "ls ~/stack/" + folder, t))
        for c, (key, name) in enumerate(STACK[g * 7:g * 7 + 7]):
            x, y, w, d = 20 + c * 114.6, y0 + 14, 107, t + .75 + c * .1
            a = S.kf([(0, "opacity:0;transform:scale(.2)"), (d, "opacity:0;transform:scale(.2)"), (d + .25, "opacity:1;transform:scale(1.1)"), (d + .4, "opacity:1;transform:none"), (LOOP, "opacity:1;transform:none")])
            b.append(f'<g style="transform-box:fill-box;transform-origin:center;{a}"><rect x="{x:.1f}" y="{y}" width="{w}" height="86" rx="8" fill="{T["bg"]}" stroke="{T["line"]}" stroke-width="1.3"/>{logo(key, round(x + w/2 - 20, 1), y + 11, 40, T, theme)}{text(round(x + w/2, 1), y + 72, name, T["fg"], 13.5, 600, "middle")}</g>')
    save("stack", theme, W, H, "Stack. Sistemas: " + ", ".join(n for _, n in STACK[:7]) + ". Desarrollo: " + ", ".join(n for _, n in STACK[7:14]) + ". Cloud y DevOps: " + ", ".join(n for _, n in STACK[14:]), window(W, H, T, theme, "stack", f"{len(STACK)} herramientas") + S.wrap("".join(b)))

SERVICES = ["Teamcenter", "Windows Server", "Active Directory", "SQL Server", "Tomcat"]

def monitor(theme, T):
    """Simulación: un servicio cae, se reinicia y todo vuelve a estar en pie."""
    U, S = UI[theme], Scene(); amber = "#d29922" if theme == "dark" else "#9a6700"; W, H, N, Q = 840, 292, 30, 14.5; t0, dt = 1.5, .2; at = lambda k: t0 + k * dt
    down, fix, up = 14, 17, 20; b = [prompt(S, theme, T, 74, "./monitor.sh --servicios", .4)]
    for r, name in enumerate(SERVICES):
        y = 110 + r * 29; bad = r == len(SERVICES) - 1; ok = f'{text(818, y, "en pie", U["green"], 14, 600, "end")}<path fill="{U["green"]}" d="{sq(23, y-11, 12)}"/>'
        b.append(f'<g{S.show(1.2 + r * .06)}>{text(46, y, name, T["fg"], 15, 600)}</g>')
        if bad:
            b.append(f'<g{S.show(1.3, at(down), .05)}>{ok}</g>')
            for a, z, col, s in [(down, fix, U["red"], "caído"), (fix, up, amber, "reiniciando")]: b.append(f'<g{S.show(at(a), at(z), .05)}>{text(818, y, s, col, 14, 700, "end")}<path fill="{col}" d="{sq(23, y-11, 12)}"/></g>')
            b.append(f'<g{S.show(at(up), None, .05)}>{ok}</g>')
        else: b.append(f'<g{S.show(1.3 + r * .06)}>{ok}</g>')
        b.append(f'<path fill="{T["empty"]}" d="{"".join(sq(230 + k * Q, y - 12, Q - 3) for k in range(N))}"/>')
    for k in range(N):  # todas las filas avanzan a la vez, columna a columna
        g = defaultdict(list)
        for r in range(len(SERVICES)):
            col = SNAKE[theme][(k * 7 + r * 5) % 4 == 0]
            if r == len(SERVICES) - 1 and down <= k < up: col = U["red"] if k < fix else amber
            g[col].append(sq(230 + k * Q, 98 + r * 29, Q - 3))
        b.append(f'<g{S.show(at(k), None, .1)}>' + "".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in g.items()) + "</g>")
    b.append(f'<g{S.show(at(down) + .3)}>{text(22, 268, "Tomcat no responde", U["red"], 14, 600)}</g><g{S.show(at(fix))}>{text(184, 268, "→ reinicio del servicio", amber, 14, 600)}</g><g{S.show(at(up))}>{text(392, 268, "→ recuperado", U["green"], 14, 600)}</g>')
    b.append(S.rise(598, 248, 222, 30, at(N) + .1, text(220, 20, "5/5 servicios en pie", T["fg"], 16, 700, "end")))
    save("monitor", theme, W, H, "Simulación de monitor de servicios: " + ", ".join(SERVICES) + ". Tomcat cae, se reinicia y los 5 servicios quedan en pie", window(W, H, T, theme, "monitor", "simulación") + S.wrap("".join(b)))

# ---------------------------------------------------------------- presentación en español e inglés, a la vez
ABOUT = {"es": ("Español", "sobre-mi.md", ["**Systems Engineer** en **Sothis** (PLM, Barcelona). Opero plataformas **Siemens Teamcenter y Tecnomatix** sobre Windows Server, Active Directory, Tomcat y SQL Server, y me estoy especializando en **Azure, AWS y DevOps**.",
                "Antes trabajé en desarrollo de software en **Alten Spain** y en help desk en **Clicc**. También estudio el Grado en Ingeniería Informática en la **UOC**."]),
         "en": ("English", "about-me.md", ["**Systems Engineer** at **Sothis** (PLM, Barcelona). I run **Siemens Teamcenter and Tecnomatix** on Windows Server, Active Directory, Tomcat and SQL Server, and I'm specialising in **Azure, AWS and DevOps**.",
                "Previously I worked in software development at **Alten Spain** and on the help desk at **Clicc**. I'm also studying for a degree in Computer Engineering at **UOC**."])}

def wrap_bold(s, n):
    """Parte un texto con **negrita** en líneas de n letras: [(columna, palabra, negrita)]."""
    out, x, bold = [[]], 0, False
    for m in re.finditer(r"\*\*|( +)|((?:(?!\*\*)[^ ])+)", s):
        if m[0] == "**": bold = not bold
        elif m[1]: x += len(m[1])
        else:
            if x + len(m[2]) > n and out[-1] and s[:m.start()].rstrip("*").endswith(" "): out.append([]); x = 0
            out[-1].append((x, m[2], bold)); x += len(m[2])
    return out

def marks(S, line, x, y, adv, t, color):
    """Bloques de color que se extienden bajo las palabras clave seguidas."""
    out, i = [], 0
    while i < len(line):
        j = i
        if line[i][2]:
            while j + 1 < len(line) and line[j + 1][2]: j += 1
            a, z = line[i][0], line[j][0] + len(line[j][1])
            k = S.kf([(0, "transform:scaleX(0)"), (t, "transform:scaleX(0);animation-timing-function:cubic-bezier(.16,1,.3,1)"), (t + .6, "transform:none"), (S.loop, "transform:none")])
            out.append(f'<rect x="{x + a * adv - 3:.1f}" y="{y - 13}" width="{(z - a) * adv + 6:.1f}" height="19" rx="4" fill="{color}" style="transform-box:fill-box;transform-origin:left;{k}"/>')
        i = j + 1
    return "".join(out)

def duo(theme, T, mobile=False):
    """Escritorio: dos columnas. Móvil: un idioma encima del otro, con la letra más grande."""
    U, S, dark = UI[theme], Scene(30), theme == "dark"; v, g = U["violet"], U["green"]
    W, CW, adv, size, Q, n = (420, 416, 8.7, 14.5, 26, 44) if mobile else (840, 417, 8, 13.4, 25, 48)
    L = [[l for i, p in enumerate(ABOUT[k][2]) for l in ([[]] if i else []) + wrap_bold(p, n)] for k in ("es", "en")]; rows = max(map(len, L))
    hs = [len(l) * Q + 60 for l in L] if mobile else [rows * Q + 60] * 2; H = sum(hs) + 2 if mobile else hs[0]
    cols = [(v, "#5b34a3" if dark else "#dccbfa", "#ffffff" if dark else "#3b1a78"), (g, "#1f6f3a" if dark else "#aceebb", "#ffffff" if dark else "#0b3d1c")]
    top, b, last = "", [], .5 + rows * .3 + .9
    for k, lang in enumerate(("es", "en")):
        name, file, _ = ABOUT[lang]; c, strong, ink = cols[k]; x0, y0 = (2, k * (hs[0] + 2)) if mobile else (2 + k * 419, 0)
        top += f'<rect x="{x0}" y="{y0 + 2}" width="{CW}" height="38" fill="{c}" opacity=".17"/><rect x="{x0}" y="{y0 + 40}" width="{CW}" height="{hs[k] - 42}" fill="{c}" opacity=".07"/><path{an("b", k * .5)} fill="{c}" d="{sq(x0 + 18, y0 + 15, 12)}"/>' + text(x0 + 38, y0 + 26, name, T["fg"], 15, 700) + text(x0 + CW - 17, y0 + 26, file, c, 13, 600, "end")
        for r, line in enumerate(L[k]):
            y, t, off = y0 + 64 + r * Q, .5 + r * .3 + k * .15, f"transform:translateX({70 if k else -70}px)"
            a = S.kf([(0, "opacity:0;" + off), (t, f"opacity:0;{off};animation-timing-function:cubic-bezier(.16,1,.3,1)"), (t + .7, "opacity:1;transform:none"), (S.loop, "opacity:1;transform:none")])
            if line: b.append(f'<g style="{a}">{marks(S, line, x0 + 18, y, adv, last + r * .16, strong)}' + "".join(mono(x0 + 18 + x * adv, y, w, ink if bold else T["fg"], size, adv, 700 if bold else 400) for x, w, bold in line) + "</g>")
    # cuadrados que cruzan de un idioma al otro, en los dos sentidos
    for r in range(12 if mobile else rows):
        for k in range(8 if not mobile else 5):
            go = 1 if (r + k) % 2 else -1; t = .7 + r * .3 + k * .05
            x, y, mv = (20 + r * 33 + k * 6, hs[0] - go * (40 + k * 9), f"translateY({go * 150}px)") if mobile else (419 - go * (60 + k * 9), 52 + r * Q + (k % 3) * 3, f"translateX({go * 210}px)")
            a = S.kf([(0, "opacity:0;transform:none"), (t, "opacity:0;transform:none"), (t + .1, "opacity:1;transform:none;animation-timing-function:cubic-bezier(.3,0,.3,1)"), (t + .8, f"opacity:0;transform:{mv}"), (S.loop, f"opacity:0;transform:{mv}")])
            b.append(f'<path fill="{v if go > 0 else g}" opacity="0" style="{a}" d="{sq(x, y, 9)}"/>')
    # divisor que late y dos luces que recorren el borde
    pos = [(8 + k * 14, hs[0] - 3.5) for k in range(29)] if mobile else [(415.5, 46 + k * 14) for k in range((H - 52) // 14)]
    pulse = "".join(f'<path fill="{v if k % 2 else g}" style="animation:pu 3.2s ease-in-out {-k * .2:.1f}s infinite" d="{sq(x, y, 9)}"/>' for k, (x, y) in enumerate(pos))
    edge = "".join(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="none" stroke="{c}" stroke-opacity="{op}" stroke-width="2.2" stroke-linecap="round" pathLength="100" stroke-dasharray="{d} {100-d}" stroke-dashoffset="{d-20}" style="animation:e{d} 9s linear {-k * 4.5}s infinite"/>' for k, c in enumerate((v, g)) for d, op in ((20, .35), (9, 1)))
    css = "@keyframes pu{0%,100%{opacity:.12}50%{opacity:1}}@keyframes e20{from{stroke-dashoffset:0}to{stroke-dashoffset:-100}}@keyframes e9{from{stroke-dashoffset:-11}to{stroke-dashoffset:-111}}"
    fade = S.kf([(0, "opacity:1"), (S.loop - .7, "opacity:1"), (S.loop - .2, "opacity:0"), (S.loop, "opacity:0")])
    line = "" if mobile else f'<path fill="{T["line"]}" d="M419 2h2v{H-4}h-2z"/>'
    save("duo-mobile" if mobile else "duo", theme, W, H, " ".join(f"{a}: {' '.join(p)}" for a, _, p in ABOUT.values()).replace("**", ""),
         panel(0, W, H, T) + f'<rect x="1.5" y="1.5" width="{W-3}" height="{H-3}" rx="9" fill="{T["tile"]}"/><svg x="1.5" y="1.5" width="{W-3}" height="{H-3}" viewBox="1.5 1.5 {W-3} {H-3}">{top}{line}<g style="{fade}">{"".join(b)}</g>{pulse}</svg><style>{css}{"".join(S.css)}</style>{edge}')

def domain(theme, T):
    U, S = UI[theme], Scene(); rnd = random.Random(9); W, H, adv, X, y = 840, 72, 11, 64, 43; old, new = "mi-portfolio-final-v3-2.vercel.app", "ryancloudops.github.io"
    box = lambda c, a: f'<rect x="1.5" y="1.5" width="{W-3}" height="{H-3}" rx="9" fill="{c}" fill-opacity=".09" stroke="{c}" stroke-width="1.5"{a}/>'
    strike = S.kf([(0, "transform:scaleX(0)"), (1.7, "transform:scaleX(0)"), (2.2, "transform:scaleX(1)"), (LOOP, "transform:scaleX(1)")])
    b = [box(U["red"], S.show(1.7, 3)), box(U["green"], S.show(3.5)), f'<g{S.show(.2, 3, .1)}>{mono(X, y, old, T["mut"], 18, adv)}</g>',
         f'<g{S.show(1.7, 3, .1)}><path fill="{U["red"]}" d="{sq(28, 27, 18)}"/>{mono(X, y, old, U["red"], 18, adv)}<rect x="{X}" y="{y-7}" width="{len(old)*adv}" height="2" fill="{U["red"]}" style="transform-box:fill-box;transform-origin:left;{strike}"/></g>']
    for k in range(len(old)):  # la dirección vieja se rompe en cuadrados y se recompone en la nueva
        t = 2.9 + k * .02; b.append(f'<path fill="{rnd.choice([U["green"], SNAKE[theme][1], T["ramp"][1], T["ramp"][2]])}"{S.show(t, t + .45 + rnd.random() * .3, .08)} d="{sq(X + k * adv, y - 12, adv - 2)}"/>')
    n = new.index(".")
    for k, ch in enumerate(new): b.append(f'<g{S.show(3.5 + k * .035, None, .1)}>{mono(X + k * adv, y, ch, T["fg"] if k < n else U["green"], 18, adv, 700)}</g>')
    b.append(f'<g{S.show(3.5)}><path fill="{U["green"]}" d="{sq(28, 32, 18, 15)}"/><path d="M32 32v-4a5 5 0 0 1 10 0v4" fill="none" stroke="{U["green"]}" stroke-width="2.4"/></g>')
    b.append(S.rise(W - 230, 22, 210, 30, 4.4, text(210, 20, "ver portfolio →", T["fg"], 16, 600, "end")))
    save("domain", theme, W, H, "Portfolio: " + new, panel(0, W, H, T) + S.wrap("".join(b)))

SIEMENS = [("manager", "Manager", "mar 2025"), ("professional", "Professional", "mar 2025"), ("associate25", "Associate", "feb 2025"), ("associate24", "Associate", "feb 2024")]
CERTS = [("nunsys", "Virtualización VMware", "Nunsys", "nov 2023"), ("linkedin", "Copias de seguridad", "LinkedIn Learning", "may 2023"), ("linkedin", "DevOps esencial", "LinkedIn Learning", "may 2023"), ("openwebinars", "Servidor web Apache 2.4", "OpenWebinars", "ene 2021")]
png = lambda n, x, y, s: f'<image x="{x}" y="{y}" width="{s}" height="{s}" href="data:image/png;base64,{base64.b64encode((HERE / "badges" / (n + ".png")).read_bytes()).decode()}"/>'

def certs(theme, T):
    U = UI[theme]; save("certs-head", theme, 840, 44, "Certificaciones", window(840, 44, T, theme, "certificaciones", f"{len(SIEMENS) + len(CERTS)} obtenidas"))
    # insignias oficiales de Siemens (Credly): una imagen por insignia para que cada una lleve su enlace
    for k, (slug, level, when) in enumerate(SIEMENS):
        W, H = 204, 226; css = "@keyframes fl{0%,100%{transform:translateY(3px)}50%{transform:translateY(-3px)}}@keyframes sh{0%,55%{transform:translateX(-120px)}80%,100%{transform:translateX(260px)}}"
        b = f'<style>{css}</style><defs><linearGradient id="g"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".38"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
        b += f'<g style="animation:fl 4s ease-in-out {-k * .5}s infinite"><svg x="18" y="16" width="168" height="168">{png("siemens-" + slug, 0, 0, 168)}<g style="transform:translateX(-120px);animation:sh 6s ease-in-out {k * .35}s infinite backwards"><path d="M30 0h50l-40 168h-50z" fill="url(#g)"/></g></svg></g>'
        b += f'<path fill="{U["green"]}" d="{sq(18, 201, 10)}"/>' + text(35, 210, when, T["mut"], 13) + text(186, 210, "ver ↗", U["green"], 13, 700, "end")
        save(f"cert-{slug}", theme, W, H, f"Siemens Technical Support {level}, {when}", panel(0, W, H, T) + b)
    # banda sin fin: la tira va dos veces seguidas y se desplaza justo el ancho de una
    W, H, P = 840, 112, 304; b = []
    for i, (art, name, org, when) in enumerate(CERTS):
        x = i * P + 6; b.append(f'<rect x="{x}" y="14" width="{P-12}" height="84" rx="8" fill="{T["bg"]}" stroke="{T["line"]}" stroke-width="1.3"/>' + (png(art, x + 16, 30, 52) if art != "linkedin" else logo(art, x + 16, 30, 52, T, theme)))
        b.append(text(x + 82, 45, name, T["fg"], 15, 700) + text(x + 82, 65, org, T["mut"], 13) + f'<path fill="{U["green"]}" d="{sq(x + 82, 75, 9)}"/>' + text(x + 97, 84, when, T["mut"], 12.5))
    L = len(CERTS) * P; fade = "".join(f'<linearGradient id="{i}"><stop offset="0" stop-color="{T["tile"]}" stop-opacity="{a}"/><stop offset="1" stop-color="{T["tile"]}" stop-opacity="{1-a}"/></linearGradient>' for i, a in (("fl", 1), ("fr", 0)))
    body = f'<style>@keyframes mq{{to{{transform:translateX(-{L}px)}}}}</style><defs>{fade}<g id="tira">{"".join(b)}</g></defs><rect x="1.5" y="1.5" width="{W-3}" height="{H-3}" rx="9" fill="{T["tile"]}"/>'
    body += f'<svg x="2" y="2" width="{W-4}" height="{H-4}" viewBox="2 2 {W-4} {H-4}"><g style="animation:mq 24s linear infinite"><use href="#tira"/><use href="#tira" x="{L}"/></g></svg><rect x="2" y="8" width="50" height="{H-16}" fill="url(#fl)"/><rect x="{W-52}" y="8" width="50" height="{H-16}" fill="url(#fr)"/>'
    save("certs", theme, W, H, "Más certificaciones: " + "; ".join(f"{n}, {o}, {w}" for _, n, o, w in CERTS), panel(0, W, H, T) + body)

# (nombre, orden de consola, color oscuro, color claro, dibujo de 12x12; "2" y "3" se animan aparte)
LINKS = {"portfolio": ("Portfolio", "open web", "#3fb950", "#1a7f37", None),
         "cv": ("CV", "cat cv.pdf", "#a371f7", "#8250df", "011111110000 010000011000 010000011100 010000000100 010222220100 010000000100 010222220100 010000000100 010222200100 010000000100 010000000100 011111111100"),
         "linkedin": ("LinkedIn", "connect", "#58a6ff", "#0a66c2", "000000000000 033000000000 033000000000 000000000000 011011011100 011011111110 011011100110 011011000110 011011000110 011011000110 011011000110 000000000000"),
         "email": ("Email", "mail gary", "#f78166", "#bc4c00", "000000000000 000000000000 111111111111 110000000011 101000000101 100100001001 100011110001 100000000001 100000000001 100000000001 111111111111 000000000000")}

def globe(phase):
    """Un fotograma de la bola del mundo: contorno, paralelos y meridianos girados."""
    on = set()
    for r in range(12):
        for c in range(12):
            x, y = (c - 5.5) / 5.7, (r - 5.5) / 5.7; d = math.hypot(x, y)
            if d > 1.02: continue
            lon = math.asin(max(-1, min(1, x / max(.01, math.sqrt(max(.0001, 1 - y * y)))))); step = math.pi / 3
            if d > .84 or r in (3, 8) or abs((lon + phase * step + step / 2) % step - step / 2) < .17: on.add((c, r))
    return on

def links(theme, T):
    W, H, Q, X, Y = 204, 138, 5.4, 69.6, 16
    css = "@keyframes g26{from{stroke-dashoffset:0}to{stroke-dashoffset:-100}}@keyframes g12{from{stroke-dashoffset:-14}to{stroke-dashoffset:-114}}@keyframes fr{0%{opacity:1}25%,100%{opacity:0}}@keyframes ln{0%{transform:scaleX(0)}18%,85%{transform:scaleX(1)}100%{transform:scaleX(0)}}@keyframes bo{0%,60%,100%{transform:none}70%{transform:translateY(-7px)}80%{transform:none}87%{transform:translateY(-3px)}94%{transform:none}}@keyframes no{0%,30%{transform:scale(0)}38%{transform:scale(1.35)}44%,92%{transform:scale(1)}100%{transform:scale(0)}}@keyframes sk{0%,36%,48%,100%{transform:none}39%,45%{transform:rotate(-5deg)}42%{transform:rotate(5deg)}}"
    cell = lambda c, r: sq(X + c * Q, Y + r * Q, Q - .8); mid = "transform-box:fill-box;transform-origin:center;"
    for k, (slug, (name, cmd, dark, light, art)) in enumerate(LINKS.items()):
        col = dark if theme == "dark" else light; b = f"<style>{css}</style>" + glow("gl", 0, W, H, col, .26 if theme == "dark" else .14)
        for dash, op in ((26, .35), (12, 1)):  # luz que recorre el borde
            b += f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="none" stroke="{col}" stroke-opacity="{op}" stroke-width="2" stroke-linecap="round" pathLength="100" stroke-dasharray="{dash} {100-dash}" stroke-dashoffset="{dash - 26}" style="animation:g{dash} 5s linear {-k * 1.25}s infinite"/>'
        if art is None:
            for f in range(4): b += f'<path fill="{col}"{" opacity=" + chr(34) + "0" + chr(34) if f else ""} style="animation:fr 1.4s step-end {f * .35 - 1.4:.2f}s infinite" d="{"".join(cell(*q) for q in sorted(globe(-f / 4)))}"/>'
        else:
            px = {v: [(c, r) for r, row in enumerate(art.split()) for c, z in enumerate(row) if z == v] for v in "123"}
            base = f'<path fill="{col}" d="{"".join(cell(*q) for q in px["1"])}"/>'
            for n, r in enumerate(sorted({r for _, r in px["2"]})): base += f'<path fill="{T["fg"]}" style="transform-box:fill-box;transform-origin:left;animation:ln 4s ease-out {n * .45:.2f}s infinite backwards" d="{"".join(cell(*q) for q in px["2"] if q[1] == r)}"/>'
            if px["3"]: base += f'<path fill="{T["fg"]}" style="animation:bo 2.4s ease-in-out infinite" d="{"".join(cell(*q) for q in px["3"])}"/>'
            if slug == "email": base = f'<g style="{mid}animation:sk 4s ease-in-out infinite">{base}</g><g style="{mid}animation:no 4s ease-out infinite"><path fill="{UI[theme]["red"]}" d="{sq(X + 10.4 * Q, Y + .4 * Q, 15)}"/>{text(X + 10.4 * Q + 7.5, Y + .4 * Q + 11.5, "1", "#fff", 11, 700, "middle")}</g>'
            b += base
        w = (len(cmd) + 2) * 7.2; x = (W - w - 9) / 2
        b += text(W / 2, 104, name, T["fg"], 17, 700, "middle") + mono(x, 124, "$", col, 12, 7.2, 700) + mono(x + 14.4, 124, cmd, T["mut"], 12, 7.2) + f'<path{an("b", k * .2)} fill="{col}" d="{sq(x + w + 2, 114, 6.5, 12)}"/>'
        save(f"link-{slug}", theme, W, H, name, panel(0, W, H, T) + b)

def pull(theme, T):
    U, S = UI[theme], Scene(); W, H = 840, 178; done, merged = 4.2, 5.4; N = 42
    badge = lambda c, s, a: f'<g{a}><rect x="22" y="20" width="{34 + len(s) * 9}" height="26" rx="13" fill="{c}" fill-opacity=".16" stroke="{c}"/><path fill="{c}" d="{sq(33, 28, 10)}"/>{text(49, 38, s, c, 14, 700)}</g>'
    b = [glow("gv", 0, W, H, U["violet"], U["glow"] * 2.2, S.show(merged, None, .6)), f'<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="10" fill="none" stroke="{U["violet"]}" stroke-width="1.5"{S.show(merged, None, .4)}/>',
         badge(U["green"], "Open", S.show(.2, merged, .1)), badge(U["violet"], "Merged", S.show(merged + .1)),
         S.rise(22, 56, 620, 32, .4, text(0, 23, "feat: siguiente proyecto", T["fg"], 21, 700)),
         f'<g{S.show(.9)}>{text(W - 22, 38, "main ← ryancloudops", T["mut"], 14, anchor="end")}</g>',
         f'<g{S.show(1.1, done, .1)}>{text(22, 116, "Ejecutando checks…", T["mut"], 14)}</g>',
         f'<g{S.show(done + .1)}><path fill="none" stroke="{U["green"]}" stroke-width="2.6" d="M23 111l4 4 8-9"/>{text(44, 116, "Todos los checks han pasado", T["fg"], 14, 600)}</g>',
         f'<g{S.show(merged + .3)}>{text(W - 22, 116, "fusionado en main", U["violet"], 14, 700, "end")}</g>']
    q = (W - 44) / N; green = SNAKE[theme]
    for k in range(N):
        d = sq(22 + k * q, 136, q - 3); t = 1.3 + k * (done - 1.5) / N
        b.append(f'<path fill="{T["empty"]}" d="{d}"/><path fill="{green[k % 3 == 0]}"{S.show(t, None, .08)} d="{d}"/><path fill="{U["violet"]}"{S.show(merged + k * .02, None, .1)} d="{d}"/>')
    save("pull", theme, W, H, "Pull request: feat: siguiente proyecto. Checks superados y fusionado en main", panel(0, W, H, T) + S.wrap("".join(b)))

if __name__ == "__main__":
    if len(sys.argv) > 2: OUT = Path(sys.argv[2])
    OUT.mkdir(parents=True, exist_ok=True); G = portrait()
    for th, T in themes(sys.argv[1] if len(sys.argv) > 1 else DEFAULT).items(): hero(th, T, G); quote(th, T); stack(th, T); monitor(th, T); streak(th, T); cards(th, T); [editor(n, th, T) for n in FILES]; duo(th, T); duo(th, T, True); certs(th, T); links(th, T); domain(th, T); pull(th, T)
