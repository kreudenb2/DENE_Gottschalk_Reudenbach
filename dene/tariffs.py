"""Einheitenfunktion für AP6; keine Auswahl eines Bezugstarifs."""

def spot_value_eur(energy_kwh, price_eur_mwh):
    return energy_kwh * price_eur_mwh / 1000.0


def require_tariff_decisions(config, pv_stages):
    tariff = config["tariff"]
    missing = [k for k in ("scenario", "metering_concept", "section_14a_module") if tariff[k] is None]
    missing += ["export_eur_kwh_by_scenario."+s for s in pv_stages if s not in tariff["export_eur_kwh_by_scenario"]]
    if missing:
        raise ValueError("AP6-Festlegungen fehlen: " + ", ".join(missing))
