"""Sensoren: Kosten je Variante, Einsparung, Netzbezug, Netzspitze, Autarkie, Rechenstatus und Sollwerte jetzt."""
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass

from .const import DOMAIN
from .entity import DeneEntitaet

# (Schlüssel, Name, Variante, Kennzahl, Einheit, Geräteklasse, Nachkommastellen, Symbol)
KENNZAHLEN = (
    ("kosten_referenz", "Kosten Referenz (AP4)", "Referenz", "Kosten [EUR]", "EUR", SensorDeviceClass.MONETARY, 2, "mdi:cash"),
    ("kosten_regeln", "Kosten Regeln (AP5)", "Regeln", "Kosten [EUR]", "EUR", SensorDeviceClass.MONETARY, 2, "mdi:cash"),
    ("kosten_optimierung", "Kosten Optimierung (AP7)", "Optimierung", "Kosten [EUR]", "EUR", SensorDeviceClass.MONETARY, 2, "mdi:cash"),
    ("kosten_aktiv", "Kosten aktive Auswahl", "Aktive Auswahl", "Kosten [EUR]", "EUR", SensorDeviceClass.MONETARY, 2, "mdi:cash-check"),
    ("netzbezug", "Netzbezug", "Aktive Auswahl", "Netzbezug [kWh]", "kWh", SensorDeviceClass.ENERGY, 1, "mdi:transmission-tower-import"),
    ("netzspitze", "Netzspitze", "Aktive Auswahl", "Netzspitze [kW]", "kW", SensorDeviceClass.POWER, 2, "mdi:chart-bell-curve"),
    ("autarkie", "Autarkie", "Aktive Auswahl", "Autarkie [%]", "%", None, 1, "mdi:home-percent"),
)
SOLLWERTE = (("sollwert_ev", "EV-Ladeleistung jetzt", "EV [kW]", "mdi:car-electric"),
             ("sollwert_waermepumpe", "Wärmepumpe jetzt", "Wärmepumpe [kW]", "mdi:heat-pump"),
             ("sollwert_batterie", "Batterie jetzt (+ laden, − entladen)", "Batterie [kW]", "mdi:home-battery"),
             ("sollwert_heizstab", "Heizstab jetzt", "Heizstab [kW]", "mdi:heating-coil"))


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    modell = hass.data[DOMAIN]
    async_add_entities([*(DeneKennzahl(modell, *k) for k in KENNZAHLEN), DeneEinsparung(modell), DeneStatus(modell),
                        *(DeneSollwert(modell, *s) for s in SOLLWERTE)])


class DeneKennzahl(DeneEntitaet, SensorEntity):
    def __init__(self, modell, schluessel, name, variante, kennzahl, einheit, klasse, stellen, icon):
        super().__init__(modell, "sensor", schluessel, name, icon)
        self.variante, self.kennzahl = variante, kennzahl
        self._attr_native_unit_of_measurement, self._attr_device_class = einheit, klasse
        self._attr_suggested_display_precision = stellen

    @property
    def native_value(self):
        e = self.modell.ergebnis
        return None if e is None else round(e["kennzahlen"][self.variante][self.kennzahl], 4)

    @property
    def extra_state_attributes(self):
        e = self.modell.ergebnis
        if e is None:
            return None
        werte = e["kennzahlen"][self.variante]
        return {"variante": e["aktiv"] if self.variante == "Aktive Auswahl" else self.variante,
                **{k: round(v, 4) for k, v in werte.items()}}


class DeneEinsparung(DeneEntitaet, SensorEntity):
    _attr_native_unit_of_measurement, _attr_device_class = "EUR", SensorDeviceClass.MONETARY
    _attr_suggested_display_precision = 2

    def __init__(self, modell):
        super().__init__(modell, "sensor", "einsparung", "Einsparung gegenüber Referenz", "mdi:piggy-bank")

    @property
    def native_value(self):
        e = self.modell.ergebnis
        return None if e is None else round(e["einsparung"], 4)


class DeneStatus(DeneEntitaet, SensorEntity):
    def __init__(self, modell):
        super().__init__(modell, "sensor", "rechenstatus", "Rechenstatus", "mdi:information-outline")

    @property
    def native_value(self):
        return self.modell.status

    @property
    def extra_state_attributes(self):
        e = self.modell.ergebnis
        return {"meldung": self.modell.meldung, "aktive_auswahl": e["aktiv"] if e else None,
                "berechnete_einstellungen": e["einstellungen"] if e else None}


class DeneSollwert(DeneEntitaet, SensorEntity):
    _attr_native_unit_of_measurement, _attr_device_class = "kW", SensorDeviceClass.POWER
    _attr_state_class, _attr_suggested_display_precision = SensorStateClass.MEASUREMENT, 2

    def __init__(self, modell, schluessel, name, kennzahl, icon):
        super().__init__(modell, "sensor", schluessel, name, icon)
        self.kennzahl = kennzahl

    @property
    def native_value(self):
        s = self.modell.sollwerte
        return None if s is None else round(s[self.kennzahl], 3)

    @property
    def extra_state_attributes(self):
        s = self.modell.sollwerte
        return None if s is None else {"zeitpunkt_modell_2025": s["zeitpunkt"]}
