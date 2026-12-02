package com.github.slothpaws.witherstorm.client;

import com.github.slothpaws.witherstorm.client.model.AnimatedModel;
import com.github.slothpaws.witherstorm.client.model.LiveModels;
import com.github.slothpaws.witherstorm.entity.WitherStormEntity;
import com.mojang.blaze3d.vertex.PoseStack;

import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.layers.EyesLayer;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.world.phys.AABB;

public class WitherStormRenderer extends MobRenderer<WitherStormEntity, LivingEntityRenderState, AnimatedModel> {
    /** How much bigger than the model file the Witherstorm is drawn. Keep in sync with scripts/viewer/viewer.js. */
    public static final float RENDER_SCALE = 2.0F;

    // "eyes" render type: drawn full-bright, so the eyes and teeth glow in the dark.
    private static final RenderType GLOW = RenderTypes.eyes(LiveModels.GLOW_TEXTURE);

    public WitherStormRenderer(EntityRendererProvider.Context context) {
        super(context, AnimatedModel.create(LiveModels::witherstorm, RenderTypes::entityCutout), 3.0F);
        this.addLayer(new EyesLayer<>(this) {
            @Override
            public RenderType renderType() {
                return GLOW;
            }
        });
    }

    @Override
    public Identifier getTextureLocation(LivingEntityRenderState state) {
        return LiveModels.TEXTURE;
    }

    @Override
    public LivingEntityRenderState createRenderState() {
        return new LivingEntityRenderState();
    }

    @Override
    protected void scale(LivingEntityRenderState state, PoseStack poseStack) {
        poseStack.scale(RENDER_SCALE, RENDER_SCALE, RENDER_SCALE);
    }

    /** The tentacles reach far outside the hitbox. Without this, it vanishes when the body is off-screen. */
    @Override
    protected AABB getBoundingBoxForCulling(WitherStormEntity entity) {
        return super.getBoundingBoxForCulling(entity).inflate(12.0);
    }
}
