package com.github.slothpaws.witherstorm.registry;

import com.github.slothpaws.witherstorm.Witherstorm;
import com.github.slothpaws.witherstorm.entity.WitherStormEntity;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModEntities {
    public static final DeferredRegister.Entities ENTITY_TYPES = DeferredRegister.createEntities(Witherstorm.MODID);

    public static final DeferredHolder<EntityType<?>, EntityType<WitherStormEntity>> WITHERSTORM =
            ENTITY_TYPES.registerEntityType("witherstorm", WitherStormEntity::new, MobCategory.MONSTER, builder -> builder
                    .sized(6.0F, 14.0F)          // hitbox in blocks: width, height
                    .fireImmune()
                    .clientTrackingRange(16)     // visible from far away (in chunks)
                    .notInPeaceful());

    /** Every living entity needs its attributes (health, armor, ...) registered. */
    public static void registerAttributes(EntityAttributeCreationEvent event) {
        event.put(WITHERSTORM.get(), WitherStormEntity.createAttributes().build());
    }

    private ModEntities() {}
}
