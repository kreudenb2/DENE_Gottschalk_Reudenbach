"""Maschinenlesbare Übergabe und technischer Bericht für die Word-Dokumentation."""
import json
from datetime import date, datetime
from pathlib import Path
import numpy as np
import pandas as pd

SOURCES = {
    "wpuq": "https://doi.org/10.5281/zenodo.5642902",
    "htw": "https://solar.htw-berlin.de/studien/stromspeicher-inspektion-2026/",
    "ise": "https://www.ise.fraunhofer.de/de/forschungsprojekte/wp-qs-im-bestand.html",
    "ise_boundary": "https://www.ise.fraunhofer.de/content/dam/ise/de/documents/projekte/WP-QS_Schlussbericht.pdf#page=68",
    "adac": "https://www.adac.de/rund-ums-fahrzeug/autokatalog/marken-modelle/vw/vw-id-3/",
    "mid": "https://www.bmv.de/SharedDocs/DE/Anlage/G/mid-2023-ergebnisbericht.pdf?__blob=publicationFile#page=89",
    "saena": "https://www.saena.de/download/broschueren/BEE_Leitfaden_Photovoltaik.pdf#page=42",
}


def clean_json(value):
    if isinstance(value, dict):
        return {str(k): clean_json(v) for k,v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [clean_json(v) for v in value]
    if value is None or value is pd.NaT or value is pd.NA:
        return None
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (datetime, date, pd.Timestamp)):
        return value.isoformat()
    return value


def write_json(path, value):
    Path(path).write_text(json.dumps(clean_json(value), ensure_ascii=False, indent=2, allow_nan=False)+"\n",encoding="utf-8")


def csv(df,path,index=True):
    df.to_csv(path,index=index,encoding="utf-8-sig",float_format="%.12g")


def markdown_table(df):
    def cell(x):
        if isinstance(x,float):
            return f"{x:.4f}" if np.isfinite(x) else "–"
        return str(x).replace("|","/").replace("\n"," ")
    rows=["| " + " | ".join(map(str,df.columns)) + " |", "| " + " | ".join(["---"]*len(df.columns))+" |"]
    rows += ["| " + " | ".join(cell(x) for x in row) + " |" for row in df.itertuples(index=False,name=None)]
    return "\n".join(rows)


def write_checks(output, checks, name):
    write_json(output/(name+".json"),checks.rows)
    csv(pd.DataFrame(checks.rows),output/(name+".csv"),index=False)
    (output/(name+".md")).write_text(f"# {name}\n\n"+markdown_table(pd.DataFrame(checks.rows))+"\n",encoding="utf-8")


def reference_comparisons(config, metrics):
    b,t,e=config["battery"],config["rod"],config["ev"]
    rows=[]
    def add(name,result,reference,source,interpretation):
        numeric=isinstance(reference,(int,float))
        rows.append({"comparison":name,"result":result,"reference":reference,"deviation":result-reference if numeric else None,
                     "source":source,"interpretation":interpretation})
    add("Batterie nutzbare kWh",b["capacity_kwh"],7,SOURCES["htw"],"A1-Referenz des Datenlogbuchs; konstante Kapazität ohne Alterung.")
    add("Batterie Entladegrenze kW",b["discharge_kw"],4.6,SOURCES["htw"],"Ladegrenze symmetrisch modelliert; kein lastabhängiges Wechselrichtermodell.")
    add("Batterie AC-Rundlaufwirkungsgrad",b["eta_charge"]*b["eta_discharge"],.9,"Datenlogbuch / Modellannahme",
        "Separat vom HTW-SPI A1 = 93,2 % (5-kW-Referenz). SPI bewertet das Gesamtsystem und ist kein Rundlaufwirkungsgrad.")
    add("EV Zählerenergie kWh/a",e["km_year"]*e["meter_kwh_per_100km"]/100*e["home_share"],1630,SOURCES["adac"],"16,3 kWh/100 km enthalten Ladeaufwand. Keine erneute Verlustaufschlagung.")
    add("EV Strecke km/Tag",e["km_year"]/365,26.2,SOURCES["mid"],"MiD 2023 mittlere tägliche Fahrleistung pro Auto; stichtagsbezogen, nicht gleich geschätzter Jahresfahrleistung. Ladezeiten sind Modellannahme.")
    for stage,m in metrics.items():
        if m["jaz_generator_including_rod"] is not None:
            add(stage+" Erzeugerarbeitszahl",m["jaz_generator_including_rod"],3.4,SOURCES["ise"],
                "Feld 2024: Luft/Wasser 2,6–4,9. Vergleich vor Speicherverlusten, einschließlich Heizstab. COP als effektive Erzeugerkennlinie angenommen; Abtauung/Standby nur pauschal in Kennlinie, keine vollständige Feldvalidierung.")
    return rows


def technical_report(output, data, config, metrics, comparisons, checks, coefficient):
    table=pd.DataFrame.from_dict(metrics,orient="index")
    selected=table[["load_kwh","pv_kwh","grid_import_kwh","grid_export_kwh","self_consumption_ratio","self_sufficiency_ratio","grid_import_kw_max"]].reset_index(names="Stufe")
    selected.columns=["Stufe","Verbrauch kWh","PV kWh","Netzbezug kWh","Einspeisung kWh","Eigenverbrauch Anteil","Autarkie Anteil","Netzspitze kW"]
    invalid=[r for r in checks if r["status"]!="pass"]
    hp=config["heat_pump"]
    comp=pd.DataFrame(comparisons)
    maes=comp.loc[comp.comparison.str.contains("daily_MAE_kwh"),["comparison","result"]]
    monthly=comp.loc[comp.comparison.str.contains("h25_kwh Monatsanteil")].copy()
    largest=monthly.loc[monthly.deviation.abs().idxmax()]
    q=data.quarter
    peaks=[]
    for key in ("household_kwh","h25_kwh","h0_kwh"):
        stamp=q[key].idxmax()
        peaks.append({"Profil":key,"Spitze kW":q.loc[stamp,key]/.25,"Ortszeit":stamp.tz_convert("Europe/Berlin").isoformat()})
    pv_actual=q.pv_kwh_kwp.sum()
    pv_reference=data.daily_source.pvgis_kwh_kwp.sum()
    pv_days=pd.read_csv(output/"pv_unusual_days.csv")
    flagged=int(pv_days.pv_replaced_intervals.gt(0).sum())
    text=f'''# DeNe – technischer Bericht AP2 bis AP4

Status: {len(checks)} Prüfungen, {len(invalid)} nicht bestanden. Alle Werte beziehen sich auf das Modelljahr 2025.
**{"BEISPIELPARAMETER / MODELLANNAHMEN – keine vermessene Gebäudeauslegung" if config["example_assumptions"] else "Benutzerkonfiguration; physikalische Modellgrenzen gelten weiterhin"}. Eingabedaten sind die importierte Arbeitsmappe, keine synthetischen Testreihen.

## Datenzugriff und Herkunft

Datei: `{data.metadata["filename"]}`. SHA-256: `{data.metadata["sha256"]}`.
Tatsächlicher Zugriffsweg: `{data.metadata["access_route"]}`; lokaler Snapshot siehe `input_metadata.json`.
SharePoint-Herkunftslink: {config["source"]["sharepoint_url"] or "nicht bereitgestellt; Hochschulanmeldung nicht verfügbar"}.
Die Quelle wurde ausschließlich gelesen; Ergebnisdateien liegen separat.

Modelljahr **2025**: Lastform **WPuQ Version 2.0, Messjahr 2020**, `2020_data_15min.hdf5`, **SFH20 / HOUSEHOLD**, 35.136 Viertelstunden im UTC-Messjahr.
Spotpreisjahr **2025**, Wetterjahr **2025** (DWD Köln/Bonn; PVGIS-Vergleich 2025).
Die in der Mappe zugeordneten Werte werden übernommen und nicht zeitlich neu verschoben.
Datenlogbuch Zeilen 58–64 und alle 365 Zuordnungen sind in `provenance.json` und `reference_day_mapping.csv` exportiert.
Geprüft sind dokumentierte Herkunft, Zuordnungsbeispiele und Quelltageslängen; der HDF5-Rohdatensatz wurde nicht erneut abgeglichen. Quelle: [WPuQ]({SOURCES["wpuq"]}).

## AP2 und AP3

UTC ist der technische Schlüssel. Ortsdatum wird über Europe/Berlin abgeleitet. Sommer-/Winterzeit ergeben 92/100 Intervalle; der Zeitabstand bleibt 15 Minuten.
Die separate Jahreswertezeile ist kein 366. Tag. Tagesenergien werden unabhängig summiert, Temperaturen zeitgewichtet aus gleich langen Intervallen gemittelt.
Negative und Nullpreise sind gültig; fehlende Werte werden separat geprüft. Der Stundenproduktnachweis prüft Raster und vier gleiche Werte, nicht die externe Rohpreisdatei.

WPuQ ist reine Haushaltslast; H25 der primäre, H0 der ergänzende Formvergleich. Alle haben vorgegeben 3.800 kWh/a.
`comparisons.csv` enthält Tages-MAE, Monatsanteile in Prozentpunkten und Referenzbewertungen; `load_peaks.csv`, Saison-/Tagtypmittel und Tagesgangtabellen ergänzen die Beurteilung.
Die Tages-MAE beträgt im aktuellen Lauf:

{markdown_table(maes.rename(columns={"comparison":"Vergleich","result":"MAE kWh/Tag"}))}

Größte absolute H25-Monatsanteilsabweichung: **{largest['comparison']}**, **{largest['deviation']:+.3f} Prozentpunkte** (H25 minus WPuQ).
Die Viertelstundenspitzen zeigen deutlich die Glättung der Gruppenprofile:

{markdown_table(pd.DataFrame(peaks))}

Ein einzelner Haushalt hat nicht gleichzeitig alle Nutzungen einer Gruppe: ausgeprägte Spitzen und Tagesabweichungen gegenüber geglätteten BDEW-Profilen sind plausibel. Gleiche Jahressummen belegen keine Formtreue.

PV wird bei 1 kWp, 35° und Südausrichtung verglichen. DWD-basierte Umrechnung und PVGIS sind zwei Modellketten; ihre Differenz ist kein Messfehlernachweis.
`pv_unusual_days.csv` zeigt die zehn größten Tagesdifferenzen samt Ersatzintervallen. Ersatzwerte können Auffälligkeiten erklären; eine Kausalität wird nicht aus dem Kennzeichen allein abgeleitet.
Aktueller Jahresvergleich: **{pv_actual:.2f} gegenüber {pv_reference:.2f} kWh/kWp**, Differenz **{pv_actual-pv_reference:+.2f} kWh/kWp ({100*(pv_actual/pv_reference-1):+.2f} %)**.
Von den zehn auffälligsten Tagen enthalten **{flagged}** PV-Ergänzungen. Zusätzlich zeigt `pv_replacement_detail` den Tag mit der größten Differenz innerhalb der ergänzten Tage.
Details markieren PV- und Temperaturergänzungen. In den 80 PVGIS-Ersatzintervallen bleiben Strahlungswerte leer; PV-Ertrag und Temperatur sind vollständig.

## Ergebnisse

{markdown_table(selected)}

Alle Jahresenergien, Spitzenzeitpunkte mit UTC und Ortszeit sowie Änderungen gegenüber Vorstufe und AP3 stehen in `scenario_metrics.csv`/`.json`.

Eigenverbrauchsquote = (PV − Einspeisung) / PV. Sie enthält Speicherverluste und gegebenenfalls PV-Energie im Endbestand.
Autarkie = 1 − Netzbezug / Verbrauch; Verbrauch = Haushalt + WP + EV + Heizstab, ohne Batterieladeenergie.
Zusätzlich nützlicher PV-Anteil = (PV-Direktverbrauch + Batterieausgang) / PV. Bei PV = 0 sind die PV-Quoten nicht definiert (`null`).
Spitzenleistung ist Intervallenergie / 0,25 h, keine momentane Einschaltspitze. Bei Gleichstand wird der erste Zeitpunkt ausgewiesen.

## Parametrisierung und Betriebsregeln

PV: {config["pv"]["kwp"]} kWp als Beispiel für ein EFH; Skalierung des vorhandenen bereinigten Ertrags. Kein zusätzliches Wechselrichter-Clipping, keine neue Strahlungsmodellierung.
Batterie: nutzbarer DC-Inhalt {config["battery"]["capacity_kwh"]} kWh; AC-Lade-/Entladegrenzen {config["battery"]["charge_kw"]}/{config["battery"]["discharge_kw"]} kW.
Start leer; Wirkungsgrade je Richtung separat in `parameters.json`. PV deckt zuerst die elektrische Last, dann lädt die Batterie. Restlast wird aus der Batterie gedeckt; Netz deckt den Rest.
Kein Netzladen, keine Selbstentladung/Alterung, keine Mindestleistung. Endzustand frei und vollständig berichtet; keine künstliche Entleerung am Jahresende.
90 % Rundlaufwirkungsgrad ist eine Annahme. Der HTW-SPI (A1 laut Datenlogbuch 93,2 % im 5-kW-Referenzfall) ist eine andere, systembezogene Kennzahl. [HTW]({SOURCES["htw"]}).

WP: Raumwärme = max({hp["indoor_c"]} °C − Außentemperatur, 0) × 0,25 h × Wärmeverlustkoeffizient, nur unter der Heizgrenze {hp["heat_limit_c"]} °C.
Berechneter Koeffizient: **{coefficient:.6f} kW/K**. COP wird linear interpoliert, außerhalb der Stützstellen konstant begrenzt.
Der AP1-Ansatz **{hp["target_electric_kwh"]:.0f} kWh/a** skaliert den Raumwärmefaktor im WP-Fall ausschließlich für Raumwärme; der Wert ist eine neue Szenarioannahme für diese Systemgrenze. In den Folgestufen bleibt der Wärmebedarf gleich; insbesondere wird nach Heizstabzugabe nicht nachskaliert.
Die Kennlinie ist eine effektive Erzeugerannahme einschließlich pauschal angenommener Hilfsaufwände; Taktung, Abtauung, Vorlauftemperatur und Gebäude-Speichermasse sind nicht separat dynamisch modelliert.
Die Leistungsgrenze führt bei Verletzung zum Abbruch, nicht zu verschwundenem Wärmebedarf.
Erzeugerarbeitszahl = (WP-Wärme + Heizstabwärme) / (WP-Strom + Heizstabstrom), gemessen vor dem Speicher; zusätzlich werden WP allein und Nutzwärmequotient ausgegeben.
Vergleich [Fraunhofer ISE WP-QS]({SOURCES["ise"]}): Luft/Wasser-Feldwerte 2024 2,6–4,9, Mittel 3,4. Heizstab ist in der Erzeugergrenze enthalten; das ISE-Feld umfasst dagegen auch Trinkwasserbereitung und ist deshalb nur ein eingeschränkt vergleichbarer Orientierungswert; Speicherverluste werden nicht von erzeugter Wärme abgezogen. Wegen pauschaler COP-Annahme ist dies eine Plausibilisierung, keine Feldvalidierung. [Bilanzgrenzen]({SOURCES["ise_boundary"]}).

EV: deterministischer Tagesfahrplan mit werktäglichem Gewicht {config["ev"]["weekday_weight"]} und Wochenende {config["ev"]["weekend_weight"]}, auf {config["ev"]["km_year"]:.0f} km/a normiert (konfigurierbar).
Abfahrt {config["ev"]["departure_hour"]} Uhr, Ankunft {config["ev"]["arrival_hour"]} Uhr Ortszeit; Ladefenster von Ankunft bis nächster Abfahrt. Ladung unmittelbar nach Ankunft bis Bedarf gedeckt.
Fahrten und Zählerenergie sind in `ev_trips.csv` dokumentiert. Es wird **kein Fahrzeug-SoC** behauptet: ein zu erfüllender Zählerenergiebedarf wird geführt und vor jeder Abfahrt geprüft. Ein unzureichendes Ladefenster oder Restbedarf am Jahresende führt zum Abbruch.
ADAC-Verbrauch {config["ev"]["meter_kwh_per_100km"]} kWh/100 km enthält bereits Ladeverluste; keine erneute Wirkungsgradkorrektur. [ADAC]({SOURCES["adac"]}).
MiD liefert den Gruppenvergleich, nicht den individuellen Fahrplan. [MiD 2023]({SOURCES["mid"]}).

Heizstab: maximal {config["rod"]["power_kw"]} kW elektrisch, Wirkungsgrad {config["rod"]["eta"]}. Nur freigegebene Intervalle mit zeitgleichem Raumwärmebedarf und PV-Überschuss nach Batterieladung sind zulässig.
Zuerst wird der Betrieb mit vollständiger WP-Versorgung berechnet und die Batterie bedient. Der verbleibende Überschuss S begrenzt den zusätzlichen Strombedarf x × (1 − eta/COP) des Heizstabeinsatzes. Zusätzlich gelten x ≤ P_max × 0,25 h und eta × x ≤ Raumwärmebedarf.
Die WP liefert danach nur Raumwärmebedarf − eta × x. Alle Netzflüsse werden aus der tatsächlichen Gesamtlast neu bilanziert. Bei COP = eta benötigt die Substitution keinen zusätzlichen Strom; die Regel verlangt trotzdem einen positiven Ausgangsüberschuss. Fehlende Wärme oder eine verletzte WP-Leistungsgrenze führen zum Abbruch.
Es gibt keinen thermischen Speicher, keine Wärmeentnahmeprofile und keine thermischen Anfangs-/Endzustände. Die gemeinsame Wärmebilanz lautet WP-Wärme + Heizstabwärme = Raumwärmebedarf in jedem Intervall.

Systemgrenze für Word: Das Hausmodell umfasst Haushaltsstrom, PV, elektrische Batterie, temperaturabhängige Raumwärme aus Wärmepumpe und elektrischem Zuheizer sowie EV-Heimladung. Trinkwarmwasser ist ausgeschlossen. Die WP-Stufe wird einmal auf 5.000 kWh elektrischen Jahresverbrauch kalibriert; der daraus abgeleitete Raumwärmebedarf bleibt in den Folgestufen unverändert. Der Heizstab ersetzt ausschließlich zeitgleiche WP-Wärme. Weder thermische Speicherung noch dynamische Raumtemperatur werden abgebildet.

## AP5 und AP6

`ap5_flexibility.json` enthält technische Grenzen. Die Viertelstunden-Datasets enthalten dieselbe UTC-Achse, Ladefenster, Zustände, Bedarfe und Preise für alle Stufen.
`ap6_tariff_template.json` trennt Bezugs-/Einspeisepreise, Arbeitspreise, Grundpreise, Rabatte und Messstellenkosten. Das Datenlogbuch einschließlich seiner Tarifgrundlagen wird separat unverändert exportiert.
Vor einer Kostenrechnung sind Bezugstarif, Messkonzept, §-14a-Modul und Einspeisevergütung pro PV-Szenario festzulegen. RheinNetz ersetzt dabei die nationale AP1-Netzentgeltkomponente; keine Doppelzählung.
Spotbewertung: kWh × EUR/MWh / 1000 = EUR. Sie allein ergibt keinen Haushaltstarif. AP4 führt keine Kostenrechnung und keine preis-/prognosebasierte Optimierung durch.

## Dateien und Reproduzierbarkeit

CSV: UTF-8 mit BOM, Komma als Feldtrenner, Punkt als Dezimalzeichen. UTC/Ortszeit mit Offset; Tagesdatum ohne Zeitzone.
`data_dictionary.json` beschreibt Einheiten und Aggregation. Prüfberichte in JSON/CSV/Markdown, Diagramme in PNG/SVG.
`run_manifest.json` hält Softwareversionen, Laufstatus und Dateiliste; nur ein erfolgreicher Lauf ist für die Ergebnisübergabe freigegeben.
'''
    (output/"technical_report.md").write_text(text,encoding="utf-8")


def handoff(output, data, config, sample):
    write_json(output/"parameters.json",config)
    write_json(output/"input_metadata.json",data.metadata)
    write_json(output/"provenance.json",data.provenance)
    write_json(output/"source_logbook.json",data.logbook)
    write_json(output/"reference_data.json",data.reference_rows)
    write_json(output/"annual_source_row.json",data.annual_source)
    write_json(output/"example_days.json",data.examples.to_dict("records"))
    csv(data.daily_source[["day_type","measurement_day","note"]],output/"reference_day_mapping.csv")
    write_json(output/"ap6_tariff_template.json",config["tariff"])
    dictionary={}
    for k in sample.columns:
        unit = "kWh/Intervall" if k.endswith("_kwh") else "kW" if k.endswith("_kw") else "Metadatum/Kennzeichen"
        agg = "sum" if k.endswith("_kwh") else "not aggregated"
        if "begin_kwh" in k or "end_kwh" in k:
            unit,agg="kWh Zustand", "first" if "begin" in k else "last"
        if k=="temperature_c": unit,agg="°C","mean"
        if k=="spot_eur_mwh": unit,agg="EUR/MWh","time-weighted mean"
        if k=="cop_space": unit,agg="kWh thermisch/kWh elektrisch","not aggregated"
        if k.endswith("_share"): unit,agg="Anteil am Jahr","sum"
        if k=="pv_kwh_kwp": unit,agg="kWh/kWp pro Intervall","sum"
        dictionary[k]={"unit":unit,"daily_aggregation":agg}
    write_json(output/"data_dictionary.json",dictionary)
