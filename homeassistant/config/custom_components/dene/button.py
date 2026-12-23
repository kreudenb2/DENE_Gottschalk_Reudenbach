"""Knöpfe: Berechnen und Optimierung übernehmen.

Platz im Ablauf: Druck im Dashboard -> modell.py, async_berechnen() bzw. async_optimierung_uebernehmen().
"""
from homeassistant.components.button import ButtonEntity

from .const import DOMAIN
from .entity import DeneEntitaet


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    """Entitäten dieser Plattform anlegen; Listen und Bereiche kommen aus modell.optionen (Rechendienst)."""
    modell = hass.data[DOMAIN]
    async_add_entities([DeneKnopf(modell, "berechnen", "Berechnen", "mdi:calculator", modell.async_berechnen),
                        DeneKnopf(modell, "optimierung_uebernehmen", "Optimierung übernehmen", "mdi:auto-fix",
                                  modell.async_optimierung_uebernehmen)])


class DeneKnopf(DeneEntitaet, ButtonEntity):
    """Knopf, der eine Aktion des Modells auslöst (Berechnen, Optimierung übernehmen)."""

    def __init__(self, modell, schluessel, name, icon, aktion):
        """Knopf mit der Aktion des Modells, die beim Drücken läuft."""
        super().__init__(modell, "button", schluessel, name, icon)
        self.aktion = aktion

    async def async_press(self) -> None:
        """Aktion ausführen."""
        await self.aktion()
