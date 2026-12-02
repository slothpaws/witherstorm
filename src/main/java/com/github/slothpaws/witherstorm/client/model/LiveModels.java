package com.github.slothpaws.witherstorm.client.model;

import java.io.IOException;
import java.io.InputStream;
import java.io.Reader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;

import com.github.slothpaws.witherstorm.Witherstorm;
import com.mojang.blaze3d.platform.NativeImage;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManager;

/**
 * Loads the Witherstorm model + textures, and (in the dev client) reloads them live.
 *
 * <p>Normal players: the files come from inside the mod jar, loaded at startup and on F3+T.
 *
 * <p>Developers: build.gradle sets the system property {@code witherstorm.liveAssets} to the
 * project's src/main/resources/assets/witherstorm folder. A background thread checks those files
 * four times a second. When one changes, we load it straight from disk and swap it in, so you
 * see the change in game without restarting or pressing F3+T.
 */
public final class LiveModels {
    public static final Identifier MODEL = Witherstorm.id("models/entity/witherstorm.json");
    public static final Identifier TEXTURE = Witherstorm.id("textures/entity/witherstorm.png");
    public static final Identifier GLOW_TEXTURE = Witherstorm.id("textures/entity/witherstorm_glow.png");

    private static final Path LIVE_DIR = liveDir();
    private static volatile AnimatedModelData data;

    private LiveModels() {}

    /** The newest model data, or null if it hasn't loaded yet. */
    public static AnimatedModelData witherstorm() {
        return data;
    }

    /** Runs at startup and on F3+T (registered in WitherstormClient). */
    public static void onResourceReload(ResourceManager resources) {
        if (LIVE_DIR != null) {
            // In dev, the jar/build copy may be older than the files we're editing. Use those.
            loadFromDisk();
            return;
        }
        resources.getResource(MODEL).ifPresent(resource -> {
            try (Reader reader = resource.openAsReader()) {
                data = AnimatedModelData.parse(reader);
            } catch (Exception e) {
                Witherstorm.LOGGER.error("Couldn't load {}", MODEL, e);
            }
        });
    }

    // ---- dev-only live reload ------------------------------------------------------

    private static Path liveDir() {
        String dir = System.getProperty("witherstorm.liveAssets");
        if (dir == null || !Files.isDirectory(Path.of(dir))) {
            return null;
        }
        Witherstorm.LOGGER.info("Live model reload is ON, watching {}", dir);
        return Path.of(dir);
    }

    private static Path file(Identifier id) {
        return LIVE_DIR.resolve(id.getPath());
    }

    /** Start the watcher thread. Does nothing outside the dev client. */
    public static void startWatcher() {
        if (LIVE_DIR == null) {
            return;
        }
        Thread thread = new Thread(() -> {
            Map<Identifier, Long> seen = new java.util.HashMap<>();
            while (true) {
                boolean changed = false;
                for (Identifier id : new Identifier[] {MODEL, TEXTURE, GLOW_TEXTURE}) {
                    long modified = lastModified(file(id));
                    Long before = seen.put(id, modified);
                    if (before != null && before != modified) {
                        changed = true;
                    }
                }
                if (changed) {
                    // Textures must be uploaded on the render thread, so hand the work over to it.
                    Minecraft.getInstance().execute(LiveModels::loadFromDisk);
                }
                try {
                    Thread.sleep(250);
                } catch (InterruptedException e) {
                    return;
                }
            }
        }, "Witherstorm live model watcher");
        thread.setDaemon(true); // don't keep the game running when it closes
        thread.start();
    }

    private static long lastModified(Path path) {
        try {
            return Files.getLastModifiedTime(path).toMillis();
        } catch (IOException e) {
            return -1;
        }
    }

    private static void loadFromDisk() {
        try (Reader reader = Files.newBufferedReader(file(MODEL))) {
            data = AnimatedModelData.parse(reader);
        } catch (Exception e) {
            // Keep showing the last good model. A half-saved or broken file shouldn't crash the game.
            Witherstorm.LOGGER.warn("Live reload: couldn't read the model, keeping the old one: {}", e.toString());
        }
        loadTexture(TEXTURE);
        loadTexture(GLOW_TEXTURE);
        Witherstorm.LOGGER.info("Live reload: Witherstorm model updated");
    }

    private static void loadTexture(Identifier id) {
        try (InputStream in = Files.newInputStream(file(id))) {
            NativeImage image = NativeImage.read(in);
            Minecraft.getInstance().getTextureManager().register(id, new DynamicTexture(id::toString, image));
        } catch (Exception e) {
            Witherstorm.LOGGER.warn("Live reload: couldn't read {}: {}", id, e.toString());
        }
    }
}
