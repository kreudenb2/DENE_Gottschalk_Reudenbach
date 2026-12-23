"""Schalter: Heizstab und Netzladen der Batterie."""
from homeassistant.components.switch import SwitchEntity

from .const import DOMAIN
from .entity import DeneEntitaet

SCHALTER = (("heizstab", "heizstab", "Heizstab", "mdi:heating-coil"),
            ("netzladen", "netzladen", "Netzladen der Batterie", "mdi:battery-charging-high"))


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    modell = hass.data[DOMAIN]
    async_add_entities(DeneSchalter(modell, *s) for s in SCHALTER)


class DeneSchalter(DeneEntitaet, SwitchEntity):
    def __init__(self, modell, key, schluessel, name, icon):
        super().__init__(modell, "switch", schluessel, name, icon)
        self.key = key

    @property
    def is_on(self):
        return self.modell.einstellungen.get(self.key)

    async def async_turn_on(self, **kwargs) -> None:
        await self.modell.async_einstellen(self.key, True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.modell.async_einstellen(self.key, False)
