# Ultima I — Dungeon Mapper

Ultima I's dungeon layouts are randomly rolled per character, so hand-tracking
them on paper as you explore gets old fast. This project is two versions of the
same idea — mark up an 11×11 grid per dungeon level, ten levels per dungeon —
so you can map faster than paper and pick back up where you left off.

|  | **Offline** (this folder) | **Online** (`online/`) |
|---|---|---|
| Where it runs | Your own PC, via a tiny local server | Any browser, no install |
| Saving | Automatic — real `.u1map.json` files on disk | Manual — Export/Import a `.u1map.json` |
| Best for | Regular use on your own machine | Quick use on a machine without Python, or sharing |

## Offline version — how to use it

1. **Double-click `Start U1 Mapper.bat`.**
   A small console window opens and your browser pops up with the mapper.
2. Map your dungeon. **Everything autosaves** — no Save button to remember.
3. When you're done for the session, **close the console window** (or press
   `Ctrl+C` in it). Your maps are already written to disk.

That's it. It runs entirely on your own machine and never touches the internet.

## Online version

`online/index.html` is the same mapper as a single portable file: open it
directly in a browser (double-click it, or host it — e.g. GitHub Pages from
this folder) and it works with no install and no server. Because a browser
page can't read or write files next to itself, it keeps its working copy in
browser storage and you use **Export/Save to file** and **Import file** to
move a dungeon's `.u1map.json` in and out by hand.

## Repo layout

```
maps/                         <- repo root
├─ Start U1 Mapper.bat         <- double-click this (offline version)
├─ u1_mapper_server.py         <- the tiny local server (Python, no installs)
├─ u1-dungeon-mapper.html      <- the offline app itself
├─ online/
│  └─ index.html               <- the portable, browser-only version
├─ README.md                   <- this file
└─ Par/                        <- a "save" = one playthrough (not tracked in git —
   └─ *.u1map.json                see .gitignore; this is your personal game data)
```

- A **save** is just a subfolder of `maps/` — one per playthrough/character.
  Ultima I re-rolls its dungeons for every new character, so each playthrough
  gets its own save folder and its own maps.
- Inside a save, each **dungeon** is one `*.u1map.json` file, named after the
  dungeon. Rename a dungeon in the app and its file is renamed to match.
- Use the **Save** dropdown (top-left) to switch playthroughs, or **＋ New save**
  to start a fresh one. Your current playthrough here is **Par**.

## Using it

- **Click or drag** to paint the selected mark. Pick marks in the left column or
  with number keys `1`–`0` (and `-` for the up+down ladder).
- **Right-click** a square to restore it to the base-map template.
- **Arrow keys** move the cursor; a number key stamps the current square.
- **Level tabs** across the top switch between the 10 depths. A red dot means
  that level now differs from its blank template.
- **Level notes** and the quest/creature references live in the right column.
- **Export copy** downloads a standalone `.u1map.json` (for a backup or to share);
  **Import file** pulls one into the current save.

### What's pre-loaded

The ten levels start as the known Ultima I base skeleton — the five
north–south corridors and the pre-placed up/down ladders — so you only mark what
the RNG actually changed in *your* game (interior walls, doors, blocks, chests,
etc.). One honesty note carried over from the original build: sources disagree on
level 1's up-ladder position, so just fix it in-tool on your first descent if
yours sits elsewhere.

## FAQ / troubleshooting

- **"Server not reachable" banner / opened it wrong.** If you double-click
  `u1-dungeon-mapper.html` directly, the browser blocks it from reading the
  folder, so it drops to a browser-only backup mode. Always start it with
  `Start U1 Mapper.bat` to get real file saving.
- **"Could not find Python."** Install Python from
  <https://www.python.org/downloads/> (tick *Add to PATH* during install), then
  double-click the `.bat` again. Node is also present on this machine, but the
  launcher uses Python.
- **Where are my maps?** In the save's folder as plain JSON — e.g.
  `maps/Par/the-dungeon-of-doubt.u1map.json`. They're yours; back them up, copy
  them, or hand-edit them freely. OneDrive syncs this folder, so they're backed
  up automatically too.
- **Port / already running.** The server grabs a free port automatically and
  prints the URL in the console window. Closing that window stops the server.
