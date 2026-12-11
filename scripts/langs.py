"""Render a hologram-style 'languages' card from your public repos.
Usage: GITHUB_TOKEN=... python scripts/langs.py <user> <out.svg>"""
import json, os, sys, urllib.request
from xml.sax.saxutils import escape

USER, OUT = sys.argv[1], sys.argv[2]
SKIP = {"HTML", "CSS", "Jupyter Notebook"} if os.getenv("SKIP_MARKUP") else set()
MI, CY, AM, BG, LINE, MU, TX = "#7CF5C4", "#5FE3FF", "#F5B84B", "#0B0F0E", "#1C2623", "#6B7A74", "#C9D4CF"
PALETTE = [MI, CY, AM, "#B48CFF", "#FF7AA8", "#5B8DEF", "#E8FFF6", MU]

def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    tok = os.getenv("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req) as r:
        return json.load(r)

def collect():
    if os.getenv("LANGS_JSON"):
        return json.loads(os.environ["LANGS_JSON"])
    totals, page = {}, 1
    while True:
        repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")
        if not repos:
            break
        for repo in repos:
            if repo["fork"]:
                continue
            for lang, n in get(repo["languages_url"]).items():
                if lang not in SKIP:
                    totals[lang] = totals.get(lang, 0) + n
        page += 1
    return totals

def render(totals):
    items = sorted(totals.items(), key=lambda kv: -kv[1])
    top, rest = items[:7], sum(n for _, n in items[7:])
    if rest:
        top.append(("Other", rest))
    total = sum(n for _, n in top) or 1
    W, H = 780, 150 + 28 * ((len(top) + 1) // 2)
    F = "font-family=\"'Geist Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace\""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" {F}>',
         f'<defs><filter id="g" x="-20%" y="-200%" width="140%" height="500%"><feGaussianBlur stdDeviation="3" result="b"/>'
         f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
         f'<pattern id="s" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1.2" fill="#000" fill-opacity=".35"/></pattern></defs>',
         f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="{BG}" stroke="{LINE}" stroke-width="1.5"/>',
         f'<text x="40" y="48" font-size="13" letter-spacing="3" fill="{MI}">LANGUAGES</text>',
         f'<text x="{W-40}" y="48" font-size="12" letter-spacing="1.5" text-anchor="end" fill="{MU}">{len(items)} detected · public repos</text>']
    x, bw = 40.0, W - 80
    o.append(f'<g filter="url(#g)">')
    for i, (lang, n) in enumerate(top):
        w = bw * n / total
        c = PALETTE[i % len(PALETTE)]
        o.append(f'<rect x="{x:.1f}" y="70" width="0" height="10" fill="{c}">'
                 f'<animate attributeName="width" from="0" to="{max(w-2,1):.1f}" begin="{0.2+i*0.15:.2f}s" dur="0.6s" fill="freeze"/></rect>')
        x += w
    o.append('</g>')
    for i, (lang, n) in enumerate(top):
        col, row = i % 2, i // 2
        lx, ly = 40 + col * 360, 118 + row * 28
        c = PALETTE[i % len(PALETTE)]
        o.append(f'<g opacity="0"><set attributeName="opacity" to="1" begin="{0.4+i*0.12:.2f}s" fill="freeze"/>'
                 f'<circle cx="{lx+5}" cy="{ly-4}" r="4.5" fill="{c}"/>'
                 f'<text x="{lx+20}" y="{ly}" font-size="14" fill="{TX}">{escape(lang)}</text>'
                 f'<text x="{lx+330}" y="{ly}" font-size="14" text-anchor="end" fill="{MU}">{100*n/total:.1f}%</text></g>')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#s)" rx="10"/>')
    o.append(f'<rect x="0" y="-30" width="{W}" height="30" fill="{MI}" fill-opacity=".05"><animate attributeName="y" values="-30;{H}" dur="4s" repeatCount="indefinite"/></rect>')
    o.append('</svg>')
    return "\n".join(o)

os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
open(OUT, "w").write(render(collect()))
print("wrote", OUT)
