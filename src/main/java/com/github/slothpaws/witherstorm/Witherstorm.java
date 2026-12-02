package com.github.slothpaws.witherstorm;

import org.slf4j.Logger;

import com.github.slothpaws.witherstorm.registry.ModBlocks;
import com.github.slothpaws.witherstorm.registry.ModCreativeTabs;
import com.github.slothpaws.witherstorm.registry.ModEntities;
import com.github.slothpaws.witherstorm.registry.ModItems;
import com.mojang.logging.LogUtils;

import net.minecraft.resources.Identifier;
import net.minecraft.world.item.CreativeModeTabs;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;

@Mod(Witherstorm.MODID)
public class Witherstorm {
    public static final String MODID = "witherstorm";
    public static final Logger LOGGER = LogUtils.getLogger();

    public Witherstorm(IEventBus modEventBus, ModContainer modContainer) {
        ModBlocks.BLOCKS.register(modEventBus);
        ModEntities.ENTITY_TYPES.register(modEventBus);
        ModItems.ITEMS.register(modEventBus);
        ModCreativeTabs.CREATIVE_MODE_TABS.register(modEventBus);

        modEventBus.addListener(this::commonSetup);
        modEventBus.addListener(ModEntities::registerAttributes);
        modEventBus.addListener(this::addToVanillaTabs);

        modContainer.registerConfig(ModConfig.Type.COMMON, Config.SPEC);
    }

    private void commonSetup(FMLCommonSetupEvent event) {
        LOGGER.info("Witherstorm loaded");
    }

    /** Also put the spawn egg in the normal "Spawn Eggs" creative tab. */
    private void addToVanillaTabs(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey() == CreativeModeTabs.SPAWN_EGGS) {
            event.accept(ModItems.WITHERSTORM_SPAWN_EGG);
        }
    }

    public static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(MODID, path);
    }
}
