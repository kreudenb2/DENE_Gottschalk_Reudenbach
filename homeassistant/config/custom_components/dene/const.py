"""Konstanten der DeNe-Integration; Startwerte und Auswahllisten liefert der Rechendienst aus eingaben.py.

STANDARD_URL: Rechendienst im internen Docker-Netz; PLATTFORMEN: Entitätstypen, die __init__.py lädt.
"""
DOMAIN = "dene"
STANDARD_URL = "http://dene-rechner:8099"
PLATTFORMEN = ("select", "number", "switch", "button", "sensor", "image")
