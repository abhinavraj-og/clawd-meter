# Clawd Meter 🦀

A custom **Claude Code mascot (Clawd)** picture pet pack for **AntiGem** and **dsh-Go** (schema 1), crafted by **Abhinav Raj** (`@abhinavraj-og`).

![Clawd Meter Preview](pets/clawd-meter/preview.png)

## Features
- **Minimal Pixel Progress HUD**: Crisp `3×5` pixel typography inside a borderless translucent pill with a sleek `1px` progress line, counting through every percentage from **`0% -100%`** to **`100% -0%`**.
- **White Laptop Edition**: Recolored crisp white laptop (`#f8f9fc`) with a subtle silver base across `thinking`, `laptop_in`, `working`, and `working_fast`.
- **Full 27-Animation Suite (`769` frames)**:
  - **States**: `idle`, `thinking` (`0%–100%` laptop), `laptop_in` (`0%–11%` intro), `working` (`0%–100%` 1 chat), `working_fast` (`0%–100%` 2 chats), `race` (`0%–100%` 3+ chats kart), `juggling` (`0%–100%` cloud ride), `sweeping` (`0%–100%` compacting), `attention` (`100% -0%` done celebration), `notification` (`WAIT`), `error` (`ERR!`), `sleeping`, `waking`.
  - **Reactions & Moves**: `tapLeft`, `tapRight`, `tickle`, `drag`, `walk` (roam), `dance`, `sparkler`, `eat`, `wave`, `hop`, `spin`, `look`, `surprised`, `sad`.
- **4 Built-in Color Looks**: Classic Coral, Ocean Cyan, Midnight Neon, and Golden Amber.

> **Note**: AntiGem's pet format emits discrete agent states (`thinking`, `working`, `attention`, etc.) rather than live task completion numbers, so the `0%–100%` HUD operates as a visual stage loop.

## Install in AntiGem
1. **Download from GitHub Releases (Recommended)**: Grab `clawd-meter.zip` from the [Latest Release](https://github.com/abhinavraj-og/clawd-meter/releases/latest) (or [`dist/clawd-meter.zip`](dist/clawd-meter.zip)) and import it via **Settings → Pets → Import a pack** (or via `pet_import` in `pet_mcp`).
2. **Add as a Pet Store Source**: Add `abhinavraj-og/clawd-meter` in AntiGem's Pet Store (uses [`index.json`](index.json)).

## Repository Contents
- `dist/clawd-meter.zip` — Ready-to-import dsh-Go / AntiGem schema-1 pet pack (`53.7 KB`)
- `pets/clawd-meter/` — Unpacked `pack.json`, PNG sprite sheets, and `preview.png`
- `scripts/build_clawd_meter.py` — Pure-Python RGBA PNG pack builder script
- `index.json` — AntiGem Pet Store index (`antigem-pet-index` v1)

## Credits
- **Author / Remix**: Abhinav Raj ([@abhinavraj-og](https://github.com/abhinavraj-og))
- **Base Mascot**: Built on Clawd (`ItzSkyeYT / Clawd`) pixel-art sprites
