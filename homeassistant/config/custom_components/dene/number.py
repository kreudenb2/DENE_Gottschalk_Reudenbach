"""Zahlen: PV-Leistung und Batteriekapazität; Bereich vom Rechendienst.

Eingabefeld (NumberMode.BOX) mit Schritt 0,5; Bereich 0 bis 15 kWp bzw. kWh aus ha_schnittstelle.py, optionen().
"""
from homeassistant.components.number import NumberEntity, NumberMode

from .const import DOMAIN
from .entity import DeneEntitaet

ZAHLEN = (("pv_kwp", "pv_leistung", "PV-Leistung", "kWp", "mdi:solar-power"),
          ("batterie_kwh", "batteriekapazitaet", "Batteriekapazität", "kWh", "mdi:home-battery"))


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    """Entitäten dieser Plattform anlegen; Listen und Bereiche kommen aus modell.optionen (Rechendienst)."""
    modell = hass.data[DOMAIN]
    async_add_entities(DeneZahl(modell, *z) for z in ZAHLEN)


class DeneZahl(DeneEntitaet, NumberEntity):
    """Zahleneingabe für eine Einstellung im Eingabefeld, Schritt 0,5."""

    _attr_mode = NumberMode.BOX
    _attr_native_step = 0.5

    def __init__(self, modell, key, schluessel, name, einheit, icon):
        """Zahl mit Bereich und Einheit aus den Optionen des Rechendienstes."""
        super().__init__(modell, "number", schluessel, name, icon)
        self.key = key
        self._attr_native_min_value, self._attr_native_max_value = modell.optionen["bereich"][key]
        self._attr_native_unit_of_measurement = einheit

    @property
    def native_value(self):
        """Aktueller Wert aus den Einstellungen des Modells."""
        return self.modell.einstellungen.get(self.key)

    async def async_set_native_value(self, value: float) -> None:
        """Neuen Wert an das Modell geben; gerechnet wird erst mit Berechnen."""
        await self.modell.async_einstellen(self.key, float(value))
