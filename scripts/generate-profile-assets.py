import collections
import html
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "Guilherme-Moura-Silva")
token = os.environ.get("GITHUB_TOKEN")
headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-language-chart"}
if token:
    headers["Authorization"] = "Bearer " + token

def fetch(path):
    request = Request("https://api.github.com" + path, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)

# Use GitHub's language statistics when available. New repositories may
# need time for GitHub to calculate them, so count source files as a fallback.
extensions = {
    ".java": "Java", ".js": "JavaScript", ".jsx": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".html": "HTML",
    ".htm": "HTML", ".css": "CSS", ".py": "Python",
    ".c": "C", ".cpp": "C++", ".cs": "C#", ".php": "PHP",
    ".rb": "Ruby", ".go": "Go", ".rs": "Rust", ".kt": "Kotlin",
    ".swift": "Swift", ".vue": "Vue", ".dart": "Dart",
}
excluded_dirs = {".github", "node_modules", "vendor", "dist", "build", ".git"}
def source_languages(repo):
    branch = repo.get("default_branch") or "main"
    tree = fetch("/repos/" + repo["full_name"] + "/git/trees/" + branch + "?recursive=1")
    result = collections.Counter()
    for entry in tree.get("tree", []):
        path = Path(entry["path"])
        if entry.get("type") != "blob" or excluded_dirs.intersection(path.parts):
            continue
        language = extensions.get(path.suffix.lower())
        if language and entry.get("size", 0) > 0:
            result[language] += entry["size"]
    return result

counts = collections.Counter()
page = 1
while True:
    repos = fetch(f"/users/{owner}/repos?type=owner&per_page=100&page={page}")
    for repo in repos:
        if not repo["fork"] and not repo["private"] and repo["name"].lower() != owner.lower():
            languages = fetch("/repos/" + repo["full_name"] + "/languages")
            counts.update(languages or source_languages(repo))
    if len(repos) < 100:
        break
    page += 1
print("Detected languages:", dict(counts))

items = counts.most_common()
total = sum(counts.values())
if len(items) > 6:
    items = items[:6] + [("Outras", sum(v for _, v in items[6:]))]
colors = ["#eeeeee", "#c7c7c7", "#a7a7a7", "#888888", "#707070", "#595959", "#444444"]
rows = (len(items) + 1) // 2
height = 78 + max(rows, 1) * 24
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="540" height="{height}" viewBox="0 0 540 {height}" role="img" aria-label="Most used languages">',
         '<g font-family="Segoe UI,Arial,sans-serif" font-size="13" fill="#e5e5e5">',
         '<text x="270" y="23" text-anchor="middle" font-size="15">Most used languages</text>',
         '<defs><clipPath id="bar"><rect x="22" y="35" width="496" height="9" rx="4.5"/></clipPath></defs>',
         '<rect x="22" y="35" width="496" height="9" rx="4.5" fill="#444444"/>']
x = 22.0
for i, (name, size) in enumerate(items):
    width = 496 * size / total
    parts.append(f'<rect x="{x:.2f}" y="35" width="{width:.2f}" height="9" fill="{colors[i]}" clip-path="url(#bar)"/>')
    x += width
    col, row = i % 2, i // 2
    left = 28 + col * 254
    y = 66 + row * 24
    parts.append(f'<circle cx="{left}" cy="{y-4}" r="4" fill="{colors[i]}"/><text x="{left+12}" y="{y}">{html.escape(name)}</text><text x="{left+222}" y="{y}" text-anchor="end" fill="#aaaaaa">{size/total*100:.1f}%</text>')
if not items:
    parts.append('<text x="270" y="67" text-anchor="middle" fill="#aaaaaa">Nenhuma linguagem detectada nos repositórios públicos.</text>')
parts.append('</g></svg>')
Path("most-used-languages.svg").write_text("\n".join(parts), encoding="utf-8")

icons = {
    "graduation": ("#e5e5e5", '<path d="M2 9l10-5 10 5-10 5Z"/><path d="M6 11v5c0 1.5 2.7 3 6 3s6-1.5 6-3v-5"/><path d="M22 9v5"/>'),
    "briefcase": ("#b0b0b0", '<rect x="3" y="8" width="18" height="12" rx="2"/><path d="M9 8V6a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2"/><path d="M3 13h18"/>'),
    "leaf": ("#c7c7c7", '<path d="M6 18C4 12 8 5 18 4c1 8-4 13-12 14Z"/><path d="M7 17c3-3 5-6 9-11"/>'),
}
folder = Path("assets/icons")
folder.mkdir(parents=True, exist_ok=True)
for name, (color, shapes) in icons.items():
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{shapes}</svg>'
    (folder / (name + ".svg")).write_text(svg, encoding="utf-8")
