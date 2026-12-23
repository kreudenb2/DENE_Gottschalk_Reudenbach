"""Wochenbild aus plotting.ap5_woche(): Netzbezug, EV, Batterie und Preis; Referenz grau, aktive Auswahl blau.

Das PNG erzeugt der Rechendienst (ha_schnittstelle.py, szenario()); hier wird es nur ausgeliefert.
"""
from homeassistant.components.image import ImageEntity

from .const import DOMAIN
from .entity import DeneEntitaet


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    """Entitäten dieser Plattform anlegen; Listen und Bereiche kommen aus modell.optionen (Rechendienst)."""
    async_add_entities([DeneBild(hass, hass.data[DOMAIN])])


class DeneBild(DeneEntitaet, ImageEntity):
    """Wochengrafik der letzten Rechnung als PNG."""

    _attr_content_type = "image/png"

    def __init__(self, hass, modell):
        """Basis der DeNe-Entität und der Bild-Entität einrichten."""
        DeneEntitaet.__init__(self, modell, "image", "wochenbild", "Wochenbild", "mdi:chart-line")
        ImageEntity.__init__(self, hass)

    @property
    def image_last_updated(self):
        """Zeitpunkt des letzten Bildes; eine Änderung lässt das Dashboard neu laden."""
        return self.modell.bild_zeit

    async def async_image(self) -> bytes | None:
        """PNG der letzten Rechnung oder None."""
        return self.modell.bild
