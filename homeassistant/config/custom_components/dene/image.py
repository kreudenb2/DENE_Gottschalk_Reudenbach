"""Wochenbild aus plotting.ap5_woche(): Netzbezug, EV, Batterie und Preis; Referenz grau, aktive Auswahl blau."""
from homeassistant.components.image import ImageEntity

from .const import DOMAIN
from .entity import DeneEntitaet


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([DeneBild(hass, hass.data[DOMAIN])])


class DeneBild(DeneEntitaet, ImageEntity):
    _attr_content_type = "image/png"

    def __init__(self, hass, modell):
        DeneEntitaet.__init__(self, modell, "image", "wochenbild", "Wochenbild", "mdi:chart-line")
        ImageEntity.__init__(self, hass)

    @property
    def image_last_updated(self):
        return self.modell.bild_zeit

    async def async_image(self) -> bytes | None:
        return self.modell.bild
