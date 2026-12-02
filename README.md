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

```sh
./gradlew build        # jar goes to build/libs/
./gradlew runClient    # launch a dev client
```

## Installing into Prism Launcher

```sh
scripts/install-prism.sh "My Instance"
```

This builds the mod, removes any older `witherstorm-*.jar` from that instance's `mods` folder, and
copies the new one in. Run it again whenever you want to update the mod. It refuses to install into an instance
that isn't Minecraft 26.2 with NeoForge (use `--force` to override). Use `--no-build` to skip
the build step. Run it with no arguments to list your instances.

## Layout

- `src/main/java/com/github/slothpaws/witherstorm/Witherstorm.java`: main mod entry point
- `WitherstormClient.java`: client-only setup (renderers, etc.)
- `Config.java`: config options (`config/witherstorm-common.toml` in game)
- `registry/`: blocks, items and creative tabs
