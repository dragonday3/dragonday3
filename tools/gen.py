#!/usr/bin/env python3
"""Generate the GitHub profile image: assets/terminal.svg

One Kali Linux terminal running tmux, five panes:
  0 neofetch   skull logo + profile
  1 nmap       Kairavi's repos as services; state/version live from tools/repos.json (tools/fetch.py)
  2 purple     held-out ATT&CK detection rates, her 50 Sigma rules vs SigmaHQ (purple-detection-lab, via repos.json)
  3 grc        5x5 likelihood x impact risk matrix + frameworks
  4 git log    live recent commits (tools/recent_commits.json, written by the Action) + cert roadmap
  5 geo        orbit animation + live geovault/geovault-infra status + NDVI raster with a satellite scan pass

Self-contained SVG, stdlib only. CSS animations play inside GitHub's image proxy.
Run:  py -3.10 tools/gen.py
"""
import os, re, html, json, math, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets", "terminal.svg")

C = dict(
    bg="#0b0f17", bar="#151b26", border="#263042", text="#d0d7e2", dim="#6b7a90",
    blue="#367bf0", red="#ff4757", green="#2ed573", yellow="#ffd32a", cyan="#22c7d6",
    orange="#ff9f43", magenta="#c56cf0", tmux="#2ed573",
)
FONT = "'JetBrains Mono','Fira Code','Cascadia Code','DejaVu Sans Mono',ui-monospace,monospace"
FS, LH = 13, 18
CW = FS * 0.6                     # monospace advance
W, H = 1200, 1084
TOP, STATUS = 34, 26              # window title bar, tmux status bar
MID = 434                         # y where the middle row of panes starts
GEO = 808                         # y where the full-width geo pane starts

_delay = [0.0]


def esc(s):
    return html.escape(s, quote=True)


def T(x, y, spans, size=FS, anim=True, weight=None, anchor=None):
    """Text line. spans = str or [(text, color), ...]. anim=True fades it in after the previous line."""
    if isinstance(spans, str):
        spans = [(spans, "text")]
    inner = "".join(f'<tspan fill="{C.get(k, k)}">{esc(s)}</tspan>' for s, k in spans)
    st = ""
    if anim:
        _delay[0] += 0.12
        st = f' class="l" style="animation-delay:{_delay[0]:.2f}s"'
    w = f' font-weight="{weight}"' if weight else ""
    a = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}"{w}{a}{st} xml:space="preserve">{inner}</text>'


def prompt(x, y, path, cmd):
    """Kali root-style zsh prompt: blue frame, red user@host."""
    return [
        T(x, y, [("┌──(", "blue"), ("kairavi㉿kali", "red"), (")-[", "blue"), (path, "text"), ("]", "blue")], weight="bold"),
        T(x, y + LH, [("└─", "blue"), ("$ ", "red"), (cmd, "text")]),
    ]


def recent_commits():
    try:
        with open(os.path.join(HERE, "recent_commits.json"), encoding="utf-8") as f:
            return [c for c in json.load(f) if c.get("msg") and not c["msg"].startswith("Merge ")][:5]
    except (OSError, ValueError):
        return []


def clip(s, n):
    return s if len(s) <= n else s[: n - 1] + "…"


# ── panes ───────────────────────────────────────────────────────────────────
def pane_neofetch(x, y):
    out = prompt(x, y, "~", "neofetch")
    skull = [
        "     _______     ",
        "  .-'       '-.  ",
        " /   _     _   \\ ",
        "|   (o)   (o)   |",
        "|      / \\      |",
        " \\    '---'    / ",
        "  '-._|||||_.-'  ",
        "     |_|_|_|     ",
    ]
    info = [
        [("kairavi", "red"), ("@", "text"), ("kali", "red")],
        [("─" * 16, "dim")],
        [("name      ", "blue"), ("Kairavi Shah", "text")],
        [("role      ", "blue"), ("Red Team · GRC", "text")],
        [("focus     ", "blue"), ("offsec · appsec · mobile", "text")],
        [("          ", "blue"), ("detection eng · GRC", "text")],
        [("orbit     ", "blue"), ("space tech · geospatial", "text")],
        [("shell     ", "blue"), ("zsh · python3", "text")],
        [("arsenal   ", "blue"), ("semgrep codeql frida sigma", "text")],
        [("frameworks", "blue"), (" NIST·ISO27001·CIS", "text")],
        [("          ", "blue"), ("MITRE ATT&CK · OWASP", "text")],
    ]
    by = y + 2 * LH + 14
    for i, row in enumerate(skull):
        out.append(T(x, by + i * LH, [(row, "red")]))
    for i, row in enumerate(info):
        out.append(T(x + 19 * CW, by + i * LH, row))
    sy = by + len(info) * LH + 6
    for i, k in enumerate(["bg", "red", "green", "yellow", "blue", "magenta", "cyan", "text"]):
        out.append(f'<rect x="{x + 19 * CW + i * 22:.1f}" y="{sy:.1f}" width="20" height="12" fill="{C[k]}" stroke="{C["border"]}"/>')
    return out


SERVICES = {  # repo -> (port, shown name, description from the repo's README); live data from repos.json
    "reconmap": ("22/tcp", "reconmap", "passive attack-surface intel · CT · shodan"),
    "fuzzowl": ("80/tcp", "fuzzowl", "OpenAPI → OWASP API Top 10 DAST · SARIF"),
    "vulnsight": ("443/tcp", "vulnsight", "nmap→NVD CVEs · KEV+EPSS risk · fix verify"),
    "redops": ("4444/tcp", "redops", "red team campaigns · ATT&CK TTPs · OPSEC"),
    "geovault": ("8080/tcp", "geovault", "geospatial web app · GeoServer · threat model"),
    "geovault-infra": ("6443/tcp", "geovault-infra", "terraform · hardened AWS ap-south-1"),
    "appsec-pipeline": ("3000/tcp", "appsec-pipeline", "custom semgrep/codeql · SAST bench · CI gate"),
    "android-masvs-assessment": ("5555/tcp", "android-masvs", "OWASP MASVS v2 · frida · CVSS v4 findings"),
    "iso27001-dpdp-assessment": ("8000/tcp", "iso27001-dpdp", "93 Annex A controls · SoA · DPDP Act 2023"),
    "purple-detection-lab": ("514/udp", "purple-lab", "50 sigma rules → splunk·kql·elastic·qradar"),
    "credchain": ("8443/tcp", "credchain", "solidity credential verification · sepolia"),
    "STEGANOGRAPHY-APPLICATION": ("31337/tcp", "stego", "PyQt6 image steganography · password lock"),
}
MAX_ROWS = 10


def repos():
    try:
        with open(os.path.join(HERE, "repos.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def services(today=None):
    """Rows (port, name, state, tag, desc) for the most recently pushed repos.
    Curated repos always qualify; any other repo pushed in the last 30 days shows up on its own."""
    today = today or datetime.date.today()
    live = repos()
    rows, extra = [], 0
    for name in sorted(set(SERVICES) | set(live), key=lambda n: live.get(n, {}).get("pushed", ""), reverse=True):
        info = live.get(name, {})
        age = (today - datetime.date.fromisoformat(info["pushed"])).days if info.get("pushed") else 999
        if name in SERVICES:
            port, shown, desc = SERVICES[name]
        elif age <= 30:
            port, shown = f"{9000 + extra}/tcp", clip(name.lower(), 15)
            desc, extra = info.get("desc") or "new target — fingerprinting…", extra + 1
        else:
            continue
        state = "open" if age <= 30 else "filtered" if age <= 180 else "closed"
        tag = info.get("tag") or ""
        rows.append((port, shown, state, tag if re.match(r"v?\d", tag) else "dev", desc))
    return rows[:MAX_ROWS]


def pane_nmap(x, y):
    out = prompt(x, y, "~/recon", "nmap -sV --script=vuln github.com/dragonday3")
    yy = y + 2 * LH + 10
    out.append(T(x, yy, [("Starting Nmap 7.95 ( https://nmap.org )", "dim")]))
    out.append(T(x, yy + LH, [("Nmap scan report for ", "text"), ("github.com/dragonday3", "cyan")]))
    out.append(T(x, yy + 2 * LH, [("Host is up (0.0031s latency).", "text")]))
    out.append(T(x, yy + 3.5 * LH, [(f"{'PORT':<10}{'STATE':<9}{'SERVICE':<16}{'VERSION':<9}INFO", "yellow")], weight="bold"))
    rows = services()
    col = {"open": "green", "filtered": "yellow", "closed": "red"}
    for i, (port, name, state, tag, desc) in enumerate(rows):
        out.append(T(x, yy + (4.5 + i) * LH, [
            (f"{port:<10}", "text"), (f"{state:<9}", col[state]), (f"{name:<16}", "red"),
            (f"{clip(tag, 8):<9}", "cyan"), (clip(desc, 46), "text")]))
    ey = yy + (5 + MAX_ROWS) * LH
    out.append(T(x, ey, [("| vulners: ", "dim"), ("built from scratch in python — no black-box wrappers", "magenta")]))
    out.append(T(x, ey + LH, [("|_ ", "dim"), ("understand the attack before you automate it.", "magenta")]))
    n_open = sum(r[2] == "open" for r in rows)
    out.append(T(x, ey + 2.5 * LH, [("Nmap done: ", "text"), (f"{n_open} open", "green"),
                                    (f" · {len(rows) - n_open} quiet · state = last push (≤30d open)", "text")]))
    return out


TECHNIQUES = {  # ATT&CK id -> short name for the purple pane
    "T1003": "cred dump", "T1021": "remote svcs", "T1047": "WMI", "T1053": "sched task",
    "T1059": "powershell", "T1070": "log clear", "T1098": "acct manip", "T1110": "bruteforce",
    "T1136": "acct add", "T1543": "svc create", "T1547": "autostart", "T1558": "kerberoast",
    "T1562": "evasion",
}


def pane_purple(x, y):
    """Held-out detection per technique: her 50 Sigma rules (bar) vs SigmaHQ's 794 (tick)."""
    out = prompt(x, y, "~/purple", "sigma-eval --heldout evtx-to-mitre")
    rows = repos().get("purple-detection-lab", {}).get("heldout") or []
    yy = y + 2 * LH + 10
    if not rows:
        out.append(T(x, yy, [("no held-out run yet", "dim")]))
        return out
    bx, bw, step = x + 17 * CW, 150, 19
    out.append(T(x, yy, [(f"{'TECHNIQUE':<17}", "yellow"), (f"{'DETECTED':<20}", "yellow"), ("OURS SIGMA", "yellow")], weight="bold"))
    for i, (tid, ours, sigma, n) in enumerate(rows[:13]):
        ry = yy + 8 + (i + 1) * step
        po, ps = ours / n, sigma / n
        out.append(T(x, ry, [(tid + " ", "dim"), (TECHNIQUES.get(tid, "")[:10], "text")], anim=False))
        out.append(f'<rect x="{bx:.1f}" y="{ry - 9:.1f}" width="{bw}" height="9" rx="2" fill="{C["border"]}"/>')
        out.append(f'<rect class="bar" style="animation-delay:{0.3 + i * 0.08:.2f}s" x="{bx:.1f}" y="{ry - 9:.1f}" '
                   f'width="{max(po * bw, 1):.1f}" height="9" rx="2" fill="{C["magenta"]}"/>')
        out.append(f'<rect x="{bx + ps * bw - 1:.1f}" y="{ry - 12:.1f}" width="2" height="15" fill="{C["blue"]}"/>')
        out.append(T(bx + bw + 10, ry, [(f"{po:>4.0%}", "magenta"), (f" {ps:>4.0%}", "blue")], anim=False))
    so, ss, sn = (sum(r[k] for r in rows) for k in (1, 2, 3))
    fy = yy + 8 + 14 * step - 2
    out.append(T(x, fy, [("ours ", "magenta"), (f"{so}/{sn} files ({so / sn:.1%})", "text"),
                         (" · SigmaHQ ", "blue"), (f"{ss}/{sn} ({ss / sn:.1%})", "text")], size=12))
    out.append(T(x, fy + LH, [("[+] ", "green"), ("50 rules vs 794 · pre-registered run", "text")], size=12))
    return out


def pane_grc(x, y):
    out = prompt(x, y, "~/grc", "grc gap --iso27001 --dpdp --risks")
    yy = y + 2 * LH + 12
    cell, gap = 26, 3
    gx = x + 24
    for li in range(5):           # likelihood rows, 5 at the top
        L = 5 - li
        out.append(T(x + 6, yy + li * (cell + gap) + 20, [(str(L), "dim")], anim=False))
        for i in range(5):
            score = L * (i + 1)
            col = "green" if score <= 4 else "yellow" if score <= 9 else "orange" if score <= 14 else "red"
            cls = ' class="hot"' if score >= 15 else ""
            out.append(f'<rect{cls} x="{gx + i * (cell + gap):.1f}" y="{yy + li * (cell + gap):.1f}" '
                       f'width="{cell}" height="{cell}" rx="3" fill="{C[col]}" fill-opacity="0.55"/>')
    by = yy + 5 * (cell + gap) + 14
    out.append(T(gx, by, [("impact →", "dim")], anim=False))
    out.append(T(x - 2, yy - 6, [("L", "dim")], anim=False))
    tx = gx + 5 * (cell + gap) + 14
    rows = [
        [("ISO   ", "blue"), ("27001:2022 · 93 ctl", "text")],
        [("SoA   ", "blue"), ("26-risk register", "text")],
        [("DPDP  ", "blue"), ("Act 2023 readiness", "text")],
        [("RBI   ", "blue"), ("CERT-In · PCI DSS", "text")],
        [("MITRE ", "blue"), ("ATT&CK · Sigma", "text")],
    ]
    for i, r in enumerate(rows):
        out.append(T(tx, yy + 14 + i * (LH + 8), r, size=12))
    out.append(T(x, by + LH + 4, [("risk = threat × vuln × impact", "yellow")], size=12))
    out.append(T(x, by + 2 * LH + 4, [("[+] ", "green"), ("governance turns process into accountability", "text")], size=12))
    return out


CERTS = [("CompTIA Security+", "in progress", "yellow"), ("CEH", "queued", "dim"),
         ("OSCP", "target", "red"), ("CISM / CRISC", "grc track", "blue")]


def pane_git(x, y, w):
    out = prompt(x, y, "~", "git log --all --oneline -5")
    yy = y + 2 * LH + 10
    n = int((w - 24) / CW)
    commits = recent_commits()
    if not commits:
        out.append(T(x, yy, [("no public commits yet", "dim")]))
    for i, c in enumerate(commits):
        out.append(T(x, yy + i * 2 * LH, [(c["sha"], "yellow"), (" " + c.get("date", ""), "dim"), (" (" + c["repo"] + ")", "cyan")]))
        out.append(T(x + 2 * CW, yy + (i * 2 + 1) * LH, [(clip(c["msg"], n - 4), "text")]))
    cy = yy + 10 * LH
    out.append(T(x, cy, [("$ ", "red"), ("cat certs.txt", "text")]))
    for i, (name, state, col) in enumerate(CERTS):
        out.append(T(x, cy + (i + 1) * LH, [("[ ] ", "dim"), (f"{name:<19}", "text"), ("# " + state, col)]))
    py = cy + 5 * LH + 2
    out.append(T(x, py, [("$ ", "red")]))
    out.append(f'<rect class="cur" x="{x + 2 * CW:.1f}" y="{py - 12:.1f}" width="{CW:.1f}" height="15" fill="{C["text"]}"/>')
    return out


def ndvi(i, j):
    """Deterministic fake NDVI field with a river through it."""
    if abs(j - (4 + 2.2 * math.sin(i * 0.33))) < 0.7:
        return -0.2
    v = 0.4 + 0.28 * math.sin(i * 0.45) + 0.22 * math.cos(j * 0.7 + i * 0.2) + 0.08 * math.sin(i * j * 0.13)
    return max(-0.1, min(0.9, v))


def ndvi_color(v):
    return "#3b6ea5" if v < 0 else "#8d6e3f" if v < 0.2 else "#c9b458" if v < 0.4 else "#7cb342" if v < 0.6 else "#2e7d32"


def pane_geo(x, y):
    out = prompt(x, y, "~/geo", "geo pass --orbit sso --product ndvi")
    # left: Earth + sun-synchronous orbit, satellite rides the ellipse (SMIL)
    cx, cy, r = x + 156, y + 2 * LH + 92, 62
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#0f2a4a" stroke="{C["blue"]}"/>')
    for rx in (20, 42):
        out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{r}" fill="none" stroke="{C["blue"]}" stroke-opacity=".35"/>')
    for dy in (-30, 0, 30):
        hw = math.sqrt(r * r - dy * dy)
        out.append(f'<line x1="{cx - hw:.1f}" y1="{cy + dy}" x2="{cx + hw:.1f}" y2="{cy + dy}" stroke="{C["blue"]}" stroke-opacity=".35"/>')
    orbit = f"M {cx - 125} {cy} a 125 36 0 1 0 250 0 a 125 36 0 1 0 -250 0"
    out.append(f'<g transform="rotate(-24 {cx} {cy})">'
               f'<path d="{orbit}" fill="none" stroke="{C["cyan"]}" stroke-dasharray="4 4" stroke-opacity=".7"/>'
               f'<g><rect x="-6" y="-3" width="12" height="6" fill="{C["cyan"]}"/>'
               f'<rect x="-14" y="-2" width="6" height="4" fill="{C["blue"]}"/><rect x="8" y="-2" width="6" height="4" fill="{C["blue"]}"/>'
               f'<animateMotion dur="8s" repeatCount="indefinite" path="{orbit}"/></g></g>')
    out.append(T(x, cy + r + 24, [("sun-synchronous", "cyan"), (" · 817 km · i 98.7°", "dim")], size=12))
    # middle: live geovault / geovault-infra progress (README "Status:" lines via repos.json)
    mx, my = x + 340, y + 2 * LH + 16
    live = repos()
    gv, gi = live.get("geovault", {}), live.get("geovault-infra", {})
    n = 57 - 10
    rows = [
        [("geovault  ", "blue"), (clip(gv.get("status") or "in progress", n), "yellow")],
        [("regions   ", "blue"), ("Melbourne · Bengaluru · Ahmedabad", "text")],
        [("data      ", "blue"), ((gv["places"] + " real places · " if gv.get("places") else "") + "open data", "text")],
        [("serves    ", "blue"), ("GeoServer · cloaked location sharing", "text")],
        [("infra     ", "blue"), (clip(gi.get("status") or "in progress", n), "yellow")],
        [("cloud     ", "blue"), ("terraform · AWS ap-south-1 (mumbai)", "text")],
        [("", "text")],
        [("domain    ", "blue"), ("remote sensing · GIS · geoinformatics", "text")],
        [("mission   ", "blue"), ("space tech — ", "text"), ("ISRO track", "orange")],
    ]
    for i, row in enumerate(rows):
        out.append(T(mx, my + i * LH, row))
    # right: NDVI raster, satellite scan line sweeps across it
    rx0, ry0, cell, ncol, nrow = x + 806, y + 2 * LH + 2, 15, 22, 9
    for i in range(ncol):
        for j in range(nrow):
            out.append(f'<rect x="{rx0 + i * (cell + 1)}" y="{ry0 + j * (cell + 1)}" width="{cell}" height="{cell}" '
                       f'fill="{ndvi_color(ndvi(i, j))}" fill-opacity=".85"/>')
    out.append(f'<rect class="scan" x="{rx0}" y="{ry0 - 3}" width="3" height="{nrow * (cell + 1) + 4}" fill="{C["cyan"]}"/>')
    ly = ry0 + nrow * (cell + 1) + 20
    legend = [("NDVI · 10 m/px  ", "dim")]
    for v, lab in ((-0.2, "water "), (0.1, "soil "), (0.3, "sparse "), (0.7, "dense")):
        legend += [("■ ", ndvi_color(v)), (lab, "text")]
    out.append(T(rx0, ly, legend, size=12))
    return out


# ── assemble ────────────────────────────────────────────────────────────────
def build():
    _delay[0] = 0.0
    p = 14                                     # pane padding
    bot = H - STATUS
    cols = [0, 400, 800, W]
    panes = []
    panes += pane_neofetch(p, TOP + p + 12)
    panes += pane_nmap(470 + p, TOP + p + 12)
    panes += pane_purple(cols[0] + p, MID + p + 12)
    panes += pane_grc(cols[1] + p, MID + p + 12)
    panes += pane_git(cols[2] + p, MID + p + 12, cols[3] - cols[2])
    panes += pane_geo(p, GEO + p + 12)
    end = _delay[0] + 0.3

    sep = C["border"]
    lines = [
        f'<line x1="470" y1="{TOP}" x2="470" y2="{MID}" stroke="{C["tmux"]}"/>',   # active pane = nmap
        f'<line x1="0" y1="{MID}" x2="{W}" y2="{MID}" stroke="{sep}"/>',
        f'<line x1="{cols[1]}" y1="{MID}" x2="{cols[1]}" y2="{GEO}" stroke="{sep}"/>',
        f'<line x1="{cols[2]}" y1="{MID}" x2="{cols[2]}" y2="{GEO}" stroke="{sep}"/>',
        f'<line x1="0" y1="{GEO}" x2="{W}" y2="{GEO}" stroke="{sep}"/>',
    ]
    title = [
        f'<rect width="{W}" height="{TOP}" fill="{C["bar"]}"/>',
        T(W / 2, 22, [("kairavi@kali: ~/recon", "text")], anim=False, anchor="middle"),
        T(16, 22, [("▣ ", "blue"), ("File  Actions  Edit  View  Help", "dim")], size=12, anim=False),
    ] + [f'<circle cx="{W - 20 - i * 22}" cy="17" r="6" fill="{C[k]}"/>' for i, k in enumerate(["red", "yellow", "green"])]
    status = [
        f'<rect y="{bot}" width="{W}" height="{STATUS}" fill="{C["tmux"]}"/>',
        T(10, bot + 18, [("[kairavi] 0:neofetch  1:nmap*  2:purple  3:grc  4:git  5:geo", "#0b0f17")], anim=False, weight="bold"),
        T(W - 10, bot + 18, [('"kali" · the quieter you become, the more you are able to hear', "#0b0f17")],
          anim=False, anchor="end"),
    ]

    css = f"""
text{{font-family:{FONT};}}
.l{{opacity:0;animation:in .25s ease forwards;}}
@keyframes in{{to{{opacity:1;}}}}
.cur{{animation:blink 1s steps(1) infinite;animation-delay:{end:.2f}s;opacity:0;}}
@keyframes blink{{0%{{opacity:1;}}50%{{opacity:0;}}}}
.bar{{transform-box:fill-box;transform-origin:left;animation:grow 1.2s ease-out both;}}
@keyframes grow{{from{{transform:scaleX(0);}}}}
.hot{{animation:hot 2s ease-in-out infinite alternate;}}
@keyframes hot{{to{{fill-opacity:.95;}}}}
.scan{{opacity:.8;animation:scan 5s linear infinite;}}
@keyframes scan{{from{{transform:translateX(0);}}to{{transform:translateX({22 * 16 - 3}px);}}}}
"""
    body = "\n".join(title + lines + panes + status)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="Kairavi Shah — red team, GRC and geospatial, Kali tmux terminal">\n'
            f'<style>{css}</style>\n'
            f'<rect width="{W}" height="{H}" rx="10" fill="{C["bg"]}" stroke="{C["border"]}"/>\n{body}\n</svg>\n')


if __name__ == "__main__":
    svg = build()
    assert svg.count("<text") > 60 and "kairavi㉿kali" in svg
    rows = services()
    assert len(rows) <= MAX_ROWS and all(r[2] in ("open", "filtered", "closed") for r in rows)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print("wrote", os.path.normpath(OUT), len(svg), "bytes")
