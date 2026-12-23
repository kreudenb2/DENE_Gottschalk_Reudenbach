"""Netzentgelte vergleichen. Start im Projektordner: python AP1/netzentgelte.py

Aufgabe: Jahresnetzentgelte [€ netto/a] der Varianten Standard, Modul 1, Modul 2 und Modul 1+3 nach § 14a EnWG
gegenüberstellen und die Ersparnis gegenüber Standard ausgeben. Die Beträge sind aus der Excel-Datei übernommen,
nicht neu berechnet. Platz im Ablauf: AP1, eigenständig; die Module rechnet später dene/kosten.py für 2025 nach.
Teile: Eingabedaten, Ersparnis je Variante, Grafik ergebnisse/grafiken/ap1_netzentgelte.png.
"""

from pathlib import Path
import matplotlib.pyplot as plt


# --- Eingabedaten ---
# Übertragen aus Datenbasis_MK_KI(3).xlsx, Netzentgeltberechnung!B3:B4 und F18:F21.
# Die fertigen Jahresnetzentgelte werden hier nicht erneut aus Tarifen berechnet.
# INPUT: Haushaltsverbrauch [kWh/a]
haushaltsverbrauch_kwh = 3800
# INPUT: Wärmepumpenverbrauch [kWh/a]
waermepumpenverbrauch_kwh = 5000
# INPUT: Netzentgeltvarianten nach § 14a EnWG
varianten = ["Standard", "Modul 1", "Modul 2", "Modul 1+3"]
# INPUT: Jahresnetzentgelte je Variante [€ netto/a]
jahresnetzentgelte_eur = [667.76, 557.26, 494.76, 506.0825]


# --- Berechnung ---
# [0] holt den ersten Listenwert, also den Standardbetrag von 667,76 €.
standard_netzentgelt_eur = jahresnetzentgelte_eur[0]

# zip() verbindet die Listen an derselben Position.
# Im ersten Durchlauf gehören „Standard“ und 667,76 € zusammen.
for variante, netzentgelt_eur in zip(varianten, jahresnetzentgelte_eur):
    # Ersparnis = Standardbetrag minus Jahresbetrag der jeweiligen Variante.
    ersparnis_eur = standard_netzentgelt_eur - netzentgelt_eur

    # :.2f zeigt zwei Nachkommastellen; replace(".", ",") setzt das Dezimalkomma.
    # Das ändert nur den Text, nicht den Zahlenwert.
    betrag_text = f"{netzentgelt_eur:.2f}".replace(".", ",")
    ersparnis_text = f"{ersparnis_eur:.2f}".replace(".", ",")
    print(f"{variante}: {betrag_text} € netto/Jahr; Ersparnis: {ersparnis_text} € netto/Jahr")


# --- Grafik ---
# plt.subplots() erstellt die Gesamtgrafik fig und eine Zeichenfläche ax.
# figsize gibt Breite und Höhe in Zoll an.
fig, ax = plt.subplots(figsize=(10.5, 6))

# subplots_adjust() legt die Ränder fest und lässt oben Platz für den Titel
# sowie unten für die Fußnoten.
fig.subplots_adjust(left=0.12, right=0.97, top=0.77, bottom=0.24)
fig.suptitle("Netzentgeltvarianten nach § 14a EnWG", fontsize=17, fontweight="bold", y=0.95)
fig.text(0.5, 0.88,
         f"Haushalt {haushaltsverbrauch_kwh:g} kWh + Wärmepumpe {waermepumpenverbrauch_kwh:g} kWh/Jahr",
         ha="center", fontsize=10)

# ax.bar() zeichnet alle vier Balken auf einmal mit den ungerundeten Beträgen.
ax.bar(varianten, jahresnetzentgelte_eur, width=0.56)

# Diese Schleife schreibt mit annotate() nur die Beträge über die Balken.
for variante, netzentgelt_eur in zip(varianten, jahresnetzentgelte_eur):
    # :.2f zeigt zwei Nachkommastellen; replace(".", ",") setzt das Dezimalkomma.
    # Das ändert nur den Text, nicht den Zahlenwert.
    betrag_text = f"{netzentgelt_eur:.2f}".replace(".", ",")

    # annotate() setzt den Text sechs Punkte über den Balken.
    # Durch offset points gilt der Abstand unabhängig von der Euro-Skala.
    ax.annotate(f"{betrag_text} €", (variante, netzentgelt_eur), xytext=(0, 6),
                textcoords="offset points", ha="center", fontweight="bold")

# Die y-Achse zeigt Jahresbeträge in Euro netto.
ax.set_ylabel("Netzentgelt [€ netto/Jahr]")

# max(...) * 1.2 setzt die y-Achse oben auf 120 % des höchsten Balkens.
# So bleibt Platz für die Beträge.
ax.set_ylim(0, max(jahresnetzentgelte_eur) * 1.2)
ax.grid(axis="y", alpha=0.22)
ax.set_axisbelow(True)
ax.spines[["top", "right"]].set_visible(False)

fig.text(0.12, 0.13, "Volljahres-Modellrechnung Januar bis Dezember 2025.", fontsize=10)
fig.text(0.12, 0.085, "Modul 1+3: Excel gewichtet den Arbeitspreis nach Tarifstunden und nimmt", fontsize=10)
fig.text(0.12, 0.05, "dabei gleichmäßigen Verbrauch über den Tag an.", fontsize=10)

# Die PNG landet als ap1_netzentgelte.png in ergebnisse/grafiken/.
grafik_pfad = Path(__file__).resolve().parent.parent / "ergebnisse" / "grafiken" / ("ap1_" + Path(__file__).stem + ".png")
grafik_pfad.parent.mkdir(parents=True, exist_ok=True)
# fig.savefig() speichert die PNG.
fig.savefig(grafik_pfad, dpi=220)
plt.close(fig)
print(f"Grafik gespeichert: {grafik_pfad}")
