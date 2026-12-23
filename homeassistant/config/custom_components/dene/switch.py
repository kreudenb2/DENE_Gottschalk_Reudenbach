"""Schalter: Heizstab und Netzladen der Batterie.

Schalten ändert nur die Einstellung; mit "optimiert" führt Heizstab an oder Netzladen aus zurück zu den Regeln.
"""
from homeassistant.components.switch import SwitchEntity

from .const import DOMAIN
from .entity import DeneEntitaet

SCHALTER = (("heizstab", "heizstab", "Heizstab", "mdi:heating-coil"),
            ("netzladen", "netzladen", "Netzladen der Batterie", "mdi:battery-charging-high"))


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    """Entitäten dieser Plattform anlegen; Listen und Bereiche kommen aus modell.optionen (Rechendienst)."""
    modell = hass.data[DOMAIN]
    async_add_entities(DeneSchalter(modell, *s) for s in SCHALTER)


class DeneSchalter(DeneEntitaet, SwitchEntity):
    """Schalter für eine Ein/Aus-Einstellung, etwa Heizstab oder Netzladen."""

    def __init__(self, modell, key, schluessel, name, icon):
        """Schalter für eine Einstellung des Modells."""
        super().__init__(modell, "switch", schluessel, name, icon)
        self.key = key

    @property
    def is_on(self):
        """Aktueller Zustand aus den Einstellungen."""
        return self.modell.einstellungen.get(self.key)

    async def async_turn_on(self, **kwargs) -> None:
        """Einschalten über das Modell."""
        await self.modell.async_einstellen(self.key, True)

    async def async_turn_off(self, **kwargs) -> None:
        """Ausschalten über das Modell."""
        await self.modell.async_einstellen(self.key, False)
