package com.github.slothpaws.witherstorm.client.model;

import java.io.Reader;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The model file (models/entity/*.json, made by scripts/model/generate.py), read into Java objects.
 * It holds the parts and cubes, plus the "waves" that animate them.
 */
public record AnimatedModelData(int textureWidth, int textureHeight, List<Part> parts, List<Wave> waves, List<Look> looks) {

    public record Part(String name, String parent, float[] pivot, float[] rotation, List<Cube> cubes) {}

    public record Cube(float[] origin, float[] size, int u, int v) {}

    /**
     * For the i-th part matching {@code pattern}:
     * channel += (amplitude + i * amplitudeStep) * sin(age * speed + phase + i * phaseStep)
     */
    public record Wave(Pattern pattern, Channel channel, float amplitude, float amplitudeStep, float speed, float phase, float phaseStep) {}

    /** A part that turns to follow where the entity is looking. */
    public record Look(String part, float yaw, float pitch) {}

    public enum Channel { x, y, z, xRot, yRot, zRot }

    public static AnimatedModelData parse(Reader reader) {
        JsonObject json = JsonParser.parseReader(reader).getAsJsonObject();
        List<Part> parts = new ArrayList<>();
        for (JsonElement e : json.getAsJsonArray("parts")) {
            JsonObject p = e.getAsJsonObject();
            List<Cube> cubes = new ArrayList<>();
            for (JsonElement ce : p.getAsJsonArray("cubes")) {
                JsonObject c = ce.getAsJsonObject();
                JsonArray uv = c.getAsJsonArray("uv");
                cubes.add(new Cube(floats(c, "origin"), floats(c, "size"), uv.get(0).getAsInt(), uv.get(1).getAsInt()));
            }
            String parent = p.has("parent") && !p.get("parent").isJsonNull() ? p.get("parent").getAsString() : null;
            parts.add(new Part(p.get("name").getAsString(), parent, floats(p, "pivot"), floats(p, "rotation"), cubes));
        }
        List<Wave> waves = new ArrayList<>();
        if (json.has("waves")) {
            for (JsonElement e : json.getAsJsonArray("waves")) {
                JsonObject w = e.getAsJsonObject();
                waves.add(new Wave(glob(w.get("parts").getAsString()), Channel.valueOf(w.get("channel").getAsString()),
                        num(w, "amplitude"), num(w, "amplitude_step"), num(w, "speed"), num(w, "phase"), num(w, "phase_step")));
            }
        }
        List<Look> looks = new ArrayList<>();
        if (json.has("look")) {
            for (JsonElement e : json.getAsJsonArray("look")) {
                JsonObject l = e.getAsJsonObject();
                looks.add(new Look(l.get("part").getAsString(), num(l, "yaw"), num(l, "pitch")));
            }
        }
        return new AnimatedModelData(json.get("texture_width").getAsInt(), json.get("texture_height").getAsInt(), parts, waves, looks);
    }

    private static float[] floats(JsonObject o, String key) {
        JsonArray a = o.getAsJsonArray(key);
        float[] out = new float[a.size()];
        for (int i = 0; i < out.length; i++) out[i] = a.get(i).getAsFloat();
        return out;
    }

    private static float num(JsonObject o, String key) {
        return o.has(key) ? o.get(key).getAsFloat() : 0F;
    }

    /** "tail_*" -> a regex that matches tail_0, tail_1, ... */
    private static Pattern glob(String pattern) {
        StringBuilder re = new StringBuilder();
        for (String piece : pattern.split("\\*", -1)) {
            if (!re.isEmpty()) re.append(".*");
            re.append(Pattern.quote(piece));
        }
        return Pattern.compile(re.toString());
    }
}
