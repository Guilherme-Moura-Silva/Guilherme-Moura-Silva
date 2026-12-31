"""Replace the 3D chart's language legend with public project code sizes."""
import json
import math
import re
from html import escape
from pathlib import Path

svg_path = Path("profile-3d-contrib/profile-night-transparent.svg")
svg = svg_path.read_text(encoding="utf-8")
counts = json.loads(Path("language-counts.json").read_text(encoding="utf-8"))
items = sorted(((name, size) for name, size in counts.items() if size > 0),
               key=lambda item: (-item[1], item[0]))
total = sum(size for _, size in items)
colors = {
    "JavaScript": "#f1e05a", "CSS": "#663399", "HTML": "#e34c26",
    "Python": "#3572a5", "Java": "#b07219", "TypeScript": "#3178c6",
    "C": "#555555", "C++": "#f34b7d", "C#": "#178600",
    "Go": "#00add8", "Rust": "#dea584", "PHP": "#4f5d95",
}
palette = ["#8b949e", "#a8a8a8", "#7a9bba", "#b49ccf", "#82b49a"]
parts = ['<g transform="translate(40, 520)">',
         '<text x="273" y="34" fill="#b0b0b0" font-size="20">Languages by code size</text>']
circumference = 2 * math.pi * 91
offset = 0.0
columns = 1 if len(items) <= 6 else (2 if len(items) <= 18 else 3)
rows = max(1, math.ceil(len(items) / columns))
font_size = min(20, max(10, 210 // rows))
for index, (name, size) in enumerate(items):
    color = colors.get(name, palette[index % len(palette)])
    fraction = size / total
    length = fraction * circumference
    label = escape(name)
    parts.append(
        f'<circle cx="130" cy="130" r="91" fill="none" stroke="{color}" '
        f'stroke-width="52" stroke-dasharray="{length:.6f} {circumference-length:.6f}" '
        f'stroke-dashoffset="{-offset:.6f}" transform="rotate(-90 130 130)">'
        f'<title>{label} {fraction * 100:.1f}%</title></circle>'
    )
    offset += length
    col, row = divmod(index, rows)
    x = 273 + col * (420 / columns)
    y = 61 + row * min(32, 210 / rows)
    parts.append(
        f'<rect x="{x:.1f}" y="{y-10:.1f}" width="12" height="12" fill="{color}"/>'
        f'<text x="{x+18:.1f}" y="{y:.1f}" fill="#b0b0b0" font-size="{font_size}">'
        f'{label}<title>{fraction * 100:.1f}%</title></text>'
    )
if not items:
    parts.append('<circle cx="130" cy="130" r="91" fill="none" stroke="#444444" stroke-width="52"/>')
parts.append('</g>')
replacement = "".join(parts)

# Replace only the language group, preserving the calendar and contribution totals.
match = re.search(r'<g transform="translate\(40,\s*520\)">', svg)
if not match:
    raise RuntimeError("Language group not found in the 3D SVG")
tags = re.compile(r'<g(?:\s[^>]*)?>|</g>')
depth = 0
for tag in tags.finditer(svg, match.start()):
    depth += -1 if tag.group() == "</g>" else 1
    if depth == 0:
        svg_path.write_text(svg[:match.start()] + replacement + svg[tag.end():], encoding="utf-8")
        break
else:
    raise RuntimeError("Language group is incomplete")
