# sklep/management/commands/import_woo_csv.py

import csv
from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_datetime

from sklep.models import Produkt


def parse_bool(value: str) -> bool:
    if value is None:
        return False
    v = str(value).strip().lower()
    return v in ("1", "true", "yes", "tak")


def parse_int(value: str, default=0):
    try:
        value = str(value).strip()
        if not value:
            return default
        return int(value)
    except Exception:
        return default


def parse_decimal(value: str):
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    # próbujemy zamienić przecinek na kropkę i usunąć "ct", "g" itp.
    s = s.replace("ct", "").replace("CT", "").replace("g", "").replace("G", "").strip()
    s = s.replace(",", ".")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


class Command(BaseCommand):
    help = "Import produktów z CSV WooCommerce (update/create po SKU)"

    def add_arguments(self, parser):
        parser.add_argument(
            "path",
            type=str,
            help="Ścieżka do pliku CSV z WooCommerce",
        )
        parser.add_argument(
            "--delimiter",
            type=str,
            default=";",
            help="Separator CSV (domyślnie ;). Dla plików tab-delimited użyj '\\t'.",
        )

    def handle(self, *args, **options):
        path = options["path"]
        delimiter = options["delimiter"]

        created = 0
        updated = 0

        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter=delimiter)

            for row in reader:
                sku = (row.get("SKU") or "").strip()
                if not sku:
                    continue

                produkt, is_created = Produkt.objects.get_or_create(sku=sku)

                # --- podstawowe pola ---
                produkt.rodzaj = (row.get("Rodzaj") or "simple").strip()
                produkt.gtin = (row.get("GTIN, UPC, EAN lub ISBN") or "").strip()
                produkt.nazwa = (row.get("Nazwa") or "").strip()
                produkt.krotki_opis = row.get("Krótki opis") or ""
                produkt.opis = row.get("Opis") or ""

                produkt.opublikowano = parse_bool(row.get("Opublikowano"))
                produkt.wyrozniony = parse_bool(row.get("Wyróżniony produkt?"))
                produkt.widocznosc_katalogu = (
                    row.get("Widoczność w katalogu") or "visible"
                )

                # daty promocji
                dt_start = row.get("Data rozpoczęcia promocji")
                dt_end = row.get("Data zakończenia promocji")
                produkt.data_promocji_od = parse_datetime(dt_start) if dt_start else None
                produkt.data_promocji_do = parse_datetime(dt_end) if dt_end else None

                produkt.status_podatku = row.get("Status podatku") or "taxable"
                produkt.klasa_podatkowa = row.get("Klasa podatkowa") or ""

                produkt.w_magazynie = parse_bool(row.get("W magazynie?"))
                produkt.stan_magazynowy = parse_int(row.get("Stan magazynowy"), 0)
                produkt.niski_stan_magazynowy = parse_int(
                    row.get("Niski stan magazynowy"), 0
                )

                produkt.pozwalac_na_zamowienia_oczekujace = (
                    row.get(
                        "Pozwalać na zamówienia oczekujące (na dostawę do magazynu)?"
                    )
                    or "no"
                )

                produkt.sprzedawany_pojedynczo = parse_bool(
                    row.get("Sprzedawany pojedynczo?")
                )

                # Waga (kg) -> zapisujemy jako gramy (opcjonalnie)
                waga_kg = row.get("Waga (kg)")
                d = parse_decimal(waga_kg)
                if d is not None:
                    produkt.waga_gram = d * Decimal("1000")

                produkt.dlugosc_cm = parse_decimal(row.get("Długość (cm)"))
                produkt.szerokosc_cm = parse_decimal(row.get("Szerokość (cm)"))
                produkt.wysokosc_cm = parse_decimal(row.get("Wysokość (cm)"))

                produkt.wlacz_opinie = parse_bool(row.get("Włącz opinie klientów?"))
                produkt.notatka_do_zakupu = row.get("Notatka do zakupu") or ""

                produkt.cena_promocyjna = parse_decimal(row.get("Cena promocyjna"))
                produkt.cena = parse_decimal(row.get("Cena")) or Decimal("0")

                produkt.kategorie = row.get("Kategorie") or ""
                produkt.znaczniki = row.get("Znaczniki") or ""
                produkt.klasa_wysylkowa = row.get("Klasa wysyłkowa") or ""
                produkt.obrazki = row.get("Obrazki") or ""

                produkt.nadrzedny = row.get("Nadrzędny") or ""
                produkt.produkty_grupowe = row.get("Produkty grupowe") or ""

                produkt.upsells = row.get("Sprzedaż dodatkowa") or ""
                produkt.cross_sells = row.get("Sprzedaż krzyżowa") or ""

                produkt.zewnetrzny_url = row.get("Zewnętrzny adres URL") or ""
                produkt.tekst_przycisku = row.get("Tekst przycisku") or ""
                produkt.pozycja = parse_int(row.get("Pozycja"), 0)
                produkt.marki_wp = row.get("Marki") or ""

                # --- Atrybuty 1–17: mapowanie po nazwie atrybutu ---
                # Spodziewane nazwy (tak jak w Twoim przykładzie)
                for i in range(1, 18):
                    name_col = f"Nazwa atrybutu {i}"
                    value_col = f"Wartości atrybutu {i}"

                    name = (row.get(name_col) or "").strip()
                    value = (row.get(value_col) or "").strip()

                    if not name:
                        continue

                    if name == "Marka":
                        produkt.marka = value

                    elif name == "Kamień":
                        produkt.kamien = value

                    elif name.startswith("Karat (centralny)"):
                        produkt.karaty_centralne = parse_decimal(value)

                    elif name.startswith("Karat (wypełnienie)"):
                        produkt.karaty_boczne = parse_decimal(value)

                    elif name.startswith("Barwa (wypełnienie)"):
                        produkt.barwa_wypelnienia = value

                    elif name == "Kolor":
                        produkt.kolor_kamienia = value

                    elif name == "Rodzaj szlifu":
                        produkt.rodzaj_szlifu_ogolny = value

                    elif name.startswith("Czystość wypełnienia"):
                        produkt.czystosc_boczna = value

                    elif name == "Materiał":
                        produkt.metal = value

                    elif name == "Próba Materiału":
                        produkt.proba_materialu = value

                    elif name == "Kolor Materiału":
                        produkt.kolor_metalu = value

                    elif name.startswith("Waga (gram)"):
                        produkt.waga_gram = parse_decimal(value)

                    elif name == "Rozmiar":
                        produkt.rozmiar = value

                    # tu możesz później dodać kolejne mapowania, jeśli dojdą nowe atrybuty

                # prosty heurystyczny mapping kategorii Woo -> kategoria biżuterii
                kat = (produkt.kategorie or "").lower()
                if "pierścionk" in kat:
                    produkt.kategoria_bizuterii = "PIERSCIONEK"
                elif "naszynik" in kat or "naszyjnik" in kat:
                    produkt.kategoria_bizuterii = "NASZYJNIK"
                elif "bransole" in kat:
                    produkt.kategoria_bizuterii = "BRANSOLETKA"
                elif "kolczyk" in kat:
                    produkt.kategoria_bizuterii = "KOLCZYKI"
                # inaczej zostaje domyślne / poprzednie

                produkt.save()

                if is_created:
                    created += 1
                else:
                    updated += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Import zakończony. Utworzone: {created}, zaktualizowane: {updated}"
            )
        )
