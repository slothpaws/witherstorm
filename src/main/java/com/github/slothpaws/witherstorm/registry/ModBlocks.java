package com.github.slothpaws.witherstorm.registry;

import com.github.slothpaws.witherstorm.Witherstorm;

import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModBlocks {
    public static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(Witherstorm.MODID);

    // Example:
    // public static final DeferredBlock<Block> COMMAND_BLOCK_CORE =
    //         BLOCKS.registerSimpleBlock("command_block_core", p -> p.strength(-1f, 3600000f));

    private ModBlocks() {}
}
