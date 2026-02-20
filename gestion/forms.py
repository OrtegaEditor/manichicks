from django import forms
from .models import Bande, Gamme, Batiment, Employe, Stock, Vente, Client

class BandeForm(forms.ModelForm):
    class Meta:
        model = Bande
        fields = ['date_arrivee', 'nb_poulets_init', 'gamme', 'batiment', 'employe_responsable']
        widgets = {
            'date_arrivee': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'nb_poulets_init': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'gamme': forms.Select(attrs={'class': 'form-select'}),
            'batiment': forms.Select(attrs={'class': 'form-select'}),
            'employe_responsable': forms.SelectMultiple(attrs={'class': 'form-select'}),
        }

class StockForm(forms.ModelForm):
    class Meta:
        model = Stock
        fields = ['nom', 'type_aliment', 'quantite_actuelle', 'unite', 'seuil_alerte']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Maïs broyé'}),
            'type_aliment': forms.Select(attrs={'class': 'form-select'}),
            'quantite_actuelle': forms.NumberInput(attrs={'class': 'form-control'}),
            'unite': forms.Select(attrs={'class': 'form-select'}),
            'seuil_alerte': forms.NumberInput(attrs={'class': 'form-control'}),
        }

class VenteForm(forms.ModelForm):
    class Meta:
        model = Vente
        fields = ['client', 'bande', 'quantite_vendue', 'prix_total']
        
        widgets = {
            'client': forms.Select(attrs={
                'class': 'form-select shadow-sm',
                'style': 'border-radius: 10px; border: 1px solid #ced4da;'
            }),
            'bande': forms.Select(attrs={
                'class': 'form-select shadow-sm',
                'id': 'id_bande_select',  # ID pour le JavaScript
                'style': 'border-radius: 10px; border: 1px solid #ced4da;'
            }),
            'quantite_vendue': forms.NumberInput(attrs={
                'class': 'form-control shadow-sm',
                'id': 'id_quantite_input', # ID pour le JavaScript
                'placeholder': 'Nombre de poulets',
                'style': 'border-radius: 10px;'
            }),
            'prix_total': forms.NumberInput(attrs={
                'class': 'form-control shadow-sm',
                'id': 'id_prix_total_input', # ID pour le JavaScript
                'readonly': 'readonly',      # Verrouillé pour le calcul auto
                'placeholder': 'Calcul automatique...',
                'style': 'border-radius: 10px; background-color: #e9ecef;'
            }),
        }

    def __init__(self, *args, **kwargs):
        super(VenteForm, self).__init__(*args, **kwargs)
        # On ne propose que les bandes qui ont encore des poulets
        self.fields['bande'].queryset = Bande.objects.filter(nb_poulets_init__gt=0).exclude(statut='vendue')
        
        self.fields['client'].label = "Sélectionner le client"
        self.fields['bande'].label = "Bande concernée"
        self.fields['quantite_vendue'].label = "Quantité (têtes)"
        self.fields['prix_total'].label = "Prix de vente total (FCFA)"