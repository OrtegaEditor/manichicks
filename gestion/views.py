from django.shortcuts import render, redirect, get_object_or_404
from django.db import transaction
from django.db.models import Sum, Count, Q, F, ProtectedError
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from .forms import VenteForm
# Tout en haut de gestion/views.py
from .models import (
    Bande, 
    Mortalite, 
    Stock, 
    Vente, 
    Veterinaire, 
    Intervention,     
    ProtocoleVaccinal, 
    Depense
)
import json

# Import unique et propre de tous tes modèles et formulaires
from .models import (
    Stock, Alimentation, Vente, Bande, Client, 
    Mortalite, User, Pesee, Gamme, Veterinaire, 
    ProtocoleVaccinal, Vaccination
)
from .forms import StockForm, BandeForm, VenteForm

# --- VUES DE BASE ---

def test_base(request):
    return render(request, 'test_base.html')

@login_required
def dashboard(request):
    today = timezone.now().date()
    this_month_start = today.replace(day=1)

    total_bandes = Bande.objects.count()
    bandes_actives_qs = Bande.objects.filter(statut__in=['croissance', 'prete'])
    bandes_actives_count = bandes_actives_qs.count()

    # Calcul poulets en élevage
    poulets_init_total = bandes_actives_qs.aggregate(total=Sum('nb_poulets_init'))['total'] or 0
    mortalites_total = Mortalite.objects.filter(bande__statut__in=['croissance', 'prete']).aggregate(total=Sum('nombre'))['total'] or 0
    poulets_en_elevage = max(0, poulets_init_total - mortalites_total)

    ventes_mois = Vente.objects.filter(date__gte=this_month_start).aggregate(total=Sum('prix_total'))['total'] or 0
    stocks_en_alerte = Stock.objects.filter(quantite_actuelle__lte=F('seuil_alerte')).count()
    mortalite_7j = Mortalite.objects.filter(date__gte=today - timedelta(days=7)).aggregate(total=Sum('nombre'))['total'] or 0

    context = {
        'total_bandes': total_bandes,
        'bandes_actives': bandes_actives_count,
        'poulets_en_elevage': poulets_en_elevage,
        'ventes_mois': ventes_mois,
        'stocks_en_alerte': stocks_en_alerte,
        'mortalite_7j': mortalite_7j,
        'user_role_display': dict(User.ROLE_CHOICES).get(request.user.role, request.user.role),
    }
    return render(request, 'dashboard.html', context)

# --- GESTION DES BANDES ---

@login_required
def bandes_list(request):
    if request.method == 'POST':
        form = BandeForm(request.POST)
        if form.is_valid():
            bande = form.save()
            messages.success(request, f'Bande {bande.id} créée avec succès !')
            return redirect('bandes_list')
    else:
        form = BandeForm()

    bandes = Bande.objects.select_related('gamme', 'batiment').prefetch_related('employe_responsable')
    for bande in bandes:
        bande.mortalite_cumulee = bande.mortalite_set.aggregate(total=Sum('nombre'))['total'] or 0

    return render(request, 'bandes.html', {'bandes': bandes, 'form': form})

@login_required
def supprimer_bande(request, pk):
    if request.method == "POST":
        bande = get_object_or_404(Bande, pk=pk)
        try:
            bande.delete()
            messages.success(request, f"La bande n°{pk} a été supprimée.")
        except ProtectedError:
            messages.error(request, "Impossible de supprimer cette bande car des données y sont liées.")
    return redirect('bandes_list')

@login_required
def modifier_bande(request, pk):
    bande = get_object_or_404(Bande, pk=pk)
    form = BandeForm(request.POST or None, instance=bande)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Mise à jour réussie.")
        return redirect('bandes_list')
    return render(request, 'modifier_bande.html', {'form': form, 'bande': bande})

@login_required
def detail_bande(request, pk):
    bande = get_object_or_404(Bande, pk=pk)
    pesees = bande.pesee_set.all().order_by('-date')
    return render(request, 'detail_bande.html', {'bande': bande, 'pesees': pesees})

# --- GESTION DES STOCKS ---

@login_required
def liste_stocks(request):
    query = request.GET.get('q')
    articles = Stock.objects.filter(Q(nom__icontains=query) | Q(type_aliment__icontains=query)) if query else Stock.objects.all()
    
    if request.method == 'POST':
        form = StockForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('stocks_list')
    else:
        form = StockForm()

    context = {
        'articles': articles,
        'form': form,
        'nb_alertes': Stock.objects.filter(quantite_actuelle__lte=F('seuil_alerte')).count(),
        'total_kg': Stock.objects.filter(unite='kg').aggregate(total=Sum('quantite_actuelle'))['total'] or 0,
    }
    return render(request, 'gestion_stocks.html', context)

# --- VENTES ---

@login_required
def liste_ventes(request):
    ventes = Vente.objects.all().order_by('-date')
    
    # Traitement du formulaire
    if request.method == 'POST':
        form = VenteForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    vente = form.save(commit=False)
                    bande = vente.bande
                    if bande.nb_poulets_init >= vente.quantite_vendue:
                        bande.nb_poulets_init -= vente.quantite_vendue
                        if bande.nb_poulets_init == 0: 
                            bande.statut = 'vendue'
                        bande.save()
                        vente.save()
                        messages.success(request, "Vente enregistrée avec succès !")
                        return redirect('ventes_list') # Vérifiez le nom de votre URL
                    else:
                        messages.error(request, "Stock insuffisant dans cette bande !")
            except Exception as e:
                messages.error(request, f"Erreur lors de l'enregistrement : {e}")
    else:
        form = VenteForm()

    # Données pour le graphique
    today = timezone.now().date()
    labels, data_values = [], []
    for i in range(7):
        jour = today - timedelta(days=6-i)
        labels.append(jour.strftime("%d %b"))
        total = Vente.objects.filter(date=jour).aggregate(Sum('prix_total'))['prix_total__sum'] or 0
        data_values.append(float(total))

    # Dictionnaire des prix pour le JavaScript
    bandes_actives = Bande.objects.filter(nb_poulets_init__gt=0)
    prix_dict = {b.id: float(b.gamme.prix_vente_unitaire) for b in bandes_actives if b.gamme}

    context = {
        'ventes': ventes,
        'ca_total': Vente.objects.aggregate(Sum('prix_total'))['prix_total__sum'] or 0,
        'poulets_vendus': Vente.objects.aggregate(Sum('quantite_vendue'))['quantite_vendue__sum'] or 0,
        'nb_transactions': ventes.count(),
        'labels_json': json.dumps(labels),
        'data_json': json.dumps(data_values),
        'prix_bandes_json': json.dumps(prix_dict),
        'form': form,
    }
    return render(request, 'ventes.html', context)
# --- MENU SANTÉ PRO ---

@login_required
def menu_sante(request):
    today = timezone.now().date()
    
    # 1. Données de base
    mortalites = Mortalite.objects.all().order_by('-date')
    interventions = Veterinaire.objects.all().order_by('-date')
    bandes_actives = Bande.objects.filter(statut__in=['croissance', 'prete'])

    # 2. KPI
    total_morts = mortalites.aggregate(Sum('nombre'))['nombre__sum'] or 0
    total_init = Bande.objects.aggregate(Sum('nb_poulets_init'))['nb_poulets_init__sum'] or 1
    taux_mortalite = round((total_morts / total_init) * 100, 2)
    derniere_visite = interventions.first()
    frais_veto_total = interventions.aggregate(Sum('cout'))['cout__sum'] or 0
    cout_sante_par_sujet = round(frais_veto_total / total_init, 2)
    manque_a_gagner = total_morts * 2800

    # 3. Alertes
    alertes = []
    morts_24h = mortalites.filter(date=today).aggregate(Sum('nombre'))['nombre__sum'] or 0
    if morts_24h > (total_init * 0.01):
        alertes.append({"niveau": "danger", "message": f"Hausse critique : {morts_24h} morts en 24h !"})

    # 4. Graphique Mortalité (14 jours)
    labels, data_pertes = [], []
    for i in range(14):
        d = today - timedelta(days=13-i)
        labels.append(d.strftime("%d/%m"))
        count = mortalites.filter(date=d).aggregate(Sum('nombre'))['nombre__sum'] or 0
        data_pertes.append(count)

    # 5. Module Prévention (Vaccins)
    rappels_vaccins = []
    protocoles = ProtocoleVaccinal.objects.all().order_by('jour_application')
    for bande in bandes_actives:
        for p in protocoles:
            # Utilisation de 'date_entree' (vérifie le nom dans ton modèle Bande)
            date_prevue = bande.date_entree + timedelta(days=p.jour_application)
            diff = (date_prevue - today).days
            if -3 <= diff <= 7:
                rappels_vaccins.append({
                    'bande': bande, 'vaccin': p.nom, 'date': date_prevue,
                    'statut': "Urgent" if diff < 0 else ("Aujourd'hui" if diff == 0 else f"J-{diff}"),
                    'niveau': "danger" if diff < 0 else ("warning" if diff == 0 else "info")
                })

    context = {
        'taux_mortalite': taux_mortalite,
        'total_morts': total_morts,
        'derniere_visite': derniere_visite,
        'alertes': alertes,
        'manque_a_gagner': manque_a_gagner,
        'cout_sante_par_sujet': cout_sante_par_sujet,
        'labels_json': json.dumps(labels),
        'data_json': json.dumps(data_pertes),
        'interventions': interventions[:5],
        'rappels_vaccins': rappels_vaccins,
    }
    return render(request, 'sante_pro.html', context)



# À ajouter à la fin de gestion/views.py

@login_required
def modifier_stock(request, pk):
    article = get_object_or_404(Stock, pk=pk)
    if request.method == 'POST':
        form = StockForm(request.POST, instance=article)
        if form.is_valid():
            form.save()
            messages.success(request, f"L'article {article.nom} a été mis à jour.")
    return redirect('stocks_list')

@login_required
def supprimer_stock(request, pk):
    article = get_object_or_404(Stock, pk=pk)
    if request.method == 'POST':
        nom = article.nom
        article.delete()
        messages.success(request, f"L'article {nom} a été supprimé du stock.")
    return redirect('stocks_list')


@login_required
def menu_sante(request):
    today = timezone.now().date()
    
    # 1. RÉCUPÉRATION DES DONNÉES (Correction ici)
    mortalites = Mortalite.objects.all().order_by('-date')
    interventions = Intervention.objects.all().order_by('-date') # Changé de Veterinaire à Intervention
    bandes_actives = Bande.objects.filter(statut__in=['croissance', 'prete'])

    # 2. CALCUL DES KPI
    total_morts = mortalites.aggregate(Sum('nombre'))['nombre__sum'] or 0
    total_init = Bande.objects.aggregate(Sum('nb_poulets_init'))['nb_poulets_init__sum'] or 1
    taux_mortalite = round((total_morts / total_init) * 100, 2)
    
    derniere_visite = interventions.first()
    frais_veto_total = interventions.aggregate(Sum('cout'))['cout__sum'] or 0

    # 3. ANALYSE AUTOMATIQUE
    alertes = []
    morts_24h = mortalites.filter(date=today).aggregate(Sum('nombre'))['nombre__sum'] or 0
    if morts_24h > (total_init * 0.01): 
        alertes.append({"niveau": "danger", "message": f"Hausse critique : {morts_24h} morts ces dernières 24h !"})

    # 4. GRAPHIQUE (14 jours)
    labels, data_pertes = [], []
    for i in range(14):
        d = today - timedelta(days=13-i)
        labels.append(d.strftime("%d/%m"))
        count = mortalites.filter(date=d).aggregate(Sum('nombre'))['nombre__sum'] or 0
        data_pertes.append(count)

    # 5. MODULE PRÉVENTION (VACCINS)
    rappels_vaccins = []
    protocoles = ProtocoleVaccinal.objects.all().order_by('jour_application')

    for bande in bandes_actives:
        # Utilisation de date_entree ou date_arrivee selon ton modele
        for p in protocoles:
            date_prevue = bande.date_entree + timedelta(days=p.jour_application)
            diff = (date_prevue - today).days
            if -3 <= diff <= 7: 
                rappels_vaccins.append({
                    'bande': bande,
                    'vaccin': p.nom,
                    'date': date_prevue,
                    'statut': "En retard" if diff < 0 else ("Aujourd'hui" if diff == 0 else f"Dans {diff} jours"),
                    'niveau': "danger" if diff < 0 else ("warning" if diff == 0 else "info")
                })

    context = {
        'taux_mortalite': taux_mortalite,
        'total_morts': total_morts,
        'derniere_visite': derniere_visite,
        'alertes': alertes,
        'labels_json': json.dumps(labels),
        'data_json': json.dumps(data_pertes),
        'interventions': interventions[:5],
        'mortalites': mortalites[:10],
        'rappels_vaccins': rappels_vaccins,
    }
    return render(request, 'sante_pro.html', context)


@login_required
@login_required
def rapport_financier(request):
    # 1. ENTRÉES (Ventes) - Déjà corrigé
    total_ventes = Vente.objects.aggregate(Sum('prix_total'))['prix_total__sum'] or 0
    
    # 2. SORTIES
    # On retire la ligne Stock.objects.aggregate(Sum('prix_unitaire')) qui cause l'erreur
    total_veto = Intervention.objects.aggregate(Sum('cout'))['cout__sum'] or 0
    total_depenses_diverses = Depense.objects.aggregate(Sum('montant'))['montant__sum'] or 0
    
    # Somme des sorties réelles
    total_sorties = total_veto + total_depenses_diverses
    
    # 3. BÉNÉFICE
    benefice = total_ventes - total_sorties
    
    dernieres_depenses = Depense.objects.all().order_by('-date')[:10]
    
    context = {
        'total_ventes': total_ventes,
        'total_sorties': total_sorties,
        'benefice': benefice,
        'dernieres_depenses': dernieres_depenses,
    }
    return render(request, 'rapports.html', context)


# git add .
# git commit -m "Description de la modification"
# git push