package com.github.slothpaws.witherstorm.registry;

import com.github.slothpaws.witherstorm.Witherstorm;

import net.minecraft.world.item.SpawnEggItem;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModItems {
    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(Witherstorm.MODID);

    // Entity types are registered before items, so ModEntities.WITHERSTORM.get() is ready here.
    public static final DeferredItem<SpawnEggItem> WITHERSTORM_SPAWN_EGG = ITEMS.registerItem(
            "witherstorm_spawn_egg", SpawnEggItem::new, props -> props.spawnEgg(ModEntities.WITHERSTORM.get()));

    private ModItems() {}
}
