package com.github.slothpaws.witherstorm;

import org.slf4j.Logger;

import com.mojang.logging.LogUtils;
import com.github.slothpaws.witherstorm.registry.ModBlocks;
import com.github.slothpaws.witherstorm.registry.ModCreativeTabs;
import com.github.slothpaws.witherstorm.registry.ModItems;

import net.minecraft.resources.Identifier;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent;

@Mod(Witherstorm.MODID)
public class Witherstorm {
    public static final String MODID = "witherstorm";
    public static final Logger LOGGER = LogUtils.getLogger();

    public Witherstorm(IEventBus modEventBus, ModContainer modContainer) {
        ModBlocks.BLOCKS.register(modEventBus);
        ModItems.ITEMS.register(modEventBus);
        ModCreativeTabs.CREATIVE_MODE_TABS.register(modEventBus);

        modEventBus.addListener(this::commonSetup);

        modContainer.registerConfig(ModConfig.Type.COMMON, Config.SPEC);
    }

    private void commonSetup(FMLCommonSetupEvent event) {
        LOGGER.info("Witherstorm loaded");
    }

    public static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(MODID, path);
    }
}
