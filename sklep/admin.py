from django.http import HttpResponse

from django.contrib import admin, messages
from django.urls import path
from django.shortcuts import render, redirect

import csv
import io
from decimal import Decimal, InvalidOperation

from django.utils.dateparse import parse_datetime

from .models import Produkt
from .forms import WooImportForm

from django.http import HttpResponse, HttpResponseRedirect
from django.urls import path, reverse


# --- helpery do parsowania z CSV ---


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
    # czyścimy "ct", "g" i przecinki
    s = (
        s.replace("ct", "")
        .replace("CT", "")
        .replace("g", "")
        .replace("G", "")
        .strip()
    )
    s = s.replace(",", ".")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


@admin.register(Produkt)
class ProduktAdmin(admin.ModelAdmin):
    # nasz własny szablon listy z przyciskiem importu
    change_list_template = "admin/sklep/produkt/change_list.html"

    # co widać w tabeli produktów
    list_display = (
        "sku",
        "nazwa",
        "kategoria_bizuterii",
        "cena",
        "w_magazynie",
        "stan_magazynowy",
        "publikowac_online",
    )

    # filtry z prawej strony
    list_filter = (
        "kategoria_bizuterii",
        "w_magazynie",
        "publikowac_online",
        "rodzaj",
    )

    # wyszukiwarka u góry
    search_fields = ("sku", "nazwa", "marka")

    # ułożenie pól w formularzu (sekcje)
    fieldsets = (
        (
            "Dane dla sprzedawców",
            {
                "fields": (
                    "sku",
                    "nazwa",
                    "krotki_opis",
                    "opis",
                    "kategoria_bizuterii",
                    "marka",
                    "cena",
                    "cena_promocyjna",
                    "w_magazynie",
                    "stan_magazynowy",
                    "niski_stan_magazynowy",
                    "publikowac_online",
                    "kategorie",
                    "znaczniki",
                )
            },
        ),
        (
            "Parametry biżuterii (opcjonalne)",
            {
                "classes": ("collapse",),
                "fields": (
                    "metal",
                    "proba_materialu",
                    "kolor_metalu",
                    "waga_gram",
                    "rozmiar",
                    "kamien",
                    "ma_kamien_centralny",
                    "ma_kamienie_boczne",
                    "karaty_centralne",
                    "karaty_boczne",
                    "karaty_ogol",
                    "barwa_centralna",
                    "barwa_wypelnienia",
                    "barwa_ogolna",
                    "kolor_kamienia",
                    "rodzaj_szlifu_centralny",
                    "rodzaj_szlifu_boczny",
                    "rodzaj_szlifu_ogolny",
                    "jakosc_szlifu_centralny",
                    "jakosc_szlifu_boczny",
                    "jakosc_szlifu_ogolna",
                    "czystosc_centralna",
                    "czystosc_boczna",
                    "czystosc_ogolna",
                ),
            },
        ),
        (
            "WooCommerce / techniczne (CSV)",
            {
                "classes": ("collapse",),
                "fields": (
                    "rodzaj",
                    "gtin",
                    "opublikowano",
                    "wyrozniony",
                    "widocznosc_katalogu",
                    "data_promocji_od",
                    "data_promocji_do",
                    "status_podatku",
                    "klasa_podatkowa",
                    "pozwalac_na_zamowienia_oczekujace",
                    "sprzedawany_pojedynczo",
                    "dlugosc_cm",
                    "szerokosc_cm",
                    "wysokosc_cm",
                    "wlacz_opinie",
                    "notatka_do_zakupu",
                    "klasa_wysylkowa",
                    "obrazki",
                    "upsells",
                    "cross_sells",
                    "nadrzedny",
                    "produkty_grupowe",
                    "zewnetrzny_url",
                    "tekst_przycisku",
                    "pozycja",
                    "marki_wp",
                    "url",
                    "uwagi",
                ),
            },
        ),
    )

    # --- dodatkowy URL do widoku importu ---

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path(
                "import-csv/",
                self.admin_site.admin_view(self.import_csv_view),
                name="sklep_produkt_import_csv",
            ),
        ]
        return my_urls + urls

    # --- widok importu CSV ---

    # def import_csv_view(self, request):
    #     """
    #     Prosty import CSV z WooCommerce z poziomu panelu admina.
    #     """
    #     if request.method == "POST":
    #         form = WooImportForm(request.POST, request.FILES)
    #         if form.is_valid():
    #             csv_file = request.FILES.get("csv_file")
    #             delimiter_raw = (request.POST.get("delimiter") or ";").strip()

    #         # zamiana '\t' -> prawdziwy TAB
    #         if delimiter_raw == r"\t":
    #             delimiter = "\t"
    #         else:
    #             # bierzemy pierwszy znak – gdyby ktoś wpisał np. "; "
    #             delimiter = delimiter_raw[0] if delimiter_raw else ";"


    #             try:
    #                 data = csv_file.read().decode("utf-8")
    #             except UnicodeDecodeError:
    #                 messages.error(request, "Nie udało się odczytać pliku jako UTF-8.")
    #                 return redirect("admin:sklep_produkt_changelist")

    #             reader = csv.DictReader(io.StringIO(data), delimiter=delimiter)

    #             created = 0
    #             updated = 0

    #             for row in reader:
    #                 sku = (row.get("SKU") or "").strip()
    #                 if not sku:
    #                     continue

    #                 produkt, is_created = Produkt.objects.get_or_create(sku=sku)

    #                 # --- PODSTAWOWE POLA ---
    #                 produkt.rodzaj = (row.get("Rodzaj") or "simple").strip()
    #                 produkt.gtin = (row.get("GTIN, UPC, EAN lub ISBN") or "").strip()
    #                 produkt.nazwa = (row.get("Nazwa") or "").strip()
    #                 produkt.krotki_opis = row.get("Krótki opis") or ""
    #                 produkt.opis = row.get("Opis") or ""

    #                 produkt.opublikowano = parse_bool(row.get("Opublikowano"))
    #                 produkt.wyrozniony = parse_bool(row.get("Wyróżniony produkt?"))
    #                 produkt.widocznosc_katalogu = (
    #                     row.get("Widoczność w katalogu") or "visible"
    #                 )

    #                 dt_start = row.get("Data rozpoczęcia promocji")
    #                 dt_end = row.get("Data zakończenia promocji")
    #                 produkt.data_promocji_od = (
    #                     parse_datetime(dt_start) if dt_start else None
    #                 )
    #                 produkt.data_promocji_do = (
    #                     parse_datetime(dt_end) if dt_end else None
    #                 )

    #                 produkt.status_podatku = row.get("Status podatku") or "taxable"
    #                 produkt.klasa_podatkowa = row.get("Klasa podatkowa") or ""

    #                 produkt.w_magazynie = parse_bool(row.get("W magazynie?"))
    #                 produkt.stan_magazynowy = parse_int(
    #                     row.get("Stan magazynowy"), 0
    #                 )
    #                 produkt.niski_stan_magazynowy = parse_int(
    #                     row.get("Niski stan magazynowy"), 0
    #                 )

    #                 produkt.pozwalac_na_zamowienia_oczekujace = (
    #                     row.get(
    #                         "Pozwalać na zamówienia oczekujące (na dostawę do magazynu)?"
    #                     )
    #                     or "no"
    #                 )
    #                 produkt.sprzedawany_pojedynczo = parse_bool(
    #                     row.get("Sprzedawany pojedynczo?")
    #                 )

    #                 waga_kg = row.get("Waga (kg)")
    #                 d = parse_decimal(waga_kg)
    #                 if d is not None:
    #                     produkt.waga_gram = d * Decimal("1000")

    #                 produkt.dlugosc_cm = parse_decimal(row.get("Długość (cm)"))
    #                 produkt.szerokosc_cm = parse_decimal(row.get("Szerokość (cm)"))
    #                 produkt.wysokosc_cm = parse_decimal(row.get("Wysokość (cm)"))

    #                 produkt.wlacz_opinie = parse_bool(
    #                     row.get("Włącz opinie klientów?")
    #                 )
    #                 produkt.notatka_do_zakupu = row.get("Notatka do zakupu") or ""

    #                 produkt.cena_promocyjna = parse_decimal(
    #                     row.get("Cena promocyjna")
    #                 )
    #                 produkt.cena = parse_decimal(row.get("Cena")) or Decimal("0")

    #                 produkt.kategorie = row.get("Kategorie") or ""
    #                 produkt.znaczniki = row.get("Znaczniki") or ""
    #                 produkt.klasa_wysylkowa = row.get("Klasa wysyłkowa") or ""
    #                 produkt.obrazki = row.get("Obrazki") or ""

    #                 produkt.nadrzedny = row.get("Nadrzędny") or ""
    #                 produkt.produkty_grupowe = row.get("Produkty grupowe") or ""
    #                 produkt.zewnetrzny_url = row.get("Zewnętrzny adres URL") or ""
    #                 produkt.tekst_przycisku = row.get("Tekst przycisku") or ""
    #                 produkt.pozycja = parse_int(row.get("Pozycja"), 0)
    #                 produkt.marki_wp = row.get("Marki") or ""

    #                 # --- ATRYBUTY 1–17: mapowanie po nazwie atrybutu ---
    #                 for i in range(1, 18):
    #                     name_col = f"Nazwa atrybutu {i}"
    #                     value_col = f"Wartości atrybutu {i}"

    #                     name = (row.get(name_col) or "").strip()
    #                     value = (row.get(value_col) or "").strip()

    #                     if not name:
    #                         continue

    #                     if name == "Marka":
    #                         produkt.marka = value

    #                     elif name == "Kamień":
    #                         produkt.kamien = value

    #                     elif name.startswith("Karat (centralny)"):
    #                         produkt.karaty_centralne = parse_decimal(value)

    #                     elif name.startswith("Karat (wypełnienie)"):
    #                         produkt.karaty_boczne = parse_decimal(value)

    #                     elif name.startswith("Barwa (wypełnienie)"):
    #                         produkt.barwa_wypelnienia = value

    #                     elif name == "Kolor":
    #                         produkt.kolor_kamienia = value

    #                     elif name == "Rodzaj szlifu":
    #                         produkt.rodzaj_szlifu_ogolny = value

    #                     elif name.startswith("Czystość wypełnienia"):
    #                         produkt.czystosc_boczna = value

    #                     elif name == "Materiał":
    #                         produkt.metal = value

    #                     elif name == "Próba Materiału":
    #                         produkt.proba_materialu = value

    #                     elif name == "Kolor Materiału":
    #                         produkt.kolor_metalu = value

    #                     elif name.startswith("Waga (gram)"):
    #                         produkt.waga_gram = parse_decimal(value)

    #                     elif name == "Rozmiar":
    #                         produkt.rozmiar = value

    #                 # heurystyka kategorii biżuterii
    #                 kat = (produkt.kategorie or "").lower()
    #                 if "pierścionk" in kat:
    #                     produkt.kategoria_bizuterii = "PIERSCIONEK"
    #                 elif "naszyjnik" in kat:
    #                     produkt.kategoria_bizuterii = "NASZYJNIK"
    #                 elif "bransole" in kat or "bransolet" in kat:
    #                     produkt.kategoria_bizuterii = "BRANSOLETKA"
    #                 elif "kolczyk" in kat:
    #                     produkt.kategoria_bizuterii = "KOLCZYKI"

    #                 produkt.save()

    #                 if is_created:
    #                     created += 1
    #                 else:
    #                     updated += 1

    #             messages.success(
    #                 request,
    #                 f"Import zakończony. Utworzone: {created}, zaktualizowane: {updated}.",
    #             )
    #             return redirect("admin:sklep_produkt_changelist")
    #     else:
    #         form = WooImportForm()

    #     context = {
    #         "form": form,
    #         "title": "Import produktów z CSV WooCommerce",
    #         "opts": self.model._meta,
    #     }
    #     return render(request, "admin/sklep/produkt/import_csv.html", context)


    def import_csv_view(self, request):
        """
        Prosty import CSV z WooCommerce – bez template, czysty HTML + auto-wykrywanie separatora i kolumny SKU.
        """
        # --- GET: pokazujemy formularz ---
        if request.method == "GET":
            from django.middleware.csrf import get_token

            csrf_token = get_token(request)

            html = f"""
            <html>
            <head><title>Import CSV</title></head>
            <body style="font-family: sans-serif; padding: 20px;">
              <h1>Import produktów z CSV WooCommerce</h1>
              <form method="post" enctype="multipart/form-data">
                <input type="hidden" name="csrfmiddlewaretoken" value="{csrf_token}">
                <p>
                  <label>Plik CSV:
                    <input type="file" name="csv_file" required>
                  </label>
                </p>
                <p>
                  <label>Separator (opcjonalnie):
                    <input type="text" name="delimiter" value="" />
                    <small>Jeśli zostawisz puste, spróbujemy sami wykryć (,, ; lub tab).</small>
                  </label>
                </p>
                <p>
                  <input type="submit" value="Importuj">
                </p>
              </form>
            </body>
            </html>
            """
            return HttpResponse(html)

        # --- POST: przetwarzamy plik ---
        csv_file = request.FILES.get("csv_file")
        delimiter_raw = (request.POST.get("delimiter") or "").strip()

        if not csv_file:
            messages.error(request, "Nie wybrano pliku CSV.")
            return HttpResponseRedirect(reverse("admin:sklep_produkt_changelist"))

        # wczytanie danych
        try:
            data = csv_file.read().decode("utf-8")
        except UnicodeDecodeError:
            messages.error(request, "Nie udało się odczytać pliku jako UTF-8.")
            return HttpResponseRedirect(reverse("admin:sklep_produkt_changelist"))

        # --- wybór delimiter'a ---
        if delimiter_raw:
            # jeśli użytkownik poda coś, traktujemy '\t' jako TAB,
            # w pozostałych przypadkach bierzemy pierwszy znak
            if delimiter_raw == r"\\t" or delimiter_raw == r"\t":
                delimiter = "\t"
            else:
                delimiter = delimiter_raw[0]
        else:
            # auto-wykrywanie na podstawie pierwszej linii
            first_line = data.splitlines()[0]
            candidates = {
                ",": first_line.count(","),
                ";": first_line.count(";"),
                "\t": first_line.count("\t"),
            }
            delimiter = max(candidates, key=candidates.get)

        reader = csv.DictReader(io.StringIO(data), delimiter=delimiter)

        created = 0
        updated = 0
        row_count = 0

        sku_key = None

        for row in reader:
            row_count += 1

            # ---- przy pierwszym wierszu spróbuj znaleźć kolumnę ze słowem "sku" ----
            if sku_key is None:
                for k in row.keys():
                    if "sku" in k.lower():
                        sku_key = k
                        break
                if sku_key is None:
                    messages.error(
                        request,
                        f"Nie znaleziono kolumny SKU w nagłówku CSV. Klucze znalezione: {list(row.keys())}",
                    )
                    return HttpResponseRedirect(reverse("admin:sklep_produkt_changelist"))

            sku = (row.get(sku_key) or "").strip()
            if not sku:
                # brak SKU → pomijamy wiersz
                continue

            produkt, is_created = Produkt.objects.get_or_create(sku=sku)

            # --- PODSTAWOWE POLA (ang + pl nagłówki) ---
            produkt.rodzaj = (row.get("Rodzaj") or row.get("Type") or "simple").strip()
            produkt.gtin = (row.get("GTIN, UPC, EAN lub ISBN") or row.get("GTIN, UPC, EAN, or ISBN") or "").strip()
            produkt.nazwa = (row.get("Nazwa") or row.get("Name") or "").strip()
            produkt.krotki_opis = row.get("Krótki opis") or row.get("Short description") or ""
            produkt.opis = row.get("Opis") or row.get("Description") or ""

            produkt.opublikowano = parse_bool(row.get("Opublikowano") or row.get("Published"))
            produkt.wyrozniony = parse_bool(row.get("Wyróżniony produkt?") or row.get("Is featured?"))
            produkt.widocznosc_katalogu = (
                row.get("Widoczność w katalogu") or row.get("Visibility in catalog") or "visible"
            )

            dt_start = row.get("Data rozpoczęcia promocji") or row.get("Date sale price starts")
            dt_end = row.get("Data zakończenia promocji") or row.get("Date sale price ends")
            produkt.data_promocji_od = parse_datetime(dt_start) if dt_start else None
            produkt.data_promocji_do = parse_datetime(dt_end) if dt_end else None

            produkt.status_podatku = row.get("Status podatku") or row.get("Tax status") or "taxable"
            produkt.klasa_podatkowa = row.get("Klasa podatkowa") or row.get("Tax class") or ""

            produkt.w_magazynie = parse_bool(row.get("W magazynie?") or row.get("In stock?"))
            produkt.stan_magazynowy = parse_int(row.get("Stan magazynowy") or row.get("Stock"), 0)
            produkt.niski_stan_magazynowy = parse_int(
                row.get("Niski stan magazynowy") or row.get("Low stock amount"), 0
            )

            produkt.pozwalac_na_zamowienia_oczekujace = (
                row.get("Pozwalać na zamówienia oczekujące (na dostawę do magazynu)?")
                or row.get("Backorders allowed?")
                or "no"
            )
            produkt.sprzedawany_pojedynczo = parse_bool(
                row.get("Sprzedawany pojedynczo?") or row.get("Sold individually?")
            )

            waga_kg = row.get("Waga (kg)") or row.get("Weight (kg)")
            d = parse_decimal(waga_kg)
            if d is not None:
                produkt.waga_gram = d * Decimal("1000")

            produkt.dlugosc_cm = parse_decimal(row.get("Długość (cm)") or row.get("Length (cm)"))
            produkt.szerokosc_cm = parse_decimal(row.get("Szerokość (cm)") or row.get("Width (cm)"))
            produkt.wysokosc_cm = parse_decimal(row.get("Wysokość (cm)") or row.get("Height (cm)"))

            produkt.wlacz_opinie = parse_bool(
                row.get("Włącz opinie klientów?") or row.get("Allow customer reviews?")
            )
            produkt.notatka_do_zakupu = row.get("Notatka do zakupu") or row.get("Purchase note") or ""

            produkt.cena_promocyjna = parse_decimal(row.get("Cena promocyjna") or row.get("Sale price"))
            produkt.cena = parse_decimal(row.get("Cena") or row.get("Regular price")) or Decimal("0")

            produkt.kategorie = row.get("Kategorie") or row.get("Categories") or ""
            produkt.znaczniki = row.get("Znaczniki") or row.get("Tags") or ""
            produkt.klasa_wysylkowa = row.get("Klasa wysyłkowa") or row.get("Shipping class") or ""
            produkt.obrazki = row.get("Obrazki") or row.get("Images") or ""

            produkt.nadrzedny = row.get("Nadrzędny") or row.get("Parent") or ""
            produkt.produkty_grupowe = row.get("Produkty grupowe") or row.get("Grouped products") or ""
            produkt.zewnetrzny_url = row.get("Zewnętrzny adres URL") or row.get("External URL") or ""
            produkt.tekst_przycisku = row.get("Tekst przycisku") or row.get("Button text") or ""
            produkt.pozycja = parse_int(row.get("Pozycja") or row.get("Position"), 0)
            produkt.marki_wp = row.get("Marki") or row.get("Brands") or ""

            # --- ATRYBUTY 1–17: mapowanie po nazwie atrybutu (polskie + angielskie) ---
            for i in range(1, 18):
                name_col_pl = f"Nazwa atrybutu {i}"
                value_col_pl = f"Wartości atrybutu {i}"
                name_col_en = f"Attribute {i} name"
                value_col_en = f"Attribute {i} value(s)"

                name = (row.get(name_col_pl) or row.get(name_col_en) or "").strip()
                value = (row.get(value_col_pl) or row.get(value_col_en) or "").strip()

                if not name:
                    continue

                lower = name.lower()

                if lower == "marka":
                    produkt.marka = value

                elif lower == "kamień":
                    produkt.kamien = value

                elif lower.startswith("karat (centralny)"):
                    produkt.karaty_centralne = parse_decimal(value)

                elif lower.startswith("karat (wypełnienie)"):
                    produkt.karaty_boczne = parse_decimal(value)

                elif lower.startswith("barwa (wypełnienie)"):
                    produkt.barwa_wypelnienia = value

                elif lower == "kolor":
                    produkt.kolor_kamienia = value

                elif lower == "rodzaj szlifu":
                    produkt.rodzaj_szlifu_ogolny = value

                elif lower.startswith("czystość wypełnienia"):
                    produkt.czystosc_boczna = value

                elif lower == "materiał":
                    produkt.metal = value

                elif lower == "próba materiału":
                    produkt.proba_materialu = value

                elif lower == "kolor materiału":
                    produkt.kolor_metalu = value

                elif lower.startswith("waga (gram"):
                    produkt.waga_gram = parse_decimal(value)

                elif lower == "rozmiar":
                    produkt.rozmiar = value

            # heurystyka kategorii biżuterii
            kat = (produkt.kategorie or "").lower()
            if "pierścionk" in kat:
                produkt.kategoria_bizuterii = "PIERSCIONEK"
            elif "naszyjnik" in kat:
                produkt.kategoria_bizuterii = "NASZYJNIK"
            elif "bransole" in kat or "bransolet" in kat:
                produkt.kategoria_bizuterii = "BRANSOLETKA"
            elif "kolczyk" in kat:
                produkt.kategoria_bizuterii = "KOLCZYKI"

            produkt.save()

            if is_created:
                created += 1
            else:
                updated += 1

        if row_count == 0:
            messages.error(
                request,
                "Plik nie zawierał żadnych wierszy (tylko nagłówek albo pusty plik).",
            )
        else:
            messages.success(
                request,
                f"Import zakończony. Wierszy: {row_count}. Utworzone: {created}, zaktualizowane: {updated}. "
                f"Użyty separator: {repr(delimiter)}, kolumna SKU: {sku_key}",
            )

        return HttpResponseRedirect(reverse("admin:sklep_produkt_changelist"))


    # -------------------------------------

    # def import_csv_view(self, request):
    #     return HttpResponse("Działa widok importu ✅")

    # import wersja czysta python

    # def import_csv_view(self, request):
    #     """
    #     Prosty import CSV z WooCommerce – bez template, czysty HTML.
    #     """
    #     # GET -> pokaż formularz
    #     if request.method == "GET":
    #         from django.middleware.csrf import get_token

    #         csrf_token = get_token(request)

    #         html = f"""
    #         <html>
    #         <head><title>Import CSV</title></head>
    #         <body style="font-family: sans-serif; padding: 20px;">
    #           <h1>Import produktów z CSV WooCommerce</h1>
    #           <form method="post" enctype="multipart/form-data">
    #             <input type="hidden" name="csrfmiddlewaretoken" value="{csrf_token}">
    #             <p>
    #               <label>Plik CSV:
    #                 <input type="file" name="csv_file" required>
    #               </label>
    #             </p>
    #             <p>
    #               <label>Separator:
    #                 <input type="text" name="delimiter" value=";" />
    #                 <small>(zazwyczaj ; albo \\t)</small>
    #               </label>
    #             </p>
    #             <p>
    #               <input type="submit" value="Importuj">
    #             </p>
    #           </form>
    #         </body>
    #         </html>
    #         """
    #         return HttpResponse(html)

    #     # POST -> przetwarzamy plik
    #     csv_file = request.FILES.get("csv_file")
    #     delimiter = request.POST.get("delimiter") or ";"

    #     if not csv_file:
    #         messages.error(request, "Nie wybrano pliku CSV.")
    #         return HttpResponseRedirect(reverse("admin:sklep_produkt_changelist"))

    #     try:
    #         data = csv_file.read().decode("utf-8")
    #     except UnicodeDecodeError:
    #         messages.error(request, "Nie udało się odczytać pliku jako UTF-8.")
    #         return HttpResponseRedirect(reverse("admin:sklep_produkt_changelist"))

    #     reader = csv.DictReader(io.StringIO(data), delimiter=delimiter)

    #     created = 0
    #     updated = 0

    #     for row in reader:
    #         sku = (row.get("SKU") or "").strip()
    #         if not sku:
    #             continue

    #         produkt, is_created = Produkt.objects.get_or_create(sku=sku)

    #         # --- PODSTAWOWE POLA ---
    #         produkt.rodzaj = (row.get("Rodzaj") or "simple").strip()
    #         produkt.gtin = (row.get("GTIN, UPC, EAN lub ISBN") or "").strip()
    #         produkt.nazwa = (row.get("Nazwa") or "").strip()
    #         produkt.krotki_opis = row.get("Krótki opis") or ""
    #         produkt.opis = row.get("Opis") or ""

    #         produkt.opublikowano = parse_bool(row.get("Opublikowano"))
    #         produkt.wyrozniony = parse_bool(row.get("Wyróżniony produkt?"))
    #         produkt.widocznosc_katalogu = (
    #             row.get("Widoczność w katalogu") or "visible"
    #         )

    #         dt_start = row.get("Data rozpoczęcia promocji")
    #         dt_end = row.get("Data zakończenia promocji")
    #         produkt.data_promocji_od = parse_datetime(dt_start) if dt_start else None
    #         produkt.data_promocji_do = parse_datetime(dt_end) if dt_end else None

    #         produkt.status_podatku = row.get("Status podatku") or "taxable"
    #         produkt.klasa_podatkowa = row.get("Klasa podatkowa") or ""

    #         produkt.w_magazynie = parse_bool(row.get("W magazynie?"))
    #         produkt.stan_magazynowy = parse_int(row.get("Stan magazynowy"), 0)
    #         produkt.niski_stan_magazynowy = parse_int(
    #             row.get("Niski stan magazynowy"), 0
    #         )

    #         produkt.pozwalac_na_zamowienia_oczekujace = (
    #             row.get(
    #                 "Pozwalać na zamówienia oczekujące (na dostawę do magazynu)?"
    #             )
    #             or "no"
    #         )
    #         produkt.sprzedawany_pojedynczo = parse_bool(
    #             row.get("Sprzedawany pojedynczo?")
    #         )

    #         waga_kg = row.get("Waga (kg)")
    #         d = parse_decimal(waga_kg)
    #         if d is not None:
    #             produkt.waga_gram = d * Decimal("1000")

    #         produkt.dlugosc_cm = parse_decimal(row.get("Długość (cm)"))
    #         produkt.szerokosc_cm = parse_decimal(row.get("Szerokość (cm)"))
    #         produkt.wysokosc_cm = parse_decimal(row.get("Wysokość (cm)"))

    #         produkt.wlacz_opinie = parse_bool(
    #             row.get("Włącz opinie klientów?")
    #         )
    #         produkt.notatka_do_zakupu = row.get("Notatka do zakupu") or ""

    #         produkt.cena_promocyjna = parse_decimal(row.get("Cena promocyjna"))
    #         produkt.cena = parse_decimal(row.get("Cena")) or Decimal("0")

    #         produkt.kategorie = row.get("Kategorie") or ""
    #         produkt.znaczniki = row.get("Znaczniki") or ""
    #         produkt.klasa_wysylkowa = row.get("Klasa wysyłkowa") or ""
    #         produkt.obrazki = row.get("Obrazki") or ""

    #         produkt.nadrzedny = row.get("Nadrzędny") or ""
    #         produkt.produkty_grupowe = row.get("Produkty grupowe") or ""
    #         produkt.zewnetrzny_url = row.get("Zewnętrzny adres URL") or ""
    #         produkt.tekst_przycisku = row.get("Tekst przycisku") or ""
    #         produkt.pozycja = parse_int(row.get("Pozycja"), 0)
    #         produkt.marki_wp = row.get("Marki") or ""

    #         # --- ATRYBUTY 1–17: mapowanie po nazwie atrybutu ---
    #         for i in range(1, 18):
    #             name_col = f"Nazwa atrybutu {i}"
    #             value_col = f"Wartości atrybutu {i}"

    #             name = (row.get(name_col) or "").strip()
    #             value = (row.get(value_col) or "").strip()

    #             if not name:
    #                 continue

    #             if name == "Marka":
    #                 produkt.marka = value

    #             elif name == "Kamień":
    #                 produkt.kamien = value

    #             elif name.startswith("Karat (centralny)"):
    #                 produkt.karaty_centralne = parse_decimal(value)

    #             elif name.startswith("Karat (wypełnienie)"):
    #                 produkt.karaty_boczne = parse_decimal(value)

    #             elif name.startswith("Barwa (wypełnienie)"):
    #                 produkt.barwa_wypelnienia = value

    #             elif name == "Kolor":
    #                 produkt.kolor_kamienia = value

    #             elif name == "Rodzaj szlifu":
    #                 produkt.rodzaj_szlifu_ogolny = value

    #             elif name.startswith("Czystość wypełnienia"):
    #                 produkt.czystosc_boczna = value

    #             elif name == "Materiał":
    #                 produkt.metal = value

    #             elif name == "Próba Materiału":
    #                 produkt.proba_materialu = value

    #             elif name == "Kolor Materiału":
    #                 produkt.kolor_metalu = value

    #             elif name.startswith("Waga (gram)"):
    #                 produkt.waga_gram = parse_decimal(value)

    #             elif name == "Rozmiar":
    #                 produkt.rozmiar = value

    #         kat = (produkt.kategorie or "").lower()
    #         if "pierścionk" in kat:
    #             produkt.kategoria_bizuterii = "PIERSCIONEK"
    #         elif "naszyjnik" in kat:
    #             produkt.kategoria_bizuterii = "NASZYJNIK"
    #         elif "bransole" in kat or "bransolet" in kat:
    #             produkt.kategoria_bizuterii = "BRANSOLETKA"
    #         elif "kolczyk" in kat:
    #             produkt.kategoria_bizuterii = "KOLCZYKI"

    #         produkt.save()

    #         if is_created:
    #             created += 1
    #         else:
    #             updated += 1

    #     messages.success(
    #         request,
    #         f"Import zakończony. Utworzone: {created}, zaktualizowane: {updated}.",
    #     )
    #     return HttpResponseRedirect(reverse("admin:sklep_produkt_changelist"))