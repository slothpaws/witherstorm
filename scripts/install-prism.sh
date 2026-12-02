#!/usr/bin/env bash
# Build the mod and install (or update) it into a Prism Launcher instance.
#
# Usage: scripts/install-prism.sh "<instance name>" [--no-build] [--force]
#   --no-build  install the jar already in build/libs instead of rebuilding
#   --force     skip the Minecraft/NeoForge version check
#
# Set PRISM_DIR if Prism keeps its data somewhere non-standard.
set -euo pipefail

usage() { sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

INSTANCE="" BUILD=1 FORCE=0
for arg in "$@"; do
  case "$arg" in
    --no-build) BUILD=0 ;;
    --force) FORCE=1 ;;
    -h|--help) usage ;;
    *) [[ -z "$INSTANCE" ]] && INSTANCE="$arg" || usage ;;
  esac
done

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
prop() { grep -E "^$1=" "$ROOT/gradle.properties" | cut -d= -f2-; }
MOD_ID="$(prop mod_id)"
MC_VERSION="$(prop minecraft_version)"

# --- Find Prism's data directory -------------------------------------------
if [[ -z "${PRISM_DIR:-}" ]]; then
  for d in \
    "$HOME/Library/Application Support/PrismLauncher" \
    "${XDG_DATA_HOME:-$HOME/.local/share}/PrismLauncher" \
    "$HOME/.var/app/org.prismlauncher.PrismLauncher/data/PrismLauncher"; do
    [[ -d "$d/instances" ]] && PRISM_DIR="$d" && break
  done
fi
[[ -n "${PRISM_DIR:-}" && -d "$PRISM_DIR/instances" ]] || { echo "Couldn't find Prism Launcher's data folder. Set PRISM_DIR." >&2; exit 1; }

list_instances() {
  echo "Available instances:" >&2
  for d in "$PRISM_DIR"/instances/*/; do
    [[ -f "$d/mmc-pack.json" ]] && echo "  $(basename "$d")" >&2
  done
}

[[ -n "$INSTANCE" ]] || { usage_line="Usage: $0 \"<instance name>\" [--no-build] [--force]"; echo "$usage_line" >&2; list_instances; exit 1; }

INST_DIR="$PRISM_DIR/instances/$INSTANCE"
[[ -f "$INST_DIR/mmc-pack.json" ]] || { echo "No Prism instance named \"$INSTANCE\"." >&2; list_instances; exit 1; }

# --- Check the instance is Minecraft $MC_VERSION with NeoForge -------------
read -r INST_MC INST_NEO < <(python3 -I - "$INST_DIR/mmc-pack.json" <<'EOF'
import json, sys
comps = {c.get("uid"): c.get("version", "") for c in json.load(open(sys.argv[1])).get("components", [])}
print(comps.get("net.minecraft", "?"), comps.get("net.neoforged", "none"))
EOF
)
if [[ "$INST_MC" != "$MC_VERSION" || "$INST_NEO" == "none" ]]; then
  echo "\"$INSTANCE\" is Minecraft $INST_MC with NeoForge: $INST_NEO." >&2
  echo "This mod needs Minecraft $MC_VERSION with NeoForge $(prop neo_version_range)." >&2
  if [[ $FORCE -eq 0 ]]; then echo "Use --force to install anyway." >&2; exit 1; fi
fi

# --- Build ------------------------------------------------------------------
if [[ $BUILD -eq 1 ]]; then
  # Gradle needs JDK 25. Use the sdkman one from .sdkmanrc if JAVA_HOME isn't already 25.
  if ! "${JAVA_HOME:-/nonexistent}/bin/java" -version 2>&1 | grep -q 'version "25'; then
    SDK_JAVA="$HOME/.sdkman/candidates/java/$(grep '^java=' "$ROOT/.sdkmanrc" 2>/dev/null | cut -d= -f2)"
    if [[ -x "$SDK_JAVA/bin/java" ]]; then export JAVA_HOME="$SDK_JAVA"; fi
  fi
  echo "Building with JAVA_HOME=${JAVA_HOME:-<system>}..."
  (cd "$ROOT" && ./gradlew build --console=plain -q)
fi

JAR="$(ls -t "$ROOT"/build/libs/"$MOD_ID"-*.jar 2>/dev/null | grep -v -- '-sources\|-javadoc' | head -1 || true)"
[[ -n "$JAR" ]] || { echo "No jar found in build/libs. Run without --no-build." >&2; exit 1; }

# --- Install ----------------------------------------------------------------
GAME_DIR="$INST_DIR/minecraft"
[[ -d "$GAME_DIR" ]] || GAME_DIR="$INST_DIR/.minecraft"
MODS_DIR="$GAME_DIR/mods"
mkdir -p "$MODS_DIR"

# Remove older versions of this mod so only one copy is loaded.
find "$MODS_DIR" -maxdepth 1 -name "$MOD_ID-*.jar" ! -name "$(basename "$JAR")" -print -delete | sed 's/^/Removed old: /'
cp "$JAR" "$MODS_DIR/"
echo "Installed $(basename "$JAR") into \"$INSTANCE\"."
if pgrep -fq "$INST_DIR"; then
  echo "Note: that instance looks like it's running. Restart it to pick up the new version."
fi
