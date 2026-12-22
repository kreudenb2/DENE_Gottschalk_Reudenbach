"""Einheitenfunktion für den Spotpreis; Tarife und Kosten stehen in kosten.py."""

def spot_value_eur(energy_kwh, price_eur_mwh):
    """Energie [kWh] × Spotpreis [EUR/MWh] / 1000 = EUR."""
    return energy_kwh * price_eur_mwh / 1000.0
