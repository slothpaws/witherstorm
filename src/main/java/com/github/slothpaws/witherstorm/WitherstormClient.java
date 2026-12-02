package com.github.slothpaws.witherstorm;

import com.github.slothpaws.witherstorm.client.WitherStormRenderer;
import com.github.slothpaws.witherstorm.client.model.LiveModels;
import com.github.slothpaws.witherstorm.registry.ModEntities;

import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.event.lifecycle.FMLClientSetupEvent;
import net.neoforged.neoforge.client.event.AddClientReloadListenersEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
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
        LiveModels.startWatcher();
    }

    @SubscribeEvent
    static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(ModEntities.WITHERSTORM.get(), WitherStormRenderer::new);
    }

    /** Load the model file at startup and whenever resources reload (F3+T). */
    @SubscribeEvent
    static void addReloadListeners(AddClientReloadListenersEvent event) {
        event.addListener(Witherstorm.id("models"), (ResourceManagerReloadListener) LiveModels::onResourceReload);
    }
}
