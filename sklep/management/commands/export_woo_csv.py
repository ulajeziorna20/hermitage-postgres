# sklep/management/commands/export_woo_csv.py

import csv
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils.timezone import localtime

from sklep.models import Produkt


def bool_to_woo(value: bool) -> str:
    return "1" if value else "0"


def dec_or_empty(value):
    if value is None:
        return ""
    return str(value)


def format_datetime(dt):
    if not dt:
        return ""
    dt = localtime(dt)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def format_kg_from_grams(waga_gram):
    if not waga_gram:
        return ""
    try:
        return str(Decimal(waga_gram) / Decimal("1000"))
    except Exception:
        return ""


def format_karat(value):
    if value is None:
        return ""
    # Możesz tu dorobić np. dodanie " ct" albo zamianę kropki na przecinek
    return str(value)


class Command(BaseCommand):
    help = "Eksport produktów do CSV w formacie WooCommerce"

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            type=str,
            default="woo_export.csv",
            help="Ścieżka do pliku wyjściowego CSV",
        )
        parser.add_argument(
            "--delimiter",
            type=str,
            default=";",
            help="Separator CSV (domyślnie ;). Dla plików tab-delimited użyj '\\t'.",
        )

    def handle(self, *args, **options):
        filename = options["output"]
        delimiter = options["delimiter"]

        # --- HEADER dokładnie z Twojego pliku ---
        header = [
            "Identyfikator",
            "Rodzaj",
            "SKU",
            "GTIN, UPC, EAN lub ISBN",
            "Nazwa",
            "Opublikowano",
            "Wyróżniony produkt?",
            "Widoczność w katalogu",
            "Krótki opis",
            "Opis",
            "Data rozpoczęcia promocji",
            "Data zakończenia promocji",
            "Status podatku",
            "Klasa podatkowa",
            "W magazynie?",
            "Stan magazynowy",
            "Niski stan magazynowy",
            "Pozwalać na zamówienia oczekujące (na dostawę do magazynu)?",
            "Sprzedawany pojedynczo?",
            "Waga (kg)",
            "Długość (cm)",
            "Szerokość (cm)",
            "Wysokość (cm)",
            "Włącz opinie klientów?",
            "Notatka do zakupu",
            "Cena promocyjna",
            "Cena",
            "Kategorie",
            "Znaczniki",
            "Klasa wysyłkowa",
            "Obrazki",
            "Limit pobrań",
            "Ważność pobierania",
            "Nadrzędny",
            "Produkty grupowe",
            "Sprzedaż dodatkowa",
            "Sprzedaż krzyżowa",
            "Zewnętrzny adres URL",
            "Tekst przycisku",
            "Pozycja",
            "Marki",
            # Atrybuty 1–11
            "Nazwa atrybutu 1",
            "Wartości atrybutu 1",
            "Atrybut 1 widoczny",
            "Atrybut 1: globalny",
            "Nazwa atrybutu 2",
            "Wartości atrybutu 2",
            "Atrybut 2 widoczny",
            "Atrybut 2: globalny",
            "Nazwa atrybutu 3",
            "Wartości atrybutu 3",
            "Atrybut 3 widoczny",
            "Atrybut 3: globalny",
            "Nazwa atrybutu 4",
            "Wartości atrybutu 4",
            "Atrybut 4 widoczny",
            "Atrybut 4: globalny",
            "Nazwa atrybutu 5",
            "Wartości atrybutu 5",
            "Atrybut 5 widoczny",
            "Atrybut 5: globalny",
            "Nazwa atrybutu 6",
            "Wartości atrybutu 6",
            "Atrybut 6 widoczny",
            "Atrybut 6: globalny",
            "Nazwa atrybutu 7",
            "Wartości atrybutu 7",
            "Atrybut 7 widoczny",
            "Atrybut 7: globalny",
            "Nazwa atrybutu 8",
            "Wartości atrybutu 8",
            "Atrybut 8 widoczny",
            "Atrybut 8: globalny",
            "Nazwa atrybutu 9",
            "Wartości atrybutu 9",
            "Atrybut 9 widoczny",
            "Atrybut 9: globalny",
            "Nazwa atrybutu 10",
            "Wartości atrybutu 10",
            "Atrybut 10 widoczny",
            "Atrybut 10: globalny",
            "Nazwa atrybutu 11",
            "Wartości atrybutu 11",
            "Atrybut 11 widoczny",
            "Atrybut 11: globalny",
            # META / Pola:
            "Pola: _et_pb_post_hide_nav",
            "Pola: _et_pb_page_layout",
            "Pola: _et_pb_side_nav",
            "Pola: _et_pb_use_builder",
            "Pola: _et_pb_first_image",
            "Pola: _et_pb_truncate_post",
            "Pola: _et_pb_truncate_post_date",
            "Pola: _et_pb_old_content",
            "Pola: woocr_orderby",
            "Pola: woocr_order",
            "Pola: _crp_related_product_cats",
            "Pola: _crp_related_product_tags",
            "Pola: _et_builder_dynamic_assets_loading_attr_threshold",
            "Pola: cmplz_hide_cookiebanner",
            "Pola: _yoast_wpseo_primary_product_brand",
            "Pola: _yoast_wpseo_primary_product_cat",
            "Pola: _yoast_wpseo_content_score",
            "Pola: _yoast_wpseo_estimated-reading-time-minutes",
            # Atrybuty 12–14
            "Nazwa atrybutu 12",
            "Wartości atrybutu 12",
            "Atrybut 12 widoczny",
            "Atrybut 12: globalny",
            "Nazwa atrybutu 13",
            "Wartości atrybutu 13",
            "Atrybut 13 widoczny",
            "Atrybut 13: globalny",
            "Nazwa atrybutu 14",
            "Wartości atrybutu 14",
            "Atrybut 14 widoczny",
            "Atrybut 14: globalny",
            # Yoast focus
            "Pola: _yoast_wpseo_focuskw",
            "Pola: _yoast_wpseo_focuskw_text_input",
            # Atrybuty 15–17
            "Nazwa atrybutu 15",
            "Wartości atrybutu 15",
            "Atrybut 15 widoczny",
            "Atrybut 15: globalny",
            "Nazwa atrybutu 16",
            "Wartości atrybutu 16",
            "Atrybut 16 widoczny",
            "Atrybut 16: globalny",
            "Nazwa atrybutu 17",
            "Wartości atrybutu 17",
            "Atrybut 17 widoczny",
            "Atrybut 17: globalny",
            # Meta facebook / Yoast
            "Pola: fb_material",
            "Pola: fb_size",
            "Pola: fb_color",
            "Pola: _yoast_wpseo_linkdex",
        ]

        produkty = Produkt.objects.filter(publikowac_online=True).order_by("sku")

        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, delimiter=delimiter)
            writer.writerow(header)

            for p in produkty:
                # --- Podstawowe pola ---
                row = [
                    "",  # Identyfikator (puste -> Woo zmapuje po SKU / utworzy ID)
                    p.rodzaj,
                    p.sku,
                    p.gtin or "",
                    p.nazwa,
                    bool_to_woo(p.opublikowano),
                    bool_to_woo(p.wyrozniony),
                    p.widocznosc_katalogu or "",
                    p.krotki_opis or "",
                    p.opis or "",
                    format_datetime(p.data_promocji_od),
                    format_datetime(p.data_promocji_do),
                    p.status_podatku or "",
                    p.klasa_podatkowa or "",
                    bool_to_woo(p.w_magazynie),
                    str(p.stan_magazynowy),
                    str(p.niski_stan_magazynowy)
                    if p.niski_stan_magazynowy is not None
                    else "",
                    p.pozwalac_na_zamowienia_oczekujace or "",
                    bool_to_woo(p.sprzedawany_pojedynczo),
                    format_kg_from_grams(p.waga_gram),
                    dec_or_empty(p.dlugosc_cm),
                    dec_or_empty(p.szerokosc_cm),
                    dec_or_empty(p.wysokosc_cm),
                    bool_to_woo(p.wlacz_opinie),
                    p.notatka_do_zakupu or "",
                    dec_or_empty(p.cena_promocyjna),
                    dec_or_empty(p.cena),
                    p.kategorie or "",
                    p.znaczniki or "",
                    p.klasa_wysylkowa or "",
                    p.obrazki or "",
                    "",  # Limit pobrań
                    "",  # Ważność pobierania
                    p.nadrzedny or "",
                    p.produkty_grupowe or "",
                    ",".join(u.sku for u in p.upsells.all()),      # Sprzedaż dodatkowa
                    ",".join(u.sku for u in p.cross_sells.all()),  # Sprzedaż krzyżowa
                    p.zewnetrzny_url or "",
                    p.tekst_przycisku or "",
                    str(p.pozycja),
                    p.marki_wp or "",
                ]

                # --- Atrybuty 1–17 – mapowanie z naszego modelu ---
                # Stałe sloty (ta sama kolejność dla wszystkich produktów)
                attr_slots = [
                    ("Marka", p.marka or "", "1", "1"),
                    ("Kamień", p.kamien or "", "1", "1"),
                    ("Karat (centralny)", format_karat(p.karaty_centralne), "1", "0"),
                    ("Karat (wypełnienie)", format_karat(p.karaty_boczne), "1", "0"),
                    ("Barwa (wypełnienie)", p.barwa_wypelnienia or "", "1", "0"),
                    ("Kolor", p.kolor_kamienia or "", "1", "1"),
                    (
                        "Rodzaj szlifu",
                        p.rodzaj_szlifu_ogolny
                        or p.rodzaj_szlifu_centralny
                        or "",
                        "1",
                        "1",
                    ),
                    ("Czystość wypełnienia", p.czystosc_boczna or "", "1", "0"),
                    ("Materiał", p.metal or "", "1", "1"),
                    ("Próba Materiału", p.proba_materialu or "", "1", "1"),
                    ("Kolor Materiału", p.kolor_metalu or "", "1", "1"),
                    ("Waga (gram)", dec_or_empty(p.waga_gram), "1", "0"),
                    ("Rozmiar", p.rozmiar or "", "1", "1"),
                ]

                # Dopełniamy do 17 slotów pustymi
                while len(attr_slots) < 17:
                    attr_slots.append(("", "", "0", "0"))

                # Atrybuty 1–11
                for i in range(11):
                    name, value, vis, glob = attr_slots[i]
                    row.extend([name, value, vis, glob])

                # Pola meta po atrybutach 1–11 – zostawiamy puste
                row.extend(
                    [
                        "",  # _et_pb_post_hide_nav
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                    ]
                )

                # Atrybuty 12–14 (index 11–13)
                for i in range(11, 14):
                    name, value, vis, glob = attr_slots[i]
                    row.extend([name, value, vis, glob])

                # Yoast focus – puste
                row.extend(["", ""])

                # Atrybuty 15–17 (index 14–16)
                for i in range(14, 17):
                    name, value, vis, glob = attr_slots[i]
                    row.extend([name, value, vis, glob])

                # Meta fb / Yoast – puste
                row.extend(["", "", "", ""])

                writer.writerow(row)

        self.stdout.write(self.style.SUCCESS(f"Zapisano plik: {filename}"))
