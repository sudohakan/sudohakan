#!/usr/bin/env python3
"""Build the profile README artwork (assets/*.svg) from the hakantopcu.dev design tokens.

Fonts (Geist, Geist Mono) and project logos are read from the site repo, a sibling
checkout at ../hakantopcu-dev; every SVG is self-contained so GitHub renders it as-is.
Run: python3 scripts/build.py
"""
from __future__ import annotations

import base64
import html
import io
import re
from pathlib import Path

from fontTools import subset
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT.parent / "hakantopcu-dev"
OUT = ROOT / "assets"
FONTS = SITE / "node_modules/@fontsource-variable"
LOGOS = SITE / "src/assets/projects"

# Same values as hakantopcu.dev src/styles (dark and light themes).
THEMES = {
    "dark": dict(bg="#05080a", surface="#0c1216", line="#22303a", text="#eaf2f5", muted="#a9b6be",
                 accent="#22d3ee", accent2="#38bdf8", accent3="#0ea5e9", glow=0.18, mark_bg="#0b0b13"),
    "light": dict(bg="#f2f0eb", surface="#fbfaf7", line="#d9d4c9", text="#17150f", muted="#565247",
                  accent="#0b6e80", accent2="#0369a1", accent3="#0e7490", glow=0.10, mark_bg="#0b0b13"),
}

UNICODES = list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + [0x11E, 0x11F, 0x130, 0x131, 0x15E, 0x15F, 0x2192, 0x2197]


def font_b64(path: Path, chars: str) -> str:
    opts = subset.Options()
    opts.flavor = "woff"
    opts.layout_features = ["*"]
    font = subset.load_font(str(path), opts)
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=sorted({ord(c) for c in chars} & set(UNICODES)))
    sub.subset(font)
    buf = io.BytesIO()
    subset.save_font(font, buf, opts)
    return base64.b64encode(buf.getvalue()).decode()


SANS_FILE = FONTS / "geist/files/geist-latin-wght-normal.woff2"
MONO_FILE = FONTS / "geist-mono/files/geist-mono-latin-wght-normal.woff2"


def logo_b64(name: str) -> str:
    im = Image.open(LOGOS / name).convert("RGBA").resize((128, 128), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def wrap(text: str, size: float, width: float, max_lines: int) -> list[str]:
    # shortcut: average glyph width estimate for Geist, upgrade to real metrics if lines overflow
    limit = int(width / (size * 0.48))
    lines, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + 1 > limit and cur:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,:;") + "…"
    return lines


def style(t: dict, chars: str, extra: str = "") -> str:
    # Each file embeds only the glyphs its own text uses.
    sans, mono = font_b64(SANS_FILE, chars), font_b64(MONO_FILE, chars)
    return f"""<style>
@font-face{{font-family:G;src:url(data:font/woff;base64,{sans}) format('woff');font-weight:100 900}}
@font-face{{font-family:GM;src:url(data:font/woff;base64,{mono}) format('woff');font-weight:100 900}}
.s{{font-family:G,system-ui,-apple-system,'Segoe UI',sans-serif}}
.m{{font-family:GM,ui-monospace,'SFMono-Regular',Consolas,monospace}}
.tx{{fill:{t['text']}}} .mu{{fill:{t['muted']}}} .ac{{fill:{t['accent']}}}
.in{{opacity:0;animation:up .9s cubic-bezier(.2,.7,.2,1) forwards}}
@keyframes up{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
@keyframes drift{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(-40px,18px)}}}}
.drift{{animation:drift 14s ease-in-out infinite}}
{extra}
@media (prefers-reduced-motion:reduce){{.in,.drift{{animation:none;opacity:1}}}}
</style>"""


def defs(t: dict, w: int, h: int) -> str:
    return f"""<defs>
<linearGradient id="grad" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{t['accent']}"/><stop offset=".5" stop-color="{t['accent3']}"/><stop offset="1" stop-color="{t['accent2']}"/></linearGradient>
<radialGradient id="ga"><stop offset="0" stop-color="{t['accent']}" stop-opacity="{t['glow']}"/><stop offset="1" stop-color="{t['accent']}" stop-opacity="0"/></radialGradient>
<radialGradient id="gb"><stop offset="0" stop-color="{t['accent2']}" stop-opacity="{t['glow']}"/><stop offset="1" stop-color="{t['accent2']}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{t['muted']}" fill-opacity=".14"/></pattern>
<clipPath id="frame"><rect width="{w}" height="{h}" rx="24"/></clipPath>
</defs>"""


def mark(t: dict, x: float, y: float, size: float) -> str:
    k = size / 64
    return f"""<g transform="translate({x} {y}) scale({k})"><rect width="64" height="64" rx="16" fill="{t['mark_bg']}"/>
<rect x="1" y="1" width="62" height="62" rx="15" fill="none" stroke="#22d3ee" stroke-opacity=".45" stroke-width="2"/>
<g fill="#fff"><rect x="13" y="16" width="7" height="32" rx="2"/><rect x="33" y="16" width="7" height="32" rx="2"/><rect x="13" y="28.5" width="27" height="7" rx="2"/></g>
<rect x="44" y="41" width="9" height="7" rx="1.5" fill="#22d3ee"/></g>"""


def svg(w: int, h: int, body: str, t: dict, label: str, extra_css: str = "") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">'
            f"<title>{esc(label)}</title>{style(t, html.unescape(re.sub(r'<[^>]+>', '', body)) + label, extra_css)}{defs(t, w, h)}{body}</svg>")


def backdrop(t: dict, w: int, h: int, glow_a=(0.5, 0.4), glow_b=(0.78, 0.78)) -> str:
    ax, ay = glow_a[0] * w, glow_a[1] * h
    bx, by = glow_b[0] * w, glow_b[1] * h
    return f"""<g clip-path="url(#frame)"><rect width="{w}" height="{h}" fill="{t['bg']}"/>
<rect width="{w}" height="{h}" fill="url(#dots)"/>
<g class="drift"><ellipse cx="{ax}" cy="{ay}" rx="{w*0.42}" ry="{h*0.75}" fill="url(#ga)"/></g>
<ellipse cx="{bx}" cy="{by}" rx="{w*0.32}" ry="{h*0.6}" fill="url(#gb)"/></g>
<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="23.5" fill="none" stroke="{t['line']}"/>"""


def hero(t: dict) -> str:
    w, h = 1200, 480
    chips = ["Founder of Universoft", "Software developer", "AI agents & MCP", "Game developer"]
    gap, pad, size = 14, 22, 17
    widths = [len(c) * size * 0.6 + pad * 2 for c in chips]
    x = (w - sum(widths) - gap * (len(chips) - 1)) / 2
    chip_svg = ""
    for c, cw in zip(chips, widths):
        chip_svg += (f'<rect x="{x:.1f}" y="392" width="{cw:.1f}" height="42" rx="21" fill="{t["surface"]}" fill-opacity=".85" stroke="{t["line"]}"/>'
                     f'<text x="{x + cw/2:.1f}" y="419" text-anchor="middle" class="m mu" font-size="{size}">{esc(c)}</text>')
        x += cw + gap
    tagline = wrap("For more than ten years I have kept the software behind companies’ daily work running smoothly. "
                   "At Universoft, the company I founded, I build software products, AI solutions and games.", 21, 820, 3)
    tag_svg = "".join(f'<tspan x="600" dy="{0 if i == 0 else 32}">{esc(l)}</tspan>' for i, l in enumerate(tagline))
    body = f"""{backdrop(t, w, h)}
<g class="in" style="animation-delay:.05s">{mark(t, 568, 44, 64)}</g>
<text x="600" y="146" text-anchor="middle" class="m ac in" style="animation-delay:.15s" font-size="16" letter-spacing="4">HAKAN TOPÇU</text>
<text x="600" y="226" text-anchor="middle" class="s tx in" style="animation-delay:.25s" font-size="74" font-weight="650" letter-spacing="-2.5">Need a <tspan fill="url(#grad)">solution?</tspan></text>
<text x="600" y="282" text-anchor="middle" class="s mu in" style="animation-delay:.35s" font-size="21">{tag_svg}</text>
<g class="in" style="animation-delay:.5s">{chip_svg}</g>"""
    return svg(w, h, body, t, "Hakan Topçu: Need a solution?")


def section(t: dict, eyebrow: str, title: str) -> str:
    w, h = 1200, 120
    body = f"""<text x="600" y="44" text-anchor="middle" class="m ac" font-size="15" letter-spacing="4">{esc(eyebrow.upper())}</text>
<text x="600" y="92" text-anchor="middle" class="s tx" font-size="38" font-weight="650" letter-spacing="-1">{esc(title)}</text>
<rect x="570" y="108" width="60" height="3" rx="1.5" fill="url(#grad)"/>"""
    return svg(w, h, body, t, f"{eyebrow}: {title}")


def card(t: dict, p: dict) -> str:
    w, h = 600, 340
    lines = wrap(p["summary"], 24, 536, 3)
    summary = "".join(f'<tspan x="32" dy="{0 if i == 0 else 35}">{esc(l)}</tspan>' for i, l in enumerate(lines))
    body = f"""<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="23.5" fill="{t['surface']}" stroke="{t['line']}"/>
<g clip-path="url(#frame)"><ellipse cx="{w}" cy="0" rx="300" ry="200" fill="url(#ga)"/><rect width="{w}" height="3" fill="url(#grad)"/></g>
<clipPath id="lg"><rect x="32" y="32" width="64" height="64" rx="16"/></clipPath>
<image href="data:image/png;base64,{p['logo']}" x="32" y="32" width="64" height="64" clip-path="url(#lg)"/>
<text x="116" y="60" class="s tx" font-size="31" font-weight="650" letter-spacing="-.5">{esc(p['name'])}</text>
<text x="116" y="90" class="m ac" font-size="16" letter-spacing="2.5">{esc(p['kind'].upper())}</text>
<text x="32" y="156" class="s mu" font-size="24">{summary}</text>
<line x1="32" x2="{w-32}" y1="284" y2="284" stroke="{t['line']}"/>
<text x="32" y="316" class="m mu" font-size="17">{esc(p['link'])}</text>
<text x="{w-32}" y="315" text-anchor="end" class="s ac" font-size="24" font-weight="600">↗</text>"""
    return svg(w, h, body, t, f"{p['name']}: {p['summary']}")


def stack(t: dict, groups: list[tuple[str, list[str]]]) -> str:
    w, h = 1200, 400
    cw, ch, gap = 370, 176, 40
    body = ""
    for i, (name, items) in enumerate(groups):
        x = (i % 3) * (cw + gap) + 5
        y = (i // 3) * (ch + 36) + 6
        body += (f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="20" fill="{t["surface"]}" stroke="{t["line"]}"/>'
                 f'<text x="{x+24}" y="{y+40}" class="m ac" font-size="14" letter-spacing="2.5">{esc(name.upper())}</text>')
        cx, cy = x + 24, y + 62
        for it in items:
            iw = len(it) * 16 * 0.56 + 28
            if cx + iw > x + cw - 20:
                cx, cy = x + 24, cy + 46
            body += (f'<rect x="{cx:.1f}" y="{cy}" width="{iw:.1f}" height="34" rx="17" fill="{t["bg"]}" stroke="{t["line"]}"/>'
                     f'<text x="{cx + iw/2:.1f}" y="{cy+22}" text-anchor="middle" class="s tx" font-size="16">{esc(it)}</text>')
            cx += iw + 10
    return svg(w, h, body, t, "Stack: " + "; ".join(f"{n}: {', '.join(i)}" for n, i in groups))


def cta(t: dict) -> str:
    w, h = 1200, 260
    body = f"""{backdrop(t, w, h, (0.3, 0.3), (0.75, 0.8))}
<text x="600" y="104" text-anchor="middle" class="s tx" font-size="52" font-weight="650" letter-spacing="-1.5">Let’s build <tspan fill="url(#grad)">it together.</tspan></text>
<text x="600" y="152" text-anchor="middle" class="s mu" font-size="21">Software, AI agents and integrations for businesses of every size.</text>
<rect x="470" y="184" width="260" height="48" rx="24" fill="url(#grad)"/>
<text x="600" y="214" text-anchor="middle" class="s" fill="{t['bg']}" font-size="18" font-weight="600">hakantopcu.dev →</text>"""
    return svg(w, h, body, t, "Let’s build it together: hakantopcu.dev")


PRODUCTS = [
    ("Cobidesk", "cobidesk-mark.png", "Product", "cobidesk.com",
     "A support and CRM product that brings customer relationship management and AI together."),
    ("Evolia", "evolia-icon.png", "Game", "evolia.universoftgames.com",
     "A turn-based card game where nine factions face off, against another player or the AI."),
    ("Cogito", "cogito-icon.png", "Game", "cogito.universoftgames.com",
     "A god-themed game set in a world that starts with one person, where you guide your believers and answer their prayers."),
]
OPEN_SOURCE = [
    ("HakanMCP", "hakanmcp.png", "HakanMCP",
     "A tool server for Claude Code: browser automation, HTTP, SQL and MongoDB, system information and MCP servers on demand."),
    ("Cheat Engine MCP Bridge", "cheatengine-mcp-bridge.png", "CheatEngine-MCP-Bridge",
     "A bridge that connects Cheat Engine to AI agents over the Model Context Protocol: memory reads and writes, pattern scans and more."),
    ("Claude Peers MCP", "claude-peers-mcp.png", "claude-peers-mcp",
     "An MCP server that lets Claude Code sessions find and message each other, with pinned peer ids, a file inbox and a hardened broker."),
    ("Claude Remote Bot", "claude-remote-bot.png", "Claude-Remote-Bot",
     "Remote access to Claude Code over Telegram: invite-based multi-user access, roles, cost limits and SSH tunnel management."),
    ("GTasks MCP", "gtasks-mcp.png", "GTasks-MCP",
     "An MCP server for Google Tasks: subtasks, batch operations and task list management."),
    ("Infoset MCP", "infoset-mcp.png", "Infoset-MCP",
     "An MCP server that gives AI assistants direct access to Infoset support tickets, contacts and companies."),
    ("Universoft Authenticator", "universoft-authenticator.png", "Universoft-Authenticator",
     "An Android two-factor authenticator that never goes online: no network permission, Keystore-sealed vault, biometric lock."),
    ("Türkçe Q Klavye", "trklavye.png", "trklavye",
     "A Turkish Q keyboard for Android TV boxes that have no keyboard layout setting."),
    ("TV Ekran", "tvekran.png", "tvekran",
     "Shows an Android TV box's screen on the local network without a consent prompt."),
]
STACK = [
    ("Backend", ["C#", ".NET", "ASP.NET Core", "EF Core", "Node.js"]),
    ("Web", ["React", "Next.js", "TypeScript", "Supabase", "Vercel"]),
    ("Data", ["SQL Server", "PostgreSQL", "Python"]),
    ("AI", ["LLM agents", "MCP servers", "Local models"]),
    ("Games", ["Godot (C#)", ".NET game server"]),
    ("Operations", ["Docker", "Linux", "IIS", "Azure DevOps", "Git"]),
]


def slug(name: str) -> str:
    return name.lower().replace(" ", "-").replace("ü", "u").replace("ç", "c")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    cards = [dict(name=n, logo=logo_b64(f), kind=k, link=l, summary=s) for n, f, k, l, s in PRODUCTS]
    cards += [dict(name=n, logo=logo_b64(f), kind="Open source", link=f"github.com/sudohakan/{r}", summary=s)
              for n, f, r, s in OPEN_SOURCE]
    for mode, t in THEMES.items():
        files = {
            "hero": hero(t),
            "section-products": section(t, "Products", "What I build at Universoft"),
            "section-open-source": section(t, "Open source", "Tools I share"),
            "section-stack": section(t, "Stack", "What I work with"),
            "stack": stack(t, STACK),
            "cta": cta(t),
        }
        files.update({f"card-{slug(c['name'])}": card(t, c) for c in cards})
        for name, content in files.items():
            (OUT / f"{name}-{mode}.svg").write_text(content, encoding="utf-8")
    print(f"{len(list(OUT.glob('*.svg')))} svg -> {OUT}")


if __name__ == "__main__":
    main()
