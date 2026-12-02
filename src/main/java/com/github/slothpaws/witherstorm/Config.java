package com.github.slothpaws.witherstorm;

import net.neoforged.neoforge.common.ModConfigSpec;

public class Config {
    private static final ModConfigSpec.Builder BUILDER = new ModConfigSpec.Builder();

    public static final ModConfigSpec.BooleanValue BLOCK_DESTRUCTION = BUILDER
            .comment("Whether the Witherstorm can destroy and absorb blocks")
            .define("blockDestruction", true);

    static final ModConfigSpec SPEC = BUILDER.build();
}
