# Witherstorm

A Witherstorm mod for Minecraft, built on NeoForge.

| | |
|---|---|
| Minecraft | 26.2 |
| NeoForge | compiled against 26.2.0.95, runs on 26.2.0.57+ |
| Java | 25 |

## Why 26.2?

Minecraft 26.3 came out on 2026-09-15 and NeoForge 26.3 only went stable on 2026-10-11. Mods
last updated around September 2026 target 26.2 (or older), so 26.2 is where they'll actually
work together. NeoForge is still shipping 26.2 builds. To move to 26.3 later, bump
`minecraft_version`, `minecraft_version_range`, `neo_version` and `neo_version_range` in
`gradle.properties`.

## Setup

You need JDK 25. With sdkman, run `sdk env install` in this folder (it reads `.sdkmanrc`).
You also need `just` (`brew install just`). Run `just` to see every task.

| Command | What it does |
|---|---|
| `just build` | Build the mod jar into `build/libs/` |
| `just dev` | Live model viewer at http://localhost:5173 |
| `just client` | Minecraft dev client with the mod |
| `just preview` | Draw the model next to a reference picture |
| `just install "<instance>"` | Build and copy into a Prism Launcher instance |

## Editing the Witherstorm model (live)

1. Run `just dev` and open http://localhost:5173.
2. Optional: run `just client` too, and spawn a Witherstorm with its spawn egg.
3. Edit `scripts/model/witherstorm.py` and save.

Within about a second, the server rebuilds the model and both the browser and the game update. No
restart needed. The model is the parts (blocks) and "waves" (sine-curve animations) defined in
that file. `scripts/model/generate.py` writes them to
`src/main/resources/assets/witherstorm/models/entity/witherstorm.json` plus the textures.

## Installing into Prism Launcher

The Prism instance must be Minecraft 26.2 with NeoForge. The install script refuses other
versions (use `--force` to override). It removes any older `witherstorm-*.jar` from the
instance's `mods` folder and copies the new one in.

## Layout

- `src/main/java/com/github/slothpaws/witherstorm/Witherstorm.java`: main mod entry point
- `WitherstormClient.java`: client-only setup (renderers, etc.)
- `Config.java`: config options (`config/witherstorm-common.toml` in game)
- `entity/WitherStormEntity.java`: the Witherstorm mob
- `client/model/`: loads the model JSON, animates it, and reloads it live in the dev client
- `registry/`: blocks, items, entities and creative tabs
- `scripts/model/`: the model source (`witherstorm.py`), generator and PNG preview
- `scripts/viewer/` + `scripts/dev_server.py`: the live browser viewer
