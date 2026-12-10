#!/usr/bin/env python3
"""Rebuild the site's docs and the Mods page's pictures from the fruity-mods repository.

    tools/sync-docs.py [path/to/fruity-mods]      (default: ~/Dev/fruity-mods-export)

docs/ is made again from scratch: one page per Markdown file in PAGES, the images those
pages show, and the sidebar. mods/img/ gets a WebP of every picture mods/index.html shows.
Needs pandoc and cwebp (brew install pandoc webp).
"""
import html
import itertools
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
GITHUB = "https://github.com/qhashofficial/fruity-mods"

# The sidebar in order: group, label, file in the repository, page in docs/. The label is also
# the tab title; a word in brackets at its end shows as a small tag in the sidebar only.
PAGES = [
    ("Guide", "Getting started", "docs/guide/getting-started.md", "index.html"),
    ("Guide", "The app", "docs/guide/app.md", "app.html"),
    ("Guide", "ARA2 Support", "docs/guide/ara.md", "ara.html"),
    ("Guide", "Radial Tools", "docs/guide/radial-tools.md", "radial-tools.html"),
    ("Guide", "Splice Browser", "docs/guide/splice.md", "splice.html"),
    ("Guide", "Sync Workflow (nightly)", "docs/guide/sync-workflow.md", "sync-workflow.html"),
    ("Guide", "Backups", "docs/guide/backups.md", "backups.html"),
    ("Guide", "Troubleshooting", "docs/guide/troubleshooting.md", "troubleshooting.html"),
    ("Guide", "FAQ", "docs/guide/faq.md", "faq.html"),
    ("Developers", "Architecture", "docs/dev/architecture.md", "architecture.html"),
    ("Developers", "Writing a mod", "docs/dev/writing-a-mod.md", "writing-a-mod.html"),
    ("Developers", "SDK", "sdk/README.md", "sdk.html"),
    ("Developers", "mod.json", "sdk/docs/manifest.md", "manifest.html"),
    ("Developers", "Anchors", "docs/dev/anchors.md", "anchors.html"),
    ("Developers", "Porting", "docs/dev/porting.md", "porting.html"),
    ("Developers", "Code style", "docs/dev/code-style.md", "code-style.html"),
    ("Developers", "Contributing", "CONTRIBUTING.md", "contributing.html"),
]
GROUPS = {"Guide": "docs/guide", "Developers": "docs/dev"}
# The Mods page names its pictures without a folder; these are the folders they come from.
PICTURES = ["docs/images", "app/docs/screenshots"]
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}

# No braces outside the fields: str.format would read them as fields.
# ?v= changes when style.css does, so Cloudflare and browsers fetch the new one with the new pages.
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Fruity Mods</title>
<meta name="color-scheme" content="dark">
<link rel="icon" href="../icon.png?v=kiwi">
<link rel="stylesheet" href="../style.css?v=2">
</head>
<body>
<a class="skip" href="#text">Skip to the text</a>
<header class="site">
  <a class="brand" href="../"><img src="../icon.png?v=kiwi" width="28" height="28" alt="">Fruity Mods</a>
  <nav aria-label="Site"><a href="../mods/">Mods</a><a href="./" aria-current="true">Docs</a><a href="https://github.com/qhashofficial/fruity-mods">GitHub</a></nav>
</header>

<div class="docs">
<details class="pages" id="pages" open>
<summary>Pages</summary>
<nav aria-label="Docs">
{sidebar}
</nav>
</details>
<script>
  // Phones get the page list folded above the text; wide screens keep it open as the sidebar.
  const pages = document.getElementById("pages"), narrow = matchMedia("(max-width: 859px)");
  pages.open = !narrow.matches;
  narrow.addEventListener("change", () => (pages.open = !narrow.matches));
</script>

<main class="doc" id="text">
{body}
<p class="source">Source: <a href="{source_url}">{source}</a></p>
</main>
</div>

<footer class="row docs-foot">
  <div>
    <p>Fruity Mods is an independent project, not affiliated with or endorsed by Image-Line. FL Studio is a trademark of Image-Line.</p>
  </div>
</footer>
</body>
</html>
"""


def main():
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else "~/Dev/fruity-mods-export").expanduser().resolve()
    for tool, package in (("pandoc", "pandoc"), ("cwebp", "webp")):
        if not shutil.which(tool):
            sys.exit(f"sync-docs: {tool} is missing (brew install {package})")

    pages = all_pages(repo)
    broken = []
    built, images = render(repo, pages, broken)
    pictures = mods_pictures(repo, broken)
    # Nothing is written while a link points at nothing, so the live site keeps working pages.
    if broken:
        sys.exit("sync-docs: nothing written, these point at nothing:\n  " + "\n  ".join(broken))

    docs = SITE / "docs"
    shutil.rmtree(docs, ignore_errors=True)  # pages and images dropped from the repository go too
    (docs / "images").mkdir(parents=True)
    for name, text in built.items():
        (docs / name).write_text(text, encoding="utf-8")
    for name, file in images.items():
        shutil.copyfile(file, docs / "images" / name)

    shots = SITE / "mods" / "img"
    shutil.rmtree(shots, ignore_errors=True)
    shots.mkdir(parents=True)
    for name, png in pictures.items():
        # Lossless keeps the small text in FL's screenshots sharp; the colour profile stays too.
        subprocess.run(["cwebp", "-quiet", "-z", "9", "-metadata", "icc", str(png), "-o", str(shots / f"{name}.webp")],
                       check=True)
    print(f"sync-docs: {len(built)} pages and {len(images)} images in docs/, {len(pictures)} pictures in mods/img/")


def all_pages(repo):
    """PAGES, plus any guide or developer page the repository gained since PAGES was written:
    it goes at the end of its group under its own heading, so a release can't leave one out."""
    known = {src for _, _, src, _ in PAGES}
    pages = list(PAGES)
    for group, folder in GROUPS.items():
        for md in sorted((repo / folder).glob("*.md")):
            src = f"{folder}/{md.name}"
            if src not in known:
                lines = md.read_text(encoding="utf-8").splitlines()
                title = next((line[2:].strip() for line in lines if line.startswith("# ")), md.stem)
                print(f"sync-docs: {src} isn't in PAGES; it goes at the end of {group}")
                pages.append((group, title, src, md.stem + ".html"))
    order = list(GROUPS)
    return sorted(pages, key=lambda page: order.index(page[0]))  # stable: PAGES' order stays


def render(repo, pages, broken):
    page_of = {src: out for _, _, src, out in pages}
    built, images = {}, {}
    for _, label, src, out in pages:
        if not (repo / src).is_file():
            broken.append(f"{src}: in PAGES but not in the repository")
            continue
        # GitHub's own flavour of Markdown, so a page reads as it does on GitHub.
        body = subprocess.run(["pandoc", "-f", "gfm", "-t", "html"], input=(repo / src).read_text(encoding="utf-8"),
                              capture_output=True, text=True, check=True).stdout

        def web(url, src=src):
            """Where a link or image of the Markdown file src points on the site."""
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|#", url):  # web addresses and links within the page stay
                return url
            path, hash_, fragment = url.partition("#")
            target = os.path.normpath(os.path.join(os.path.dirname(src), path))
            file = repo / target
            if target.startswith("..") or not file.exists():
                broken.append(f"{src}: {url}")
                return url
            if target in page_of:
                page = page_of[target]
                return ("./" if page == "index.html" else page) + hash_ + fragment
            if file.suffix.lower() in IMAGE_TYPES:
                if images.setdefault(file.name, file) != file:  # docs/images/ is one folder for all
                    broken.append(f"{src}: {url} has the same name as {images[file.name]}")
                return "images/" + file.name
            # Any other file of the repository: its page on GitHub.
            return f"{GITHUB}/{'tree' if file.is_dir() else 'blob'}/main/{target}{hash_}{fragment}"

        # Only inside real tags: in code blocks "<" is already &lt;, so examples there stay as written.
        body = re.sub(r"<(?:a|img)\s[^>]*>",
                      lambda tag: re.sub(r'\b(href|src)="([^"]*)"', lambda attr: f'{attr[1]}="{web(attr[2])}"', tag[0]),
                      body)
        built[out] = PAGE.format(title=html.escape(re.sub(r" \(.+\)$", "", label)), sidebar=sidebar(pages, out),
                                 body=body.strip(), source=src, source_url=f"{GITHUB}/blob/main/{src}")
    return built, images


def sidebar(pages, current):
    lines = []
    for group, entries in itertools.groupby(pages, key=lambda page: page[0]):
        lines.append(f"<h2>{group}</h2>\n<ul>")
        for _, label, _, out in entries:
            text = re.sub(r" \((.+)\)$", r' <span class="tag">\1</span>', html.escape(label))
            here = ' aria-current="page"' if out == current else ""
            lines.append(f'<li><a href="{"./" if out == "index.html" else out}"{here}>{text}</a></li>')
        lines.append("</ul>")
    return "\n".join(lines)


def mods_pictures(repo, broken):
    """Every img/<name>.webp that mods/index.html shows, with the <name>.png it's made from.
    The page is the one list of its pictures: add one there, then run this."""
    found = {png.stem: png for folder in PICTURES for png in sorted((repo / folder).glob("*.png"))}
    wanted = sorted(set(re.findall(r'"img/([\w-]+)\.webp"', (SITE / "mods" / "index.html").read_text(encoding="utf-8"))))
    for name in wanted:
        if name not in found:
            broken.append(f"mods/index.html: img/{name}.webp (no {name}.png in {' or '.join(PICTURES)})")
    return {name: found[name] for name in wanted if name in found}


if __name__ == "__main__":
    main()
