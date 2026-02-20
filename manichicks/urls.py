from django.contrib import admin
from django.urls import path
from gestion import views  # Import global plus propre

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # --- Accueil & Test ---
    path('', views.dashboard, name='dashboard'),
    path('test/', views.test_base, name='test_base'),

    # --- Gestion des Bandes ---
    path('bandes/', views.bandes_list, name='bandes_list'),
    path('bandes/<int:pk>/', views.detail_bande, name='detail_bande'),
    path('bandes/modifier/<int:pk>/', views.modifier_bande, name='modifier_bande'),
    path('bandes/supprimer/<int:pk>/', views.supprimer_bande, name='supprimer_bande'),

    # --- Gestion des Stocks ---
    path('stocks/', views.liste_stocks, name='stocks_list'),
    path('stocks/modifier/<int:pk>/', views.modifier_stock, name='stock_update'),
    path('stocks/supprimer/<int:pk>/', views.supprimer_stock, name='stock_delete'),

    # --- Ventes & Revenus ---
    path('ventes/', views.liste_ventes, name='ventes_list'), # Note: utilisable avec {% url 'ventes_list' %}

    # --- Santé & Prévention (Le nouveau menu !) ---
    path('sante/', views.menu_sante, name='menu_sante'),
    path('rapports/', views.rapport_financier, name='rapport_financier'),
]
