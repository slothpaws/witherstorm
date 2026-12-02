# Witherstorm tasks. Run `just` to see this list, or `just <name>` to run one.

# Gradle needs Java 25 (the system default is Java 27, which Gradle can't use yet).
export JAVA_HOME := env_var('HOME') / ".sdkman/candidates/java/25.0.5.1+2-tem"

# Show all recipes
default:
    @just --list

# Build the mod jar into build/libs/
build:
    ./gradlew build

# Start the live model viewer at http://localhost:5173 (updates when you save the model)
dev:
    python3 -u scripts/dev_server.py

# Start a Minecraft dev client with the mod. The Witherstorm model updates live here too.
client:
    ./gradlew runClient

# Turn scripts/model/witherstorm.py into the model JSON + textures
gen:
    python3 scripts/model/generate.py

# Draw the model to PNGs in build/preview/ next to a reference picture, and open them
preview ref=".scratch/img_2.png":
    python3 scripts/model/preview.py --ref {{ref}} --open

# Build and install into a Prism Launcher instance, e.g. `just install "Witherstorm Test"`
install instance:
    scripts/install-prism.sh "{{instance}}"

# List your Prism Launcher instances
instances:
    -@scripts/install-prism.sh

# Delete build output
clean:
    ./gradlew clean
