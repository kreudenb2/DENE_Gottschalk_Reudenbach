# Optionaler SharePoint-Zugriff

Im geprüften Lauf wird eine lokale Download-Kopie genutzt, da die Hochschule keine passende Graph-Anmeldung bereitstellt. OneDrive-Synchronisierung kann dieselbe Schnittstelle bedienen. [Microsoft: SharePoint-Dateien synchronisieren](https://support.microsoft.com/de-de/office/synchronisieren-von-sharepoint-und-teams-dateien-mit-ihrem-computer-6de9ede8-5b6e-4503-80b2-6190f3354a88).

Für einen späteren direkten Download ist `dene/graph.py` vorbereitet. Nur mit einer bereits freigegebenen öffentlichen Microsoft-Entra-Client-App der Hochschule verwenden. Diese muss interaktive delegierte Anmeldung mit lokalem Browser-Redirect unterstützen. Keine Client-Secrets, Passwörter oder Tokens in die Konfiguration eintragen.

1. Optionales Paket installieren: `python -m pip install 'msal>=1.31,<2'`.
2. In einer eigenen Konfigurationskopie `graph.tenant_id`, `graph.client_id`, `graph.drive_id`, `graph.item_id` eintragen; `source.sharepoint_url` als Herkunft ergänzen.
3. `graph.scopes: ["Files.Read"]` nur verwenden, wenn delegierte Leseberechtigung und Dateizugriff genehmigt sind.
4. Aufruf: `python -m dene --graph --config config.graph.json --output results_graph`. Mit zusätzlichem `--xlsx "…xlsx"` wird bei fehlender Anmeldung/Freigabe konkret auf die lokale Datei zurückgefallen.

Der bevorzugte Abruf ist `GET /drives/{drive-id}/items/{item-id}/content`. Graph antwortet gegebenenfalls mit einer bereits autorisierten Download-URL. Der Adapter folgt HTTPS-Weiterleitungen manuell und entfernt den Bearer-Token vor jedem Weiterleitungsabruf. Er sendet ihn ausschließlich an `graph.microsoft.com`. Download-URLs, Tokens und Authentifizierungsantworten werden nicht protokolliert. Der MSAL-Cache verbleibt nur im Arbeitsspeicher. [Microsoft Graph: Dateiinhalt herunterladen](https://learn.microsoft.com/en-us/graph/api/driveitem-get-content?view=graph-rest-1.0).

Wenn nur ein Freigabelink bekannt ist, benötigt die Auflösung über den Shares-Endpunkt laut Microsoft eigene Berechtigungen (delegiert mindestens `Files.ReadWrite`). Dies ist **nicht** durch `Files.Read` abgedeckt. Der Adapter verlangt dafür ausdrücklich `graph.resolve_share: true` und den bereits genehmigten Scope `Files.ReadWrite`; er erweitert keine Berechtigungen selbst. Bekannte Drive-/Item-IDs vermeiden diesen zusätzlichen Auflösungsschritt. [Microsoft Graph: Geteilte Elemente](https://learn.microsoft.com/en-us/graph/api/shares-get?view=graph-rest-1.0).

Die Anwendung speichert ausschließlich die heruntergeladene Arbeitsmappe und deren Snapshot. Der Import und alle AP2–AP4-Prüfungen sind danach identisch mit dem lokalen Weg. Kein erfolgreicher Livezugriff auf das Hochschul-SharePoint wurde behauptet; getestet sind fehlende Konfiguration, HTTPS-Beschränkung und Tokenentfernung bei Weiterleitungen.
