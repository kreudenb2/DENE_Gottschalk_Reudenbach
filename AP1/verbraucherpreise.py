"""Strommix und Verbraucherpreise vergleichen. Start im Projektordner: python AP1/verbraucherpreise.py

Aufgabe: Strommix 2025 und 2045 als Anteile [%] und den Haushaltsstrompreis aus seinen Bestandteilen berechnen:
netto [ct/kWh] als Summe, plus 19 % USt, mal 8800 kWh/a ergibt die Jahreskosten [€].
Platz im Ablauf: AP1, eigenständig, nutzt das Paket dene nicht.
Teile: Eingabedaten, Summen und Anteile, Preisrechnung, deutsch() für die Anzeige,
Grafik ergebnisse/grafiken/ap1_verbraucherpreise.png.
"""

from pathlib import Path
import matplotlib.pyplot as plt


# --- Eingabedaten ---
# Übertragen aus Datenbasis_MK_KI(3).xlsx, Strommixszenarien!A2:A11, D2:D11 und F2:F11.
# stromerzeugung ist eine Liste mit Dreier-Tupeln:
# Name der Technologie, Erzeugung 2025 in TWh, Erzeugung 2045 in TWh.
# INPUT: Stromerzeugung je Technologie 2025 und 2045 [TWh]
stromerzeugung = [
    ("Steinkohle",    26.70,   0.0),
    ("Braunkohle",    67.22,   0.0),
    ("Erdgas",        52.42,   0.0),
    ("Wind an Land", 105.86, 431.0),
    ("Wind auf See",  26.10, 252.9),
    ("Photovoltaik",  70.60, 373.2),
    ("Biomasse",      35.98,   9.0),
    ("Laufwasser",    16.50,  16.1),
    ("Kernenergie",    0.00,   0.0),
    ("Sonstige",      18.12,  38.9),
]

# Quelle: Netzentgeltberechnung!B43:C51, Nettobestandteile in ct/kWh.
# preisbestandteile enthält Dreier-Tupel aus Name, Wert 2025 und Wert 2045.
# INPUT: Netto-Preisbestandteile 2025 und 2045 [ct/kWh]
preisbestandteile = [
    ("Energiebeschaffung",    11.39, 10.258),
    ("Vertrieb und Marge",     4.45,  4.45),
    ("Nettonetzentgelt",      11.02, 11.02),
    ("Messstellenbetrieb",     0.48,  0.48),
    ("Konzessionsabgabe",      1.60,  1.60),
    ("KWKG-Umlage",            0.28,  0.28),
    ("Besondere Netznutzung",  1.56,  1.56),
    ("Offshore-Netzumlage",    0.82,  0.82),
    ("Stromsteuer",            2.05,  2.05),
]
# INPUT: Jahresverbrauch [kWh/a]
jahresverbrauch_kwh = 8800
# INPUT: Umsatzsteuersatz [-]
umsatzsteuersatz = 0.19

# Die Großhandelsannahme steckt bereits in der Energiebeschaffung.
# Diese Werte dienen nur der Erklärung und werden nicht noch einmal eingerechnet.
# INPUT: Großhandelspreis 2025, nur zur Erläuterung [€/MWh]
grosshandel_2025_eur_mwh = 89.32
# INPUT: Großhandelspreis 2045, nur zur Erläuterung [€/MWh]
grosshandel_2045_eur_mwh = 78.00


# --- Berechnung ---
# Beide Jahressummen starten bei 0.0 TWh.
erzeugung_2025_twh = 0.0
erzeugung_2045_twh = 0.0

# Die Schleife verteilt jedes Tupel auf drei Variablen, zum Beispiel:
# technologie = „Wind an Land“, menge_2025_twh = 105.86, menge_2045_twh = 431.0.
for technologie, menge_2025_twh, menge_2045_twh in stromerzeugung:
    # Für jedes Jahr kommt die Erzeugung dieser Technologie zur Summe dazu.
    erzeugung_2025_twh = erzeugung_2025_twh + menge_2025_twh
    erzeugung_2045_twh = erzeugung_2045_twh + menge_2045_twh

# Beide Jahressummen müssen positiv sein.
# Ist mindestens eine Summe kleiner oder gleich 0, bricht das Programm hier ab.
if erzeugung_2025_twh <= 0 or erzeugung_2045_twh <= 0:
    raise ValueError("Die berücksichtigte Stromerzeugung muss je Jahr positiv sein.")

strommix_anteile = []
for technologie, menge_2025_twh, menge_2045_twh in stromerzeugung:
    # Erzeugung der Technologie ÷ Jahressumme × 100 ergibt ihren Anteil in Prozent.
    anteil_2025_prozent = menge_2025_twh / erzeugung_2025_twh * 100
    anteil_2045_prozent = menge_2045_twh / erzeugung_2045_twh * 100
    strommix_anteile.append((technologie, anteil_2025_prozent, anteil_2045_prozent))

# Die Nettopreise starten bei 0.0 ct/kWh.
nettopreis_2025_ct_kwh = 0.0
nettopreis_2045_ct_kwh = 0.0

# Die Schleife addiert die Preisbestandteile für jedes Jahr zum Nettopreis.
for bestandteil, preis_2025_ct_kwh, preis_2045_ct_kwh in preisbestandteile:
    nettopreis_2025_ct_kwh = nettopreis_2025_ct_kwh + preis_2025_ct_kwh
    nettopreis_2045_ct_kwh = nettopreis_2045_ct_kwh + preis_2045_ct_kwh

# Die Umsatzsteuer wird für jedes Jahr auf den Nettopreis berechnet.
umsatzsteuer_2025_ct_kwh = nettopreis_2025_ct_kwh * umsatzsteuersatz
umsatzsteuer_2045_ct_kwh = nettopreis_2045_ct_kwh * umsatzsteuersatz

# Nettopreis plus Umsatzsteuer ergibt den Bruttopreis in ct/kWh.
bruttopreis_2025_ct_kwh = nettopreis_2025_ct_kwh + umsatzsteuer_2025_ct_kwh
bruttopreis_2045_ct_kwh = nettopreis_2045_ct_kwh + umsatzsteuer_2045_ct_kwh

# Bruttopreis in ct/kWh × Jahresverbrauch in kWh ergibt die Jahreskosten in Cent.
# Durch 100 geteilt wird daraus der Betrag in Euro.
jahreskosten_2025_eur = bruttopreis_2025_ct_kwh * jahresverbrauch_kwh / 100
jahreskosten_2045_eur = bruttopreis_2045_ct_kwh * jahresverbrauch_kwh / 100

# Diese Variablen sammeln je Jahr Messstellenbetrieb, Konzessionsabgabe,
# KWKG-Umlage, besondere Netznutzung, Offshore-Netzumlage und Stromsteuer.
# Die Summe startet für jedes Jahr bei 0 ct/kWh.
weitere_2025_ct_kwh = 0.0
weitere_2045_ct_kwh = 0.0

# preisbestandteile[3:] beginnt beim vierten Eintrag, dem Messstellenbetrieb.
# In jedem Durchlauf kommt der Betrag zur Summe des passenden Jahres hinzu.
# Mit den aktuellen Werten ergeben sich in beiden Jahren 6,79 ct/kWh.
for bestandteil, preis_2025_ct_kwh, preis_2045_ct_kwh in preisbestandteile[3:]:
    weitere_2025_ct_kwh = weitere_2025_ct_kwh + preis_2025_ct_kwh
    weitere_2045_ct_kwh = weitere_2045_ct_kwh + preis_2045_ct_kwh

# Diese Liste bestimmt die fünf farbigen Abschnitte je Preisbalken.
# preisbestandteile[:3] übernimmt Energiebeschaffung, Vertrieb und Marge
# sowie Nettonetzentgelt einzeln.
# + [...] hängt die Gruppe „Messung, Abgaben und Stromsteuer“ und die Umsatzsteuer an.
# Jeder Eintrag enthält den Gruppennamen sowie den Wert für 2025 und 2045.
preisgruppen = preisbestandteile[:3] + [
    ("Messung, Abgaben und Stromsteuer", weitere_2025_ct_kwh, weitere_2045_ct_kwh),
    ("Umsatzsteuer", umsatzsteuer_2025_ct_kwh, umsatzsteuer_2045_ct_kwh),
]
# bruttopreise_ct_kwh liefert die berechneten Bruttopreise für die Beschriftung über den Balken.
bruttopreise_ct_kwh = [bruttopreis_2025_ct_kwh, bruttopreis_2045_ct_kwh]
# jahreskosten_eur liefert die berechneten Jahreskosten für die Beschriftung über den Balken.
jahreskosten_eur = [jahreskosten_2025_eur, jahreskosten_2045_eur]


# deutsch() formatiert nur den Text für die Anzeige; der Zahlenwert bleibt gleich.
def deutsch(wert):
    """Nur für die Anzeige: zwei Nachkommastellen, Dezimalkomma, Tausenderpunkt."""
    text = f"{wert:,.2f}"
    text = text.replace(",", "X")
    text = text.replace(".", ",")
    return text.replace("X", ".")


print(f"Erzeugung 2025: {erzeugung_2025_twh:g} TWh; 2045: {erzeugung_2045_twh:g} TWh")
# zip() ordnet Jahr, Bruttopreis und Jahreskosten desselben Falls einander zu.
for jahr, bruttopreis_ct_kwh, kosten_eur in zip([2025, 2045], bruttopreise_ct_kwh, jahreskosten_eur):
    print(f"{jahr}: {deutsch(bruttopreis_ct_kwh)} ct/kWh; {deutsch(kosten_eur)} €/Jahr")
print(f"Großhandelsannahme: {grosshandel_2025_eur_mwh:g} auf {grosshandel_2045_eur_mwh:g} €/MWh; bereits in Energiebeschaffung enthalten.")


# --- Grafik ---
# plt.subplots() erstellt die Gesamtgrafik fig mit 13 × 8 Zoll.
# 1, 2 bedeutet: eine Zeile mit zwei Zeichenflächen nebeneinander, ax_mix und ax_preis.
fig, (ax_mix, ax_preis) = plt.subplots(1, 2, figsize=(13, 8))

# subplots_adjust() legt die Ränder fest: oben Platz für Titel, unten für Legenden und Fußnoten.
# wspace=0.30 setzt den Abstand dazwischen auf 30 % der mittleren Zeichenflächenbreite.
fig.subplots_adjust(left=0.07, right=0.97, top=0.79, bottom=0.40, wspace=0.30)
fig.suptitle("Strommix und Verbraucherpreise", fontsize=20, fontweight="bold", y=0.96)
fig.text(0.5, 0.90, f"Referenz 2025 und Modellrechnung 2045 · {jahresverbrauch_kwh:g} kWh/Jahr", ha="center")

mix_jahresnamen = ["2025\nReferenz", "2045\nNEP-Szenario B"]
preis_jahresnamen = ["2025\nReferenz", "2045\nModellrechnung"]
stapelhoehe_2025_prozent = 0.0
stapelhoehe_2045_prozent = 0.0

# Pro Durchgang zeichnet die Schleife eine Technologie für beide Jahre.
for technologie, anteil_2025_prozent, anteil_2045_prozent in strommix_anteile:
    anteile_prozent = [anteil_2025_prozent, anteil_2045_prozent]

    # bottom enthält für jedes Jahr die bisherige Stapelhöhe in Prozent.
    bottom = [stapelhoehe_2025_prozent, stapelhoehe_2045_prozent]
    # Ein bar()-Aufruf zeichnet beide Jahresanteile in derselben automatischen Farbe.
    ax_mix.bar(mix_jahresnamen, anteile_prozent, bottom=bottom, width=0.52, label=technologie)

    # Der neue Anteil erhöht die Stapelhöhe für die nächste Technologie.
    stapelhoehe_2025_prozent = stapelhoehe_2025_prozent + anteil_2025_prozent
    stapelhoehe_2045_prozent = stapelhoehe_2045_prozent + anteil_2045_prozent

ax_mix.set_title("Anteile an der berücksichtigten\nStromerzeugung")
ax_mix.set_ylabel("Anteil [%]")
ax_mix.set_ylim(0, 100)
# bbox_to_anchor=(0.5, -0.22) setzt den Anker mittig unter die Zeichenfläche.
# loc="upper center" legt die obere Mitte der Legende auf diesen Punkt.
ax_mix.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncols=2, fontsize=9, frameon=False)

stapelhoehe_2025_ct_kwh = 0.0
stapelhoehe_2045_ct_kwh = 0.0

# Rechts stapelt die Schleife die Preisgruppen genauso, diesmal in ct/kWh.
for gruppe, preis_2025_ct_kwh, preis_2045_ct_kwh in preisgruppen:
    preise_ct_kwh = [preis_2025_ct_kwh, preis_2045_ct_kwh]
    # bottom enthält die bisherige Stapelhöhe für jedes Jahr in ct/kWh.
    bottom = [stapelhoehe_2025_ct_kwh, stapelhoehe_2045_ct_kwh]
    ax_preis.bar(preis_jahresnamen, preise_ct_kwh, bottom=bottom, width=0.52, label=gruppe)

    # Nach dem Zeichnen wird die Preisgruppe zur jeweiligen Stapelhöhe addiert.
    stapelhoehe_2025_ct_kwh = stapelhoehe_2025_ct_kwh + preis_2025_ct_kwh
    stapelhoehe_2045_ct_kwh = stapelhoehe_2045_ct_kwh + preis_2045_ct_kwh

# zip() verbindet auch hier Jahr, Bruttopreis und Jahreskosten desselben Falls.
for jahr, bruttopreis_ct_kwh, kosten_eur in zip(preis_jahresnamen, bruttopreise_ct_kwh, jahreskosten_eur):
    beschriftung = f"{deutsch(bruttopreis_ct_kwh)} ct/kWh\n{deutsch(kosten_eur)} €/Jahr"

    # annotate() verankert den Text am oberen Balkenende bei bruttopreis_ct_kwh.
    # offset points verschiebt ihn um fünf typografische Punkte nach oben.
    ax_preis.annotate(beschriftung, (jahr, bruttopreis_ct_kwh), xytext=(0, 5),
                      textcoords="offset points", ha="center", fontsize=10)

ax_preis.set_title("Verbraucherpreis brutto")
ax_preis.set_ylabel("Preis [ct/kWh]")
ax_preis.set_ylim(0, max(bruttopreise_ct_kwh) * 1.25)
# Auch diese Legende sitzt durch bbox_to_anchor mittig unter ihrer Zeichenfläche.
ax_preis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), fontsize=9, frameon=False)
# Beide Zeichenflächen bekommen horizontale Hilfslinien hinter den Balken.
for ax in (ax_mix, ax_preis):
    ax.grid(axis="y", alpha=0.22)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)

fig.text(0.07, 0.10, "Strommix: Fraunhofer ISE (2025), NEP-Szenario B (2045); normiert auf die berücksichtigten TWh.", fontsize=10)
fig.text(0.07, 0.065, f"Preis 2045: Modellrechnung auf Preisbasis 2025; externe Großhandelsannahme von Prognos: {deutsch(grosshandel_2045_eur_mwh)} €/MWh.", fontsize=10)
fig.text(0.07, 0.03, "Eingabewerte: Datenbasis_MK_KI(3).xlsx, Strommixszenarien und Netzentgeltberechnung.", fontsize=10)

# Die PNG landet als ap1_verbraucherpreise.png in ergebnisse/grafiken/.
grafik_pfad = Path(__file__).resolve().parent.parent / "ergebnisse" / "grafiken" / ("ap1_" + Path(__file__).stem + ".png")
grafik_pfad.parent.mkdir(parents=True, exist_ok=True)
# savefig() speichert die Gesamtgrafik als PNG an diesem Pfad.
fig.savefig(grafik_pfad, dpi=220)
plt.close(fig)
print(f"Grafik gespeichert: {grafik_pfad}")
