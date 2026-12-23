# Home Assistant für DeNe (AP8)

Home Assistant zeigt und bedient das Modell mit den Daten von 2025. Es werden keine Geräte gesteuert. Zwei Container: `dene-homeassistant` (Oberfläche, Port 8123 nur auf diesem Rechner) und `dene-rechner` (rechnet mit `dene/ha_schnittstelle.py`, nur im internen Docker-Netz).

Voraussetzung: Docker Desktop läuft, Port 8123 ist frei. Der Dienst liest die Mappe in `daten/` selbst und rechnet den AP4-Jahreslauf neu; gespeicherte Ergebnisse braucht er nicht.

## Start und Stopp

Im Ordner `homeassistant/`, unter Windows (PowerShell) und Mac (Terminal) gleich:

```bash
docker compose up -d --build     # starten; beim ersten Mal rund 2 Minuten
docker compose logs -f           # Log ansehen, Ende mit Strg+C
docker compose down              # stoppen; Einstellungen in config/.storage bleiben
```

Danach im Browser <http://localhost:8123> öffnen. Beim ersten Start legt man dort das Benutzerkonto an (bleibt lokal in `config/.storage`, nicht im Git). In der Seitenleiste **DeNe** wählen.

## Bedienung

1. Links die Einstellungen wählen: Woche, PV-Leistung (0 bis 15 kWp), Batterie (0 bis 15 kWh), Wärmepumpe, EV-Ladeprofil, Heizstab, Netzladen und Netzgrenze; Tarif und § 14a-Modul stehen rechts in der Karte „Preise“.
2. **Berechnen** drücken (links oben). Eine Rechnung dauert rund 1 s, die erste nach dem Start rund 5 s.
3. Mitte: Kosten der aktiven Auswahl, Einsparung gegenüber der Referenz, Netzbezug und Autarkie; darunter die drei Varianten im Vergleich (mit Netzspitze) und das Wochenbild (grau Referenz AP4, blau aktive Auswahl).
4. Rechts: Sollwerte der aktiven Auswahl für Wochentag und Uhrzeit von jetzt, abgebildet auf die Modellwoche 2025; darunter die Preise.
5. **Optimierung übernehmen** stellt Wärmepumpe und EV auf „optimiert“ und rechnet.

„optimiert“ gilt gemeinsam für Wärmepumpe, EV und Batterie, weil ein lineares Programm alle drei zusammen plant. Wird eines davon auf „optimiert“ gestellt, folgt das andere; der Heizstab geht aus, das Netzladen an. Ein Regelmodus, Heizstab an oder Netzladen aus führt beide zurück zu den Regeln. Die Netzgrenze wirkt nur auf die Optimierung. Nach jeder Änderung zeigt der Rechenstatus „geändert“, bis neu gerechnet wird.

## Fehlersuche

- Rechenstatus „Fehler“: Die Meldung steht links unter den Einstellungen, z. B. eine unlösbare Netzgrenze.
- `docker compose logs rechner` zeigt jede Anfrage, `docker compose logs homeassistant` Fehler der Integration.
- Läuft noch ein alter Container auf Port 8123: `docker ps` und ihn stoppen.

## Dateien

Versioniert sind `docker-compose.yml`, `config/configuration.yaml`, `config/dashboards/dene.yaml` und `config/custom_components/dene/`. Alles andere in `config/` erzeugt Home Assistant selbst; es steht in `.gitignore`.
