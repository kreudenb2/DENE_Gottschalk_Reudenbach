"""Verbindung zum Rechendienst: Einstellungen halten, rechnen lassen, Ergebnis an die Entitäten verteilen.

Keine eigene Rechenlogik: Prüfung, Abgleich widersprüchlicher Modi, Rechnung und Sollwerte kommen aus
dene/ha_schnittstelle.py. Die Rechnung läuft im Rechendienst, Home Assistant wartet nur asynchron auf die
Antwort; der Event-Loop wird nie blockiert. Nur eine Rechnung gleichzeitig.
Platz im Ablauf: __init__.py legt das Modell an und ruft async_start(); die Entitäten melden sich mit anmelden()
an und rufen async_einstellen() und async_berechnen(). Endpunkte: /optionen, /abgleichen, /szenario, /sollwert.
"""
import asyncio
import base64
import logging
from typing import Any, Callable

import aiohttp

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)
ZEITLIMIT = aiohttp.ClientTimeout(total=300)


class DienstFehler(HomeAssistantError):
    """Verständliche Meldung des Rechendienstes."""


class DeneModell:
    """Zustand der Integration: Einstellungen, letztes Ergebnis, Bild, Sollwerte, Status und Meldung."""

    def __init__(self, hass: HomeAssistant, url: str) -> None:
        """Leeren Zustand anlegen; url ist die Adresse des Rechendienstes."""
        self.hass, self.url = hass, url.rstrip("/")
        self.optionen: dict[str, Any] = {}
        self.einstellungen: dict[str, Any] = {}
        self.ergebnis: dict[str, Any] | None = None
        self.bild: bytes | None = None
        self.bild_zeit = None
        self.sollwerte: dict[str, Any] | None = None
        self.status, self.meldung = "startet", "Verbindung zum Rechendienst wird aufgebaut."
        self._lock = asyncio.Lock()
        self._zuhoerer: list[Callable[[], None]] = []

    # --- Verbindung ---

    async def _anfrage(self, pfad: str, daten: dict[str, Any] | None = None) -> dict[str, Any]:
        """GET ohne daten, sonst POST als JSON; Zeitlimit 300 s. Netzfehler oder Status ungleich 200: DienstFehler."""
        session = async_get_clientsession(self.hass)
        try:
            if daten is None:
                antwort = await session.get(self.url+pfad, timeout=ZEITLIMIT)
            else:
                antwort = await session.post(self.url+pfad, json=daten, timeout=ZEITLIMIT)
            inhalt = await antwort.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as exc:
            raise DienstFehler(f"Rechendienst nicht erreichbar ({type(exc).__name__}); läuft der Container dene-rechner?") from exc
        if antwort.status != 200:
            raise DienstFehler(inhalt.get("fehler", f"Rechendienst antwortet mit {antwort.status}"))
        return inhalt

    async def async_start(self) -> None:
        """Startwerte und Auswahllisten aus eingaben.py holen; der Dienst braucht nach dem Start einige Sekunden."""
        for versuch in range(30):
            try:
                self.optionen = await self._anfrage("/optionen")
                break
            except DienstFehler as exc:
                if versuch == 29:
                    raise
                _LOGGER.debug("Warte auf Rechendienst: %s", exc)
                await asyncio.sleep(2)
        self.einstellungen = dict(self.optionen["standard"])
        self._setze("bereit", "Startwerte aus eingaben.py geladen.")

    # --- Zuhörer ---

    @callback
    def anmelden(self, zuhoerer: Callable[[], None]) -> Callable[[], None]:
        """Entität für Änderungen anmelden; die Rückgabe meldet sie wieder ab."""
        self._zuhoerer.append(zuhoerer)
        return lambda: self._zuhoerer.remove(zuhoerer)

    @callback
    def _setze(self, status: str, meldung: str) -> None:
        """Status und Meldung setzen und alle angemeldeten Entitäten benachrichtigen."""
        self.status, self.meldung = status, meldung
        for zuhoerer in list(self._zuhoerer):
            zuhoerer()

    # --- Bedienung ---

    async def async_einstellen(self, key: str, wert: Any) -> None:
        """Eine Einstellung ändern; der Dienst stellt widerspruchsfreie Modi her. Gerechnet wird erst mit 'Berechnen'."""
        try:
            neu = await self._anfrage("/abgleichen", {"einstellungen": {**self.einstellungen, key: wert}, "geaendert": key})
        except DienstFehler as exc:
            self._setze("Fehler", str(exc))
            return
        hinweis = ""
        if any(neu[k] != v for k, v in self.einstellungen.items() if k != key) or neu[key] != wert:
            hinweis = " Abhängige Einstellungen wurden angepasst: 'optimiert' gilt gemeinsam für Wärmepumpe, EV und Batterie."
        self.einstellungen = neu
        geaendert = self.ergebnis is None or self.ergebnis["einstellungen"] != neu
        self._setze("geändert" if geaendert else "bereit",
                    ("Einstellungen geändert: 'Berechnen' drücken." if geaendert else "Anzeige passt zu den Einstellungen.")+hinweis)

    async def async_optimierung_uebernehmen(self) -> None:
        """Modi auf optimiert setzen (Heizstab aus, Netzladen an) und rechnen."""
        await self.async_einstellen("wp_modus", "optimiert")
        if self.status != "Fehler":
            await self.async_berechnen()

    async def async_berechnen(self) -> None:
        """Szenario rechnen lassen. Läuft schon eine Rechnung, nur eine Meldung; danach Sollwerte holen."""
        if self._lock.locked():
            self._setze(self.status, "Es läuft bereits eine Rechnung; bitte warten.")
            return
        async with self._lock:
            self._setze("rechnet", "Referenz, Regeln und Optimierung werden gerechnet …")
            try:
                ergebnis = await self._anfrage("/szenario", {"einstellungen": self.einstellungen})
            except DienstFehler as exc:
                self._setze("Fehler", str(exc))
                return
            self.bild = base64.b64decode(ergebnis.pop("bild"))
            self.bild_zeit = dt_util.utcnow()
            self.ergebnis = ergebnis
            aktuell = ergebnis["einstellungen"] == self.einstellungen
            self._setze("bereit" if aktuell else "geändert",
                        f"Berechnet um {dt_util.now():%H:%M} Uhr, aktive Auswahl: {ergebnis['aktiv']}."
                        +("" if aktuell else " Einstellungen inzwischen geändert: erneut 'Berechnen' drücken."))
        await self.async_sollwerte()

    async def async_sollwerte(self, _jetzt=None) -> None:
        """Sollwerte der aktiven Auswahl für Wochentag und Uhrzeit von jetzt (Modellwoche 2025)."""
        if self.ergebnis is None or self._lock.locked():
            return
        try:
            self.sollwerte = await self._anfrage("/sollwert", {"einstellungen": self.ergebnis["einstellungen"],
                                                               "jetzt": dt_util.now().isoformat()})
        except DienstFehler as exc:
            self.sollwerte = None
            _LOGGER.warning("Sollwerte nicht verfügbar: %s", exc)
        for zuhoerer in list(self._zuhoerer):
            zuhoerer()
