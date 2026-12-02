# Witherstorm mod — notes for Claude

## Who you are working with

The person typing is learning to program. Write in simple, clear technical English:
- Short sentences. One idea at a time.
- Use the real technical words, but explain a new word the first time you use it.
- Say what you did and why, not just what changed.

## Commit and push often

- Commit and push after every working step: a new feature, a fix, or a tool that works.
- Don't wait until a big task is done. Small commits mean we never lose work.
- Push to `origin main` right after each commit.
- Commit messages: a short first line that says what changed, then a blank line and a few
  plain-English lines about why.

## Project facts

- Minecraft 26.2, NeoForge (compile 26.2.0.95, works on 26.2.0.57+), Java 25.
- Java 25 lives in sdkman (`.sdkmanrc`). The system default Java is 27-ea, which Gradle can't use.
  Use `JAVA_HOME=~/.sdkman/candidates/java/25.0.5.1+2-tem` when running Gradle.
- Package: `com.github.slothpaws.witherstorm`. Mod id: `witherstorm`.
- Model source of truth: `scripts/model/witherstorm.py`. `scripts/model/generate.py` turns it into
  the model JSON and textures in `src/main/resources/assets/witherstorm/`.
- `scripts/model/preview.py` renders the model to PNGs in `build/preview/` so you can check it
  against the reference images in `.scratch/` (`img_2.png` is the best one). Show renders to the
  user with `open <file>`.
- `scripts/install-prism.sh "<instance>"` builds and installs into a Prism Launcher instance.
- Tasks are run with `just` (see `justfile`). `just dev` = live browser viewer on :5173.
- Model workflow: edit `scripts/model/witherstorm.py` -> the dev server regenerates -> browser and
  dev client (`just client`) update live. Never edit the generated JSON/PNGs by hand.
- Animations are "waves" (see `animations()` in witherstorm.py). The same rule is implemented in
  three places, which must stay in sync: `AnimatedModel.java`, `scripts/viewer/viewer.js`, and
  `posed()` in witherstorm.py. Render scale (2.0) is in `WitherStormRenderer.java` and viewer.js.
