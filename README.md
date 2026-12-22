# Nemo (n333mo.com)

Upload everything in this folder to the root of the repository GitHub Pages serves.

- `index.html`  title screen, links (#play), TV wall (#tapes)
- `admin.html`  config panel (videos and links)
- `data/site.json`  what the config panel writes
- `blender/`  the TV wall scene and the forest loop (`forest.py`, then `animate.py`)

Local preview: `python3 -m http.server` in this folder, then open http://localhost:8000
(opening index.html straight from disk will not load the data).
