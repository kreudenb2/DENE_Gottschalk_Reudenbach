"""Einheitenfunktion für AP6; keine Auswahl eines Bezugstarifs."""

def spot_value_eur(energy_kwh, price_eur_mwh):
    """Energie [kWh] × Spotpreis [EUR/MWh] / 1000 = EUR."""
    return energy_kwh * price_eur_mwh / 1000.0


def require_tariff_decisions(config, pv_stages):
    """Abbruch, solange AP6-Tarifentscheidungen in config.TARIF fehlen."""
    tariff = config["tariff"]
    missing = [k for k in ("scenario", "metering_concept", "section_14a_module") if tariff[k] is None]
    missing += ["export_eur_kwh_by_scenario."+s for s in pv_stages if s not in tariff["export_eur_kwh_by_scenario"]]
    if missing:
        raise ValueError("AP6-Festlegungen fehlen: " + ", ".join(missing))
