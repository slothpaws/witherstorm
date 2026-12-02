package com.github.slothpaws.witherstorm.registry;

import com.github.slothpaws.witherstorm.Witherstorm;

import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModItems {
    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(Witherstorm.MODID);

    // Example:
    // public static final DeferredItem<Item> FORMIDI_BAHN = ITEMS.registerSimpleItem("formidi_bahn");

    private ModItems() {}
}
