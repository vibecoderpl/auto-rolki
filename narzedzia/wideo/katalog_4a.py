def katalog(dane):
    """Zwraca pozycje katalogu i uzupełnia identyfikatory pozycyjne."""
    pozycje = dane if isinstance(dane, list) else (dane["pozycje"] if "pozycje" in dane else dane["materialy"])
    for numer, pozycja in enumerate(pozycje, start=1):
        pozycja.setdefault("id", f"m-{numer:03d}")
    return pozycje
