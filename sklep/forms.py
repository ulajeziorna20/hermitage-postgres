from django import forms


class WooImportForm(forms.Form):
    csv_file = forms.FileField(label="Plik CSV z WooCommerce")
    delimiter = forms.CharField(
        label="Separator",
        required=False,
        initial=";",
        help_text='Najczęściej ";" albo "\\t" (tab). Zostaw puste, żeby użyć ";".',
    )
