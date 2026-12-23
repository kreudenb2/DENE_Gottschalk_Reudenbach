"""Einheitenfunktion für den Spotpreis; Tarife und Kosten stehen in kosten.py.

Platz im Ablauf: Hilfsfunktion für die vorläufigen AP5-Kosten (flexibilitaet.py, kosten_eur()).
"""

def spot_value_eur(energy_kwh, price_eur_mwh):
    """Energie [kWh] × Spotpreis [EUR/MWh] / 1000 = EUR."""
    return energy_kwh * price_eur_mwh / 1000.0
