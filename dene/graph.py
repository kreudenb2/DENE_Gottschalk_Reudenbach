"""Optionaler Graph-Adapter: genehmigte delegierte Anmeldung, Token nur im RAM."""
import base64
import json
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse, urljoin
from uuid import UUID

GRAPH = "https://graph.microsoft.com/v1.0"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_bytes(url, token=None, opener=None):
    """Follow HTTPS redirects manually, removing bearer at the first redirect."""
    opener = opener or build_opener(NoRedirect())
    for hop in range(6):
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.username or parsed.password:
            raise ValueError("Download erlaubt ausschließlich HTTPS ohne URL-Anmeldedaten")
        headers = {}
        if token:
            if parsed.hostname != "graph.microsoft.com":
                raise ValueError("Bearer darf ausschließlich an Microsoft Graph gesendet werden")
            headers["Authorization"] = "Bearer " + token
        try:
            with opener.open(Request(url, headers=headers), timeout=60) as response:
                data = response.read(150 * 1024 * 1024 + 1)
                if len(data) > 150 * 1024 * 1024:
                    raise ValueError("Download überschreitet 150 MiB")
                return data
        except HTTPError as exc:
            if exc.code in (301,302,303,307,308) and exc.headers.get("Location"):
                url = urljoin(url, exc.headers["Location"])
                token = None
                continue
            # Never include preauthenticated URL, response body or token in exceptions/logs.
            raise ValueError(f"Graph/Download HTTP {exc.code}; Berechtigung und Freigabe prüfen, --xlsx als Rückfall nutzen") from None
        except (URLError, TimeoutError):
            raise ValueError("Graph-Download nicht erreichbar; --xlsx mit lokaler oder synchronisierter Datei verwenden") from None
    raise ValueError("Zu viele Download-Weiterleitungen")


def download(config, output):
    g=config["graph"]
    if not g["tenant_id"] or not g["client_id"]:
        raise ValueError("Keine genehmigte Graph-Anmeldung konfiguriert: Tenant-ID/Client-ID fehlen. Lokale Mappe über --xlsx verwenden.")
    try:
        UUID(g["tenant_id"]); UUID(g["client_id"])
    except (ValueError,TypeError):
        raise ValueError("Tenant-ID und Client-ID müssen UUIDs der freigegebenen Hochschul-App sein") from None
    if not g["drive_id"] or not g["item_id"]:
        if not (g["resolve_share"] and config["source"]["sharepoint_url"] and "Files.ReadWrite" in g["scopes"]):
            raise ValueError("Drive-/Item-ID fehlen. Shares-Auflösung benötigt separat freigegebenes Files.ReadWrite und resolve_share=true; sonst --xlsx verwenden.")
    elif "Files.Read" not in g["scopes"]:
        raise ValueError("Für bekannten Dateiinhalt bitte genehmigten delegierten Scope Files.Read konfigurieren")
    try:
        import msal
    except ImportError:
        raise ValueError("Optionaler Adapter benötigt msal: python -m pip install 'msal>=1.31,<2'. Alternativ --xlsx verwenden.") from None
    app=msal.PublicClientApplication(g["client_id"],authority="https://login.microsoftonline.com/"+g["tenant_id"])
    # Interactive browser login; default token cache remains in memory and is never serialized.
    result=app.acquire_token_interactive(scopes=g["scopes"])
    if "access_token" not in result:
        raise ValueError("Graph-Anmeldung nicht genehmigt oder abgebrochen; --xlsx mit lokalem Pfad verwenden")
    token=result.pop("access_token")
    drive,item=g["drive_id"],g["item_id"]
    if not drive or not item:
        url=config["source"]["sharepoint_url"]
        if urlparse(url).scheme != "https":
            raise ValueError("SharePoint-Herkunft muss HTTPS sein")
        encoded="u!"+base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
        info=json.loads(fetch_bytes(GRAPH+"/shares/"+encoded+"/driveItem",token))
        drive,item=info["parentReference"]["driveId"],info["id"]
    data=fetch_bytes(GRAPH+"/drives/"+quote(drive,safe="")+"/items/"+quote(item,safe="")+"/content",token)
    token=None
    target=Path(output)/"graph_download.xlsx"
    target.write_bytes(data)
    return target
