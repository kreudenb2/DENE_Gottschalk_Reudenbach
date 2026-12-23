"""Gemeinsame Basis: feste Entitäts-IDs dene_<schluessel>, deutsche Namen, Aktualisierung über das Modell.

Alle Entitäten erben von DeneEntitaet; sie fragen nichts ab (kein Polling), sondern melden sich beim Modell an
und schreiben ihren Zustand neu, wenn sich Einstellungen, Ergebnis oder Status ändern.
"""
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .modell import DeneModell


class DeneEntitaet(Entity):
    """Gemeinsame Basis: feste entity_id, kein Abfragen, Aktualisierung über modell.anmelden()."""

    _attr_should_poll = False
    _attr_has_entity_name = False

    def __init__(self, modell: DeneModell, plattform: str, schluessel: str, name: str, icon: str | None = None) -> None:
        """Entitäts-ID <plattform>.dene_<schluessel> fest vorgeben, Name und Symbol setzen."""
        self.modell = modell
        self.entity_id = f"{plattform}.{DOMAIN}_{schluessel}"
        self._attr_unique_id = f"{DOMAIN}_{schluessel}"
        self._attr_name = name
        self._attr_icon = icon

    async def async_added_to_hass(self) -> None:
        """Beim Modell anmelden; beim Entfernen wieder abmelden."""
        self.async_on_remove(self.modell.anmelden(self.async_write_ha_state))
