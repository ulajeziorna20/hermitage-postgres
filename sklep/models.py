from django.db import models
from django.core.exceptions import ValidationError
from decimal import Decimal, InvalidOperation


class Produkt(models.Model):
    # --- SŁOWNIKI (choices) ---

    RODZAJE = [
        ("simple", "Prosty produkt"),
        ("variable", "Produkt z wariantami"),
        ("external", "Produkt zewnętrzny"),
    ]

    STATUSY_WIDOCZNOSCI = [
        ("visible", "Widoczny"),
        ("catalog", "Tylko katalog"),
        ("search", "Tylko wyszukiwarka"),
        ("hidden", "Ukryty"),
    ]

    STATUSY_PODATKU = [
        ("taxable", "Opodatkowany"),
        ("none", "Bez podatku"),
        ("shipping", "Tylko wysyłka"),
    ]

    BACKORDERS = [
        ("no", "Nie"),
        ("notify", "Pozwól, powiadom klienta"),
        ("yes", "Pozwól"),
    ]

    KATEGORIE_BIZUTERII = [
        ("PIERSCIONEK", "Pierścionki"),
        ("NASZYJNIK", "Naszyjniki"),
        ("BRANSOLETKA", "Bransoletki"),
        ("KOLCZYKI", "Kolczyki"),
        ("INNE", "Inne"),
    ]

    # --- SEKCJA: PODSTAWOWE DANE (SPRZEDAWCY NA WIERZCHU) ---

    sku = models.CharField("SKU", max_length=200, unique=True)
    nazwa = models.CharField("Nazwa", max_length=255)
    krotki_opis = models.TextField("Krótki opis", blank=True)
    opis = models.TextField("Opis", blank=True)

    kategoria_bizuterii = models.CharField(
        "Kategoria biżuterii",
        max_length=100,
        choices=KATEGORIE_BIZUTERII,
        default="PIERSCIONKI",
    )

    marka = models.CharField("Marka", max_length=200, blank=True)

    publikowac_online = models.BooleanField(
        "Publikować w sklepie online?",
        default=True,
    )

    cena = models.DecimalField("Cena", max_digits=10, decimal_places=2, default=0)
    cena_promocyjna = models.DecimalField(
        "Cena promocyjna",
        max_digits=10, decimal_places=2,
        null=True,
        blank=True,
        default=0
    )

    w_magazynie = models.BooleanField("W magazynie?", default=True)
    stan_magazynowy = models.IntegerField("Stan magazynowy", default=1)
    niski_stan_magazynowy = models.IntegerField(
        "Próg niskiego stanu",
        null=True,
        blank=True,
    )

    # --- PARAMETRY FIZYCZNE / BIŻUTERIA ---

    metal = models.CharField("Materiał (metal)", max_length=200, blank=True)
    proba_materialu = models.CharField("Próba materiału", max_length=50, blank=True)
    kolor_metalu = models.CharField("Kolor metalu", max_length=50, blank=True)

    waga_gram = models.DecimalField(
        "Waga (gram)",
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
    )

    rozmiar = models.CharField(
        "Rozmiar",
        max_length=50,
        blank=True,
        help_text="Wypełnij dla pierścionków (np. 13 (53mm))",
    )

    kamien = models.CharField("Kamień", max_length=200, blank=True)
    ma_kamien_centralny = models.BooleanField("Ma kamień centralny", default=False)
    ma_kamienie_boczne = models.BooleanField("Ma kamienie boczne", default=False)

    karaty_centralne = models.DecimalField(
        "Karaty (centralny)",
        max_digits=6,
        decimal_places=3,
        null=True,
        blank=True,
    )
    karaty_boczne = models.DecimalField(
        "Karaty (wypełnienie/boczne)",
        max_digits=6,
        decimal_places=3,
        null=True,
        blank=True,
    )
    karaty_ogol = models.DecimalField(
        "Karaty (łącznie)",
        max_digits=6,
        decimal_places=3,
        null=True,
        blank=True,
    )

    barwa_centralna = models.CharField("Barwa (centralny)", max_length=50, blank=True)
    barwa_wypelnienia = models.CharField(
        "Barwa (wypełnienie)",
        max_length=50,
        blank=True,
    )
    barwa_ogolna = models.CharField("Barwa (ogólna)", max_length=50, blank=True)

    kolor_kamienia = models.CharField("Kolor kamienia", max_length=50, blank=True)

    rodzaj_szlifu_centralny = models.CharField(
        "Rodzaj szlifu (centralny)",
        max_length=200,
        blank=True,
    )
    rodzaj_szlifu_boczny = models.CharField(
        "Rodzaj szlifu (boczne)",
        max_length=200,
        blank=True,
    )
    rodzaj_szlifu_ogolny = models.CharField(
        "Rodzaj szlifu (ogólny)",
        max_length=200,
        blank=True,
    )

    jakosc_szlifu_centralny = models.CharField(
        "Jakość szlifu (centralny)",
        max_length=200,
        blank=True,
    )
    jakosc_szlifu_boczny = models.CharField(
        "Jakość szlifu (boczne)",
        max_length=200,
        blank=True,
    )
    jakosc_szlifu_ogolna = models.CharField(
        "Jakość szlifu (ogólna)",
        max_length=200,
        blank=True,
    )

    czystosc_centralna = models.CharField(
        "Czystość (centralny)",
        max_length=200,
        blank=True,
    )
    czystosc_boczna = models.CharField(
        "Czystość (boczne)",
        max_length=200,
        blank=True,
    )
    czystosc_ogolna = models.CharField(
        "Czystość (ogólna)",
        max_length=200,
        blank=True,
    )

    # --- KATEGORIE / TAGI / OBRAZKI POD WOO ---

    kategorie = models.CharField(
        "Kategorie (WP)",
        max_length=255,
        blank=True,
        help_text='Np. "Pierścionki"',
    )
    znaczniki = models.CharField(
        "Znaczniki (tagi)",
        max_length=255,
        blank=True,
        help_text='Np. "diament, pierścionek, złoto"',
    )
    klasa_wysylkowa = models.CharField("Klasa wysyłkowa", max_length=200, blank=True)

    obrazki = models.TextField(
        "Obrazki (URL-e, rozdzielone przecinkiem)",
        blank=True,
        help_text="URL-e zdjęć oddzielone przecinkami",
    )

    upsells = models.ManyToManyField(
        "self",
        blank=True,
        symmetrical=False,
        related_name="powiazane_upsell",
        verbose_name="Sprzedaż dodatkowa (upsell)",
    )
    cross_sells = models.ManyToManyField(
        "self",
        blank=True,
        symmetrical=False,
        related_name="powiazane_cross_sell",
        verbose_name="Sprzedaż krzyżowa (cross-sell)",
    )

    # --- USTAWIENIA WOO / TECHNICZNE POD CSV ---

    rodzaj = models.CharField(
        "Rodzaj produktu (Woo)",
        max_length=20,
        choices=RODZAJE,
        default="simple",
    )
    gtin = models.CharField(
        "GTIN / EAN / UPC / ISBN",
        max_length=200,
        blank=True,
    )

    opublikowano = models.BooleanField("Opublikowano", default=True)
    wyrozniony = models.BooleanField("Wyróżniony produkt", default=False)
    widocznosc_katalogu = models.CharField(
        "Widoczność w katalogu",
        max_length=20,
        choices=STATUSY_WIDOCZNOSCI,
        default="visible",
    )

    data_promocji_od = models.DateTimeField(
        "Data rozpoczęcia promocji",
        null=True,
        blank=True,
    )
    data_promocji_do = models.DateTimeField(
        "Data zakończenia promocji",
        null=True,
        blank=True,
    )

    status_podatku = models.CharField(
        "Status podatku",
        max_length=20,
        choices=STATUSY_PODATKU,
        default="taxable",
    )
    klasa_podatkowa = models.CharField("Klasa podatkowa", max_length=50, blank=True)

    pozwalac_na_zamowienia_oczekujace = models.CharField(
        "Zamówienia oczekujące (backorder)",
        max_length=10,
        choices=BACKORDERS,
        default="no",
    )
    sprzedawany_pojedynczo = models.BooleanField("Sprzedawany pojedynczo", default=False)

    dlugosc_cm = models.DecimalField(
        "Długość (cm)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    szerokosc_cm = models.DecimalField(
        "Szerokość (cm)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    wysokosc_cm = models.DecimalField(
        "Wysokość (cm)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )

    wlacz_opinie = models.BooleanField("Włącz opinie klientów", default=True)
    notatka_do_zakupu = models.TextField("Notatka do zakupu", blank=True)

    nadrzedny = models.CharField(
        "Nadrzędny produkt (ID/SKU)",
        max_length=200,
        blank=True,
    )
    produkty_grupowe = models.CharField(
        "Produkty grupowe (lista ID/SKU)",
        max_length=255,
        blank=True,
    )

    zewnetrzny_url = models.URLField("Zewnętrzny adres URL", blank=True)
    tekst_przycisku = models.CharField(
        "Tekst przycisku",
        max_length=200,
        blank=True,
    )

    pozycja = models.IntegerField("Pozycja (sortowanie)", default=0)
    marki_wp = models.CharField("Marki (WP)", max_length=255, blank=True)

    url = models.URLField("URL produktu (front)", blank=True)

    # --- INNE / WEWNĘTRZNE ---

    uwagi = models.TextField("Uwagi wewnętrzne", blank=True)
    utworzono = models.DateTimeField("Utworzono", auto_now_add=True)
    zaktualizowano = models.DateTimeField("Zaktualizowano", auto_now=True)

    # --- WALIDACJA DLA BIZUTERII ---

    def clean(self):
        # Przykład: dla pierścionków wymagamy rozmiaru
        if self.kategoria_bizuterii == "PIERSCIONEK" and not self.rozmiar:
            raise ValidationError({"rozmiar": "Dla pierścionka rozmiar jest wymagany."})

    def __str__(self):
        return f"{self.sku} - {self.nazwa}"

