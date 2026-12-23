"""DeNe: Home Assistant zeigt und bedient das Modell mit den Daten von 2025; es werden keine Geräte gesteuert.

Platz im Ablauf: wird von configuration.yaml (Eintrag dene:) geladen; danach laden die Plattformen select,
number, switch, button, sensor und image ihre Entitäten. modell.py hält die Verbindung zum Rechendienst.

Dünne Schicht: Gerechnet wird in dene/ha_schnittstelle.py (Rechendienst im internen Docker-Netz).
"""
from datetime import timedelta

import voluptuous as vol

from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.discovery import async_load_platform
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, PLATTFORMEN, STANDARD_URL
from .modell import DeneModell

CONFIG_SCHEMA = vol.Schema({DOMAIN: vol.Schema({vol.Optional("url", default=STANDARD_URL): cv.string})},
                           extra=vol.ALLOW_EXTRA)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Startwerte holen, Plattformen laden, nach dem Start einmal rechnen, Sollwerte jede Minute nachführen."""
    modell = DeneModell(hass, config[DOMAIN]["url"])
    await modell.async_start()
    hass.data[DOMAIN] = modell
    for plattform in PLATTFORMEN:
        hass.async_create_task(async_load_platform(hass, plattform, DOMAIN, {}, config))

    async def erste_rechnung(_event=None):
        """Nach dem Start von Home Assistant einmal mit den Startwerten rechnen."""
        await modell.async_berechnen()

    if hass.state is CoreState.running:
        hass.async_create_task(erste_rechnung())
    else:
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, erste_rechnung)
    async_track_time_interval(hass, modell.async_sollwerte, timedelta(minutes=1))
    return True
