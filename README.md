# fruitymods.com

The Fruity Mods website. GitHub Pages serves it from `main`; the domain is in `CNAME`, behind Cloudflare.

- `index.html`: the home page. `style.css` styles every page.
- `mods/index.html`: the Mods page, written by hand. Its pictures in `mods/img/` come from the repository.
- `docs/`: the docs, made from the repository's Markdown. Don't edit it by hand; the next sync overwrites it.
- `install`: the script behind `curl -fsSL https://fruitymods.com/install | bash`.
- `cloudflare/install-counter.js`: the Cloudflare Worker that counts installs.

## Refresh the docs after a release

```
tools/sync-docs.py ~/Dev/fruity-mods-export
```

The path is the fruity-mods repository (that one is the default). The script rebuilds `docs/` from `docs/guide/`,
`docs/dev/`, `CONTRIBUTING.md`, `sdk/README.md` and `sdk/docs/manifest.md`, copies the images they show, and makes the
Mods page's pictures again as WebP. Links between docs become links between pages; links to other files of the
repository go to GitHub. If a link or picture points at nothing, it says which and writes nothing. It needs pandoc and
cwebp (`brew install pandoc webp`).

The sidebar's order and names are the `PAGES` list at the top of the script. A new page in `docs/guide/` or `docs/dev/`
appears at the end of its group until it's added there. A new picture on the Mods page: add the `<img>` with
`img/<name>.webp`, where `<name>.png` is in the repository's `docs/images/` or `app/docs/screenshots/`, and run the
script.

Look at it locally with `python3 -m http.server 8765` in this folder and http://127.0.0.1:8765/, then commit and push.
