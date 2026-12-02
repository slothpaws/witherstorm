package com.github.slothpaws.witherstorm.client.model;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.function.Supplier;

import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;

/**
 * An entity model built from {@link AnimatedModelData} instead of hard-coded Java.
 *
 * <p>Every frame it checks whether the data changed (for example, because the model file was
 * edited). If it did, it rebuilds its parts on the spot. That's what makes live editing work.
 */
public class AnimatedModel extends EntityModel<LivingEntityRenderState> {
    private final Map<String, ModelPart> rootChildren;
    private final Supplier<AnimatedModelData> source;
    private AnimatedModelData current;
    private final Map<String, ModelPart> byName = new LinkedHashMap<>();
    private final List<BoundWave> waves = new ArrayList<>();
    private final List<BoundLook> looks = new ArrayList<>();

    private record BoundWave(AnimatedModelData.Wave wave, ModelPart[] parts) {}

    private record BoundLook(ModelPart part, float yaw, float pitch) {}

    /** @param source gives the newest model data (or null while it hasn't loaded yet) */
    public static AnimatedModel create(Supplier<AnimatedModelData> source, Function<Identifier, RenderType> renderType) {
        // The root never changes. We swap the parts *inside* it when the data changes.
        Map<String, ModelPart> children = new HashMap<>();
        return new AnimatedModel(new ModelPart(List.of(), children), children, source, renderType);
    }

    private AnimatedModel(ModelPart root, Map<String, ModelPart> rootChildren, Supplier<AnimatedModelData> source,
                          Function<Identifier, RenderType> renderType) {
        super(root, renderType);
        this.rootChildren = rootChildren;
        this.source = source;
    }

    @Override
    public void setupAnim(LivingEntityRenderState state) {
        super.setupAnim(state);
        AnimatedModelData data = source.get();
        if (data != current) {
            rebuild(data);
        }
        if (current == null) {
            return;
        }
        for (ModelPart part : byName.values()) {
            part.resetPose();
        }
        float age = state.ageInTicks;
        for (BoundWave bw : waves) {
            AnimatedModelData.Wave w = bw.wave();
            for (int i = 0; i < bw.parts().length; i++) {
                float value = (w.amplitude() + i * w.amplitudeStep()) * Mth.sin(age * w.speed() + w.phase() + i * w.phaseStep());
                ModelPart p = bw.parts()[i];
                switch (w.channel()) {
                    case x -> p.x += value;
                    case y -> p.y += value;
                    case z -> p.z += value;
                    case xRot -> p.xRot += value;
                    case yRot -> p.yRot += value;
                    case zRot -> p.zRot += value;
                }
            }
        }
        for (BoundLook look : looks) {
            look.part().yRot += state.yRot * Mth.DEG_TO_RAD * look.yaw();
            look.part().xRot += state.xRot * Mth.DEG_TO_RAD * look.pitch();
        }
    }

    private void rebuild(AnimatedModelData data) {
        current = data;
        rootChildren.clear();
        byName.clear();
        waves.clear();
        looks.clear();
        if (data == null) {
            return;
        }

        // 1. Describe the parts the same way vanilla models do...
        MeshDefinition mesh = new MeshDefinition();
        Map<String, PartDefinition> defs = new HashMap<>();
        for (AnimatedModelData.Part p : data.parts()) {
            CubeListBuilder cubes = CubeListBuilder.create();
            for (AnimatedModelData.Cube c : p.cubes()) {
                cubes.texOffs(c.u(), c.v()).addBox(c.origin()[0], c.origin()[1], c.origin()[2], c.size()[0], c.size()[1], c.size()[2]);
            }
            PartDefinition parent = p.parent() == null ? mesh.getRoot() : defs.get(p.parent());
            PartPose pose = PartPose.offsetAndRotation(p.pivot()[0], p.pivot()[1], p.pivot()[2],
                    p.rotation()[0], p.rotation()[1], p.rotation()[2]);
            defs.put(p.name(), parent.addOrReplaceChild(p.name(), cubes, pose));
        }
        // 2. ...then "bake" them into real ModelParts and put them under our root.
        ModelPart baked = LayerDefinition.create(mesh, data.textureWidth(), data.textureHeight()).bakeRoot();
        for (AnimatedModelData.Part p : data.parts()) {
            ModelPart part = p.parent() == null ? baked.getChild(p.name()) : byName.get(p.parent()).getChild(p.name());
            byName.put(p.name(), part);
            if (p.parent() == null) {
                rootChildren.put(p.name(), part);
            }
        }
        // 3. Work out which parts each wave moves, once, so each frame is fast.
        for (AnimatedModelData.Wave w : data.waves()) {
            List<ModelPart> hits = new ArrayList<>();
            byName.forEach((name, part) -> {
                if (w.pattern().matcher(name).matches()) hits.add(part);
            });
            waves.add(new BoundWave(w, hits.toArray(ModelPart[]::new)));
        }
        for (AnimatedModelData.Look l : data.looks()) {
            ModelPart part = byName.get(l.part());
            if (part != null) looks.add(new BoundLook(part, l.yaw(), l.pitch()));
        }
    }
}
