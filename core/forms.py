from django import forms


class ContractCSVImportForm(forms.Form):
    csv_file = forms.FileField()
