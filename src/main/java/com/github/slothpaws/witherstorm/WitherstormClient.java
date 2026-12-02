package com.github.slothpaws.witherstorm;

import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.event.lifecycle.FMLClientSetupEvent;
import net.neoforged.neoforge.client.gui.ConfigurationScreen;
import net.neoforged.neoforge.client.gui.IConfigScreenFactory;

// Client-only entry point. Never loaded on dedicated servers, so client classes are safe here.
@Mod(value = Witherstorm.MODID, dist = Dist.CLIENT)
@EventBusSubscriber(modid = Witherstorm.MODID, value = Dist.CLIENT)
public class WitherstormClient {
    public WitherstormClient(ModContainer container) {
        // Mods screen > Witherstorm > Config
        container.registerExtensionPoint(IConfigScreenFactory.class, ConfigurationScreen::new);
    }

    @SubscribeEvent
    static void onClientSetup(FMLClientSetupEvent event) {
        // Entity renderers, model layers, etc. get registered from client events like this.
    }
}
