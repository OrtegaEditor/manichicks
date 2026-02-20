from django.contrib import admin
from .models import (
    User, Ferme, Batiment, Gamme, Employe, Veterinaire, Client,
    Fournisseur, Lot, Stock, Achat,
    Bande, Pesee, Mortalite, Alimentation, Vente, ProduitVente
)

# Enregistrement simple pour commencer rapidement
admin.site.register(User)
admin.site.register(Ferme)
admin.site.register(Batiment)
admin.site.register(Gamme)
admin.site.register(Employe)
admin.site.register(Veterinaire)
admin.site.register(Client)
admin.site.register(Fournisseur)
admin.site.register(Lot)
admin.site.register(Stock)
admin.site.register(Achat)
admin.site.register(Bande)
admin.site.register(Pesee)
admin.site.register(Mortalite)
admin.site.register(Alimentation)
admin.site.register(Vente)
admin.site.register(ProduitVente)