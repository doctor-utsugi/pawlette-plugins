#!/usr/bin/env python3
"""Draws each plugin's icon: an SVG here, rendered to plugins/<id>/icon.png (needs rsvg-convert).

    python tools/icons/make_icons.py
"""
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
PLUGINS = HERE.parent.parent / "plugins"
W = 'fill="none" stroke="#fff" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"'


def checker(x0, y0, n, cell, colour):
    return "".join(f'<rect x="{x0 + i * cell}" y="{y0 + j * cell}" width="{cell}" height="{cell}" fill="{colour}"/>'
                   for i in range(n) for j in range(n) if (i + j) % 2 == 0)


# id: (background top, background bottom, drawing on a 256 square)
ICONS = {
    "upscale-anime": ("#5b8cf5", "#3562d6", f'''
        <rect x="46" y="46" width="164" height="164" rx="22" {W} opacity=".45" stroke-dasharray="2 30"/>
        <rect x="46" y="130" width="80" height="80" rx="18" fill="#fff"/>
        <path d="M124 132 L196 60 M146 60 H196 V110" {W}/>'''),
    "line-art": ("#3d4452", "#1f242e", '''
        <rect x="46" y="38" width="164" height="180" rx="12" fill="#fff"/>
        <path d="M78 176 C86 120 112 92 140 88 C168 84 182 104 172 128 C160 154 120 150 112 124" fill="none" stroke="#1f242e" stroke-width="11" stroke-linecap="round"/>
        <path d="M92 196 H164" stroke="#1f242e" stroke-width="8" stroke-linecap="round" opacity=".35"/>
        <path d="M184 150 l9 22 22 9 -22 9 -9 22 -9 -22 -22 -9 22 -9 z" fill="#ffd96b"/>'''),
    "upscale-anime-hq": ("#7d6bf0", "#5240c4", f'''
        <path d="M52 204 V168 H84 V136 H116 V104 H128" fill="none" stroke="#fff" stroke-width="14" opacity=".55"/>
        <path d="M128 104 C150 70 174 52 206 52" {W}/>
        <circle cx="128" cy="104" r="13" fill="#fff"/>
        <path d="M178 134 l11 27 27 11 -27 11 -11 27 -11 -27 -27 -11 27 -11 z" fill="#ffd96b"/>'''),
    "clean-scans": ("#27ad9d", "#157d77", '''
        <path d="M62 38 H160 L202 80 V210 a8 8 0 0 1 -8 8 H62 a8 8 0 0 1 -8 -8 V46 a8 8 0 0 1 8 -8 z" fill="#fff"/>
        <path d="M160 38 V80 H202 z" fill="#bfe8e3"/>
        <g fill="#6f8f8c"><circle cx="76" cy="78" r="5"/><circle cx="100" cy="64" r="3"/><circle cx="92" cy="104" r="4"/><circle cx="72" cy="132" r="3"/><circle cx="106" cy="150" r="5"/><circle cx="80" cy="170" r="4"/><circle cx="102" cy="192" r="3"/><circle cx="74" cy="200" r="3"/><circle cx="116" cy="88" r="3"/></g>
        <path d="M128 38 V218" stroke="#157d77" stroke-width="6" stroke-dasharray="10 10"/>
        <path d="M144 118 H182 M144 146 H182 M144 174 H170" stroke="#157d77" stroke-width="12" stroke-linecap="round"/>'''),
    "clean-scans-gentle": ("#8f9d62", "#67763f", '''
        <rect x="46" y="46" width="164" height="164" rx="14" fill="#fbf6e9"/>
        <g fill="#c9bd9c"><circle cx="70" cy="74" r="3"/><circle cx="112" cy="66" r="3"/><circle cx="90" cy="112" r="3"/><circle cx="66" cy="152" r="3"/><circle cx="130" cy="186" r="3"/><circle cx="180" cy="170" r="3"/><circle cx="170" cy="190" r="3"/><circle cx="76" cy="188" r="3"/></g>
        <path d="M70 170 C96 120 112 196 140 150" fill="none" stroke="#5b5b5b" stroke-width="9" stroke-linecap="round"/>
        <g transform="translate(140 150) rotate(-45)"><path d="M0 0 L26 -14 V14 z" fill="#e8c49a"/><path d="M0 0 L10 -5.4 V5.4 z" fill="#444"/><rect x="26" y="-14" width="66" height="28" fill="#f2b134"/><rect x="92" y="-14" width="18" height="28" rx="4" fill="#e2738a"/></g>'''),
    "flat-colours": ("#f4f1ea", "#e2ddd2", '''
        <circle cx="128" cy="128" r="88" fill="#4a7cf0"/>
        <path d="M128 128 L128 40 A88 88 0 0 1 204 172 z" fill="#f2b134"/>
        <path d="M128 128 L204 172 A88 88 0 0 1 52 172 z" fill="#e6607a"/>
        <g fill="none" stroke="#26262c" stroke-width="11" stroke-linejoin="round" stroke-linecap="round"><circle cx="128" cy="128" r="88"/><path d="M128 40 V128 L204 172 M128 128 L52 172"/></g>'''),
    "remove-background": ("#ffffff", "#f1f2f5", checker(32, 32, 6, 32, "#c9ced8") + '''
        <path d="M128 46 C172 46 196 92 178 128 C214 142 214 206 176 206 H80 C42 206 42 142 78 128 C60 92 84 46 128 46 z" fill="#e6607a"/>
        <path d="M128 46 C172 46 196 92 178 128 C214 142 214 206 176 206 H80 C42 206 42 142 78 128 C60 92 84 46 128 46 z" fill="none" stroke="#26262c" stroke-width="9" stroke-dasharray="18 14" stroke-linecap="round"/>'''),
    "remove-background-anime": ("#2f3a5f", "#1c2340", checker(32, 32, 6, 32, "#46517a") + '''
        <path d="M128 46 C172 46 196 92 178 128 C214 142 214 206 176 206 H80 C42 206 42 142 78 128 C60 92 84 46 128 46 z" fill="#f2b134" stroke="#fff" stroke-width="9"/>
        <path d="M196 40 l10 24 24 10 -24 10 -10 24 -10 -24 -24 -10 24 -10 z" fill="#fff"/>'''),
    "brushes-ink": ("#3d3f4a", "#24262e", '''
        <path d="M48 196 C70 150 110 176 138 128 S184 90 206 58" fill="none" stroke="#fff" stroke-width="30" stroke-linecap="round"/>
        <path d="M44 210 C72 168 116 188 150 134" fill="none" stroke="#24262e" stroke-width="5"/>
        <g fill="#fff"><circle cx="188" cy="168" r="13"/><circle cx="206" cy="198" r="7"/><circle cx="162" cy="194" r="5"/><circle cx="66" cy="76" r="9"/><circle cx="90" cy="54" r="5"/></g>'''),
    "brushes-nature": ("#5aa86a", "#32743f", '''
        <path d="M70 206 C68 150 56 120 36 96 C76 108 92 150 92 206 z M112 206 C106 126 120 80 150 44 C146 100 134 140 140 206 z M164 206 C166 158 188 124 222 106 C198 142 192 168 192 206 z" fill="#fff"/>
        <path d="M28 210 H228" stroke="#fff" stroke-width="12" stroke-linecap="round"/>'''),
    "local-ai-tools": ("#2f8f9d", "#1b5f6b", '''
        <rect x="40" y="56" width="132" height="132" rx="10" fill="none" stroke="#fff" stroke-width="12" stroke-dasharray="26 18"/>
        <path d="M180 120 L194 158 L232 172 L194 186 L180 224 L166 186 L128 172 L166 158 Z" fill="#fff"/>'''),
    "ai-improve": ("#c65bb4", "#8c3a96", f'''
        <path d="M44 100 C60 62 76 128 94 94 S122 66 132 96" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" opacity=".55"/>
        <path d="M48 186 C92 130 140 214 206 146" {W}/>
        <path d="M180 40 l13 33 33 13 -33 13 -13 33 -13 -33 -33 -13 33 -13 z" fill="#ffd96b"/>'''),
    "advanced-models": ("#4a5568", "#2d3442", '''
        <path d="M44 112 L96 88 L148 112 L96 136 z" fill="#a9c4ff"/>
        <path d="M44 112 L96 136 V200 L44 176 z" fill="#5b8cf5"/>
        <path d="M148 112 L96 136 V200 L148 176 z" fill="#3a66cf"/>
        <circle cx="172" cy="88" r="42" fill="#f2b134"/><circle cx="158" cy="74" r="13" fill="#ffe3a3"/>
        <path d="M180 124 L214 196 A34 12 0 0 1 146 196 z" fill="#e6607a"/>'''),
}


def main():
    for name, (top, bottom, drawing) in ICONS.items():
        svg = HERE / f"{name}.svg"
        svg.write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient><clipPath id="c"><rect width="256" height="256" rx="56"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="256" height="256" fill="url(#g)"/>{drawing}</g>
<rect x="1.5" y="1.5" width="253" height="253" rx="54.5" fill="none" stroke="#000" stroke-opacity=".12" stroke-width="3"/>
</svg>
''')
        folder = PLUGINS / name
        if folder.is_dir():
            subprocess.run(["rsvg-convert", "-w", "256", "-h", "256", "-o", str(folder / "icon.png"), str(svg)], check=True)
    print(f"{len(ICONS)} icons")


if __name__ == "__main__":
    main()
