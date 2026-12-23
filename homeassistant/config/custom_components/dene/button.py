"""Knöpfe: Berechnen und Optimierung übernehmen."""
from homeassistant.components.button import ButtonEntity

from .const import DOMAIN
from .entity import DeneEntitaet


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    modell = hass.data[DOMAIN]
    async_add_entities([DeneKnopf(modell, "berechnen", "Berechnen", "mdi:calculator", modell.async_berechnen),
                        DeneKnopf(modell, "optimierung_uebernehmen", "Optimierung übernehmen", "mdi:auto-fix",
                                  modell.async_optimierung_uebernehmen)])


class DeneKnopf(DeneEntitaet, ButtonEntity):
    def __init__(self, modell, schluessel, name, icon, aktion):
        super().__init__(modell, "button", schluessel, name, icon)
        self.aktion = aktion

    async def async_press(self) -> None:
        await self.aktion()
