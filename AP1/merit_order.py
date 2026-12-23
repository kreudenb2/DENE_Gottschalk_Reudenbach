"""Merit Order für zwei Modellzeitpunkte. Start im Projektordner: python AP1/merit_order.py

Aufgabe: Kraftwerke nach Angebotspreis [€/MWh] sortieren und je Szenario (Winterabend, Sommermittag) die
verfügbare Leistung [GW] aufsummieren, bis die Nachfrage von 65 GW gedeckt ist. Das Gebot dieses letzten
Blocks ist der Modellpreis. Platz im Ablauf: AP1, eigenständig, nutzt das Paket dene nicht.
Teile: Eingabedaten, angebotspreis() als Sortierschlüssel, Schleife über die Szenarien, Grafik
ergebnisse/grafiken/ap1_merit_order.png.
"""

from pathlib import Path
import matplotlib.pyplot as plt


# --- Eingabedaten ---
# Übertragen aus Datenbasis_MK_KI(3).xlsx, Merit-Order-Prinzip!A5:D12, H5:H12 und C14.
# INPUT: Stromnachfrage [GW]
nachfrage_gw = 65
# Je Zeile: Energieträger, installiert [GW], Angebot [€/MWh], Winteranteil, Sommeranteil.
# INPUT: Kraftwerkspark (Energieträger, installiert [GW], Angebot [€/MWh], Winter-, Sommeranteil)
kraftwerke = [
    ("Photovoltaik (AC)", 107.8,   0, 0.00, 0.75),
    ("Wind an Land",       68.2,   0, 0.20, 0.10),
    ("Wind auf See",        9.7,   0, 0.40, 0.25),
    ("Wasserkraft",         5.4,  10, 0.50, 0.50),
    ("Biomasse",            9.0,  45, 0.70, 0.70),
    ("Braunkohle",         14.8,  65, 0.85, 0.85),
    ("Steinkohle",         15.2,  80, 0.85, 0.85),
    ("Erdgas",             35.3, 105, 0.85, 0.85),
]

# Tupelpositionen zählen ab 0: Winteranteil steht an Position 3, Sommeranteil an 4.
# Bei PV liest [3] also 0.00 und [4] 0.75. Die 3 und 4 wählen diese Felder aus.
# 105 und 0 sind die eingetragenen Excel-Kontrollpreise in €/MWh (Winter/Sommer).
# INPUT: Szenarien (Name, Spalte des Verfügbarkeitsanteils, Excel-Kontrollpreis [€/MWh])
szenarien = [("Winterabend", 3, 105), ("Sommermittag", 4, 0)]


# --- Berechnung ---
def angebotspreis(kraftwerk):
    """Das dritte Feld einer Zeile ist der Sortierschlüssel: Angebot in €/MWh."""
    # sorted() übergibt jeweils eine Kraftwerkszeile an diese Funktion.
    # [2] liest den vorhandenen Gebotspreis dieser Zeile; es berechnet keinen Preis.
    return kraftwerk[2]


# Günstige Gebote kommen zuerst. Bei Preisgleichheit bleibt die Tabellenreihenfolge.
kraftwerke_sortiert = sorted(kraftwerke, key=angebotspreis)
ergebnisse = []
groesste_leistung_gw = max(1, nachfrage_gw)

# Ein Durchlauf pro Szenario.
for szenario, anteil_spalte, kontrollpreis_eur_mwh in szenarien:
    # Listen, Summe und Preis starten neu, damit Winter und Sommer getrennt
    # berechnet werden und keine Werte des vorherigen Szenarios übernommen werden.
    angebotspreise_eur_mwh = []
    stufenkanten_gw = [0.0]
    kumulierte_leistung_gw = 0.0
    modellpreis_eur_mwh = None
    letzter_block = None

    # Ein Durchlauf pro Kraftwerk.
    for kraftwerk in kraftwerke_sortiert:
        name = kraftwerk[0]
        installierte_leistung_gw = kraftwerk[1]
        angebotspreis_eur_mwh = kraftwerk[2]
        verfuegbarer_anteil = kraftwerk[anteil_spalte]

        # 0.75 ist bereits der Anteil für 75 %: kein weiteres Teilen durch 100.
        verfuegbare_leistung_gw = installierte_leistung_gw * verfuegbarer_anteil

        # Filter für verfügbare Blöcke: Nur Leistung > 0 wird aufgenommen.
        # Beispielsweise wird PV mit 0 GW im Winter übersprungen.
        if verfuegbare_leistung_gw > 0:
            kumulierte_leistung_gw = kumulierte_leistung_gw + verfuegbare_leistung_gw
            angebotspreise_eur_mwh.append(angebotspreis_eur_mwh)

            # Jede neue Summe ist die rechte Kante eines Blocks. Zusammen mit
            # der Startkante 0 gibt es eine Kante mehr als Angebotspreise.
            stufenkanten_gw.append(kumulierte_leistung_gw)

            # Nur der erste Block, der die positive Nachfrage deckt, setzt den Preis.
            # is None bedeutet: „Preis steht noch nicht fest“.
            # Winter: vor Erdgas 52.02 GW, mit Erdgas 82.025 GW. Damit werden
            # die gefragten 65 GW erstmals erreicht: Erdgas setzt 105 €/MWh.
            if nachfrage_gw > 0 and modellpreis_eur_mwh is None and kumulierte_leistung_gw >= nachfrage_gw:
                modellpreis_eur_mwh = angebotspreis_eur_mwh
                letzter_block = name

    groesste_leistung_gw = max(groesste_leistung_gw, kumulierte_leistung_gw)
    ergebnisse.append((szenario, angebotspreise_eur_mwh, stufenkanten_gw, modellpreis_eur_mwh, letzter_block))
    print(f"{szenario}: {nachfrage_gw:g} GW, Modellpreis {modellpreis_eur_mwh} €/MWh, letzter Block: {letzter_block}")
    # Bei geänderten Eingaben können die bekannten Kontrollpreise abweichen.
    if modellpreis_eur_mwh != kontrollpreis_eur_mwh:
        print(f"Hinweis: Kontrollpreis der bekannten Fassung: {kontrollpreis_eur_mwh} €/MWh.")

print("Bei Preisgleichheit folgt die Zuordnung zum letzten Block der Tabellenreihenfolge.")


# --- Grafik ---
# fig umfasst die Gesamtgrafik; jede ax ist eine Zeichenfläche für ein Szenario.
# Zwei Diagramme nebeneinander erlauben den Vergleich. figsize ist in Zoll.
# sharex und sharey halten die Achsenskalierungen beider Diagramme gleich.
fig, achsen = plt.subplots(1, 2, figsize=(12, 6.5), sharex=True, sharey=True)
# Links 8 %, rechts 97 % der Breite; oben 73 %, unten 29 % der Höhe.
# bottom lässt Platz für Legenden und Fußnoten. wspace=0.16 entspricht einem
# horizontalen Abstand von 16 % der mittleren Zeichenflächenbreite.
fig.subplots_adjust(left=0.08, right=0.97, top=0.73, bottom=0.29, wspace=0.16)
fig.suptitle("Merit Order am Winterabend und Sommermittag", fontsize=18, fontweight="bold", y=0.96)
fig.text(0.5, 0.90, "Das letzte benötigte Gebot bestimmt den Modellpreis.", ha="center")

# zip(achsen, ergebnisse) ordnet Szenario und Plot paarweise zu:
# erste Zeichenfläche zum Winterergebnis, zweite zum Sommerergebnis.
for ax, ergebnis in zip(achsen, ergebnisse):
    szenario, preise_eur_mwh, kanten_gw, modellpreis_eur_mwh, letzter_block = ergebnis

    # Die Standardfarben unterstützen die Lesbarkeit. Zusätzlich unterscheidet
    # der Linienstil Angebot (durchgezogen) und Nachfrage (gestrichelt).
    # len(...) > 0 prüft, ob überhaupt Angebotsblöcke zum Zeichnen vorliegen.
    if len(preise_eur_mwh) > 0:
        ax.stairs(preise_eur_mwh, kanten_gw, baseline=None, linewidth=2, label="Angebote (durchgezogen)")

    ax.axvline(nachfrage_gw, linestyle="--", color="C1", label="Nachfrage (gestrichelt)")

    titel = "Unterdeckung im Modell"
    if nachfrage_gw == 0:
        titel = "Keine Nachfrage"
    # Nur bei gedeckter positiver Nachfrage gibt es einen preisbestimmenden Block.
    if modellpreis_eur_mwh is not None:
        titel = f"Preis: {modellpreis_eur_mwh:g} €/MWh\nLetzter Block: {letzter_block}"
        if szenario == "Sommermittag" and modellpreis_eur_mwh == 0:
            titel = "Gebotsstufe: 0 €/MWh (PV und Wind)"
        # Alle Blöcke mit dem Modellpreis gehören zur hervorgehobenen Gebotsstufe.
        for index in range(len(preise_eur_mwh)):
            if preise_eur_mwh[index] == modellpreis_eur_mwh:
                ax.hlines(modellpreis_eur_mwh, kanten_gw[index], kanten_gw[index + 1], color="C2", linewidth=5)
        ax.scatter(nachfrage_gw, modellpreis_eur_mwh, color="C2", zorder=4, label="Preisbestimmende Stufe")

    ax.set_title(f"{szenario}\n{titel}", fontsize=11)
    ax.set_xlabel("Kumulierte verfügbare Leistung [GW]")
    ax.grid(alpha=0.22)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.18), fontsize=9, frameon=False)

# groesste_leistung_gw umfasst Nachfrage und Gesamtangebot beider Szenarien.
# Sie bestimmt die gemeinsame x-Achsengrenze; Faktor 1.04 lässt 4 % Platz rechts.
# Wegen sharex gilt diese Grenze auch für die zweite Zeichenfläche.
achsen[0].set_xlim(0, groesste_leistung_gw * 1.04)
kleinster_preis_eur_mwh = kraftwerke_sortiert[0][2]
groesster_preis_eur_mwh = kraftwerke_sortiert[-1][2]
preisabstand_eur_mwh = max(1, groesster_preis_eur_mwh - kleinster_preis_eur_mwh) * 0.08
# Abstand unter null hält die Nullpreisstufe von der unteren Achse frei.
achsen_unten = kleinster_preis_eur_mwh - preisabstand_eur_mwh
achsen_oben = groesster_preis_eur_mwh + preisabstand_eur_mwh
achsen[0].set_ylim(achsen_unten, achsen_oben)
achsen[0].set_ylabel("Angebotspreis [€/MWh]")
fig.text(0.08, 0.08, "Bei Preisgleichheit folgt der letzte Block der Tabellenreihenfolge; markiert ist die gesamte Gebotsstufe.", fontsize=9)
fig.text(0.08, 0.045, "Modellannahmen aus Datenbasis_MK_KI(3).xlsx, Blatt Merit-Order-Prinzip.", fontsize=9)

grafik_pfad = Path(__file__).resolve().parent.parent / "ergebnisse" / "grafiken" / ("ap1_" + Path(__file__).stem + ".png")
grafik_pfad.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(grafik_pfad, dpi=220)
plt.close(fig)
print(f"Grafik gespeichert: {grafik_pfad}")
