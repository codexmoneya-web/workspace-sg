# Workspace SG

Source for https://www.workspace-sg.com — Google Workspace guides for Singapore small businesses.

- `content/raw/*.html` — page bodies (identical to the published pages); `content/meta.json` — titles, dates, descriptions.
- `build.py` — builds the static site into `dist/` (same URL paths as the original Blogger site).
- `static/` — CSS and favicon.

Build: `python3 build.py` → deploy `dist/` (Cloudflare Pages: build command `python3 build.py`, output directory `dist`).
