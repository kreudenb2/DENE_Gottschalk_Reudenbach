"""Auswahlen: Woche, Wärmepumpen-Modus, EV-Ladeprofil, Netzgrenze, Tarif, § 14a-Modul. Listen aus eingaben.py.

Jede Auswahl zeigt den Anzeigetext und gibt den internen Wert an das Modell. Widersprüchliche Modi gleicht
der Rechendienst ab (ha_schnittstelle.py, abgleichen()).
"""
from homeassistant.components.select import SelectEntity

from .const import DOMAIN
from .entity import DeneEntitaet

AUSWAHLEN = (("woche", "woche", "Woche (Szenario)", "mdi:calendar-week"),
             ("wp_modus", "waermepumpe_modus", "Wärmepumpen-Modus", "mdi:heat-pump"),
             ("ev_modus", "ev_ladeprofil", "EV-Ladeprofil", "mdi:car-electric"),
             ("netzgrenze_kw", "netzgrenze", "Netzgrenze (nur Optimierung)", "mdi:transmission-tower"),
             ("tarif", "tarif", "Tarif", "mdi:cash"),
             ("modul", "modul", "§ 14a-Modul", "mdi:file-document-outline"))


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    """Entitäten dieser Plattform anlegen; Listen und Bereiche kommen aus modell.optionen (Rechendienst)."""
    modell = hass.data[DOMAIN]
    async_add_entities(DeneAuswahl(modell, *a) for a in AUSWAHLEN)


class DeneAuswahl(DeneEntitaet, SelectEntity):
    """Auswahlliste für eine Einstellung, etwa Tarif oder Modus."""

    def __init__(self, modell, key, schluessel, name, icon):
        """Auswahl mit den Paaren (Wert, Anzeige) aus den Optionen des Rechendienstes."""
        super().__init__(modell, "select", schluessel, name, icon)
        self.key = key
        self.paare = [tuple(p) for p in modell.optionen["auswahl"][key]]     # (Wert, Anzeige)
        self._attr_options = [anzeige for _, anzeige in self.paare]

    @property
    def current_option(self):
        """Anzeigetext zum aktuellen Wert der Einstellung."""
        wert = self.modell.einstellungen.get(self.key)
        return next((anzeige for w, anzeige in self.paare if w == wert), None)

    async def async_select_option(self, option: str) -> None:
        """Anzeigetext in den Wert übersetzen und an das Modell geben."""
        wert = next(w for w, anzeige in self.paare if anzeige == option)
        await self.modell.async_einstellen(self.key, wert)
