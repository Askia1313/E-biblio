from django.urls import path
from . import views

app_name = 'bibliothequaire'
urlpatterns = [
    path('acceuil_bibliothequaire/', views.acceuil_view, name='acceuil_bibliothequaire'),
    path('catalogue/', views.catalogue_view, name='catalogue'),
    path('logout/', views.logout_view, name='logout'),
    
    # Gestion des livres
    path('livres/', views.livre_list, name='livre_list'),
    path('livres/nouveau/', views.livre_create, name='livre_create'),
    path('livres/<int:pk>/', views.livre_detail, name='livre_detail'),
    path('livres/<int:pk>/modifier/', views.livre_update, name='livre_update'),
    path('livres/<int:pk>/supprimer/', views.livre_delete, name='livre_delete'),
    path('livres/<int:pk>/ajouter-exemplaire/', views.livre_add_exemplaire, name='livre_add_exemplaire'),
    
    # Gestion des auteurs
    path('auteurs/', views.auteur_list, name='auteur_list'),
    path('auteurs/nouveau/', views.auteur_create, name='auteur_create'),
    path('auteurs/<int:pk>/', views.auteur_detail, name='auteur_detail'),
    path('auteurs/<int:pk>/modifier/', views.auteur_update, name='auteur_update'),
    path('auteurs/<int:pk>/supprimer/', views.auteur_delete, name='auteur_delete'),
    
    # Gestion des éditeurs
    path('editeurs/', views.editeur_list, name='editeur_list'),
    path('editeurs/nouveau/', views.editeur_create, name='editeur_create'),
    path('editeurs/<int:pk>/', views.editeur_detail, name='editeur_detail'),
    path('editeurs/<int:pk>/modifier/', views.editeur_update, name='editeur_update'),
    path('editeurs/<int:pk>/supprimer/', views.editeur_delete, name='editeur_delete'),
    
    # Gestion des catégories
    path('categories/', views.categorie_list, name='categorie_list'),
    path('categories/nouvelle/', views.categorie_create, name='categorie_create'),
    path('categories/<int:pk>/', views.categorie_detail, name='categorie_detail'),
    path('categories/<int:pk>/modifier/', views.categorie_update, name='categorie_update'),
    path('categories/<int:pk>/supprimer/', views.categorie_delete, name='categorie_delete'),
    
    # Gestion des adhérents
    path('adherents/', views.adherent_list, name='adherent_list'),
    path('adherents/nouveau/', views.adherent_create, name='adherent_create'),
    path('adherents/<int:pk>/', views.adherent_detail, name='adherent_detail'),
    path('adherents/<int:pk>/modifier/', views.adherent_update, name='adherent_update'),
    path('adherents/<int:pk>/supprimer/', views.adherent_delete, name='adherent_delete'),
    path('adherents/<int:pk>/carte/pdf/', views.adherent_card_pdf, name='adherent_card_pdf'),
    
    # Gestion des emprunts
    path('emprunts/', views.emprunt_dashboard, name='emprunt_dashboard'),
    path('emprunts/stats/', views.emprunt_stats, name='emprunt_stats'),
    path('emprunts/liste/', views.emprunt_list, name='emprunt_list'),
    path('emprunts/nouveau/', views.emprunt_create, name='emprunt_create'),
    path('emprunts/<int:pk>/', views.emprunt_detail, name='emprunt_detail'),
    path('emprunts/<int:pk>/retour/', views.emprunt_return, name='emprunt_return'),
    path('emprunts/<int:pk>/prolonger/', views.emprunt_extend, name='emprunt_extend'),
    
    # Gestion des réservations
    path('reservations/', views.reservation_list, name='reservation_list'),
    path('reservations/<int:pk>/', views.reservation_detail, name='reservation_detail'),
    path('reservations/<int:pk>/statut/', views.reservation_update_status, name='reservation_update_status'),
    path('reservations/<int:pk>/annuler/', views.reservation_cancel, name='reservation_cancel'),

    # Gestion des exemplaires perdus
    path('exemplaires/perdus/', views.exemplaires_perdus_list, name='livres_perdus'),
    path('exemplaires/<int:pk>/restaurer/', views.exemplaire_restore, name='exemplaire_restore'),
    
    # API pour la recherche d'adhérents et de livres
    path('api/search/adherent/', views.api_search_adherent, name='api_search_adherent'),
    path('api/search/livre/', views.api_search_livre, name='api_search_livre'),
    
    # Profil utilisateur
    path('profil/', views.profil_utilisateur, name='profil_utilisateur'),
    
    # Vues côté lecteur
    path('lecteur/accueil/', views.lecteur_accueil, name='lecteur_accueil'),
    path('lecteur/mes-emprunts/', views.lecteur_mes_emprunts, name='lecteur_mes_emprunts'),
    path('lecteur/mes-reservations/', views.lecteur_mes_reservations, name='lecteur_mes_reservations'),
    path('lecteur/catalogue/', views.lecteur_catalogue, name='lecteur_catalogue'),
    path('lecteur/livre/<int:pk>/', views.lecteur_livre_detail, name='lecteur_livre_detail'),
    path('lecteur/livre/<int:pk>/reserver/', views.lecteur_reserver_livre, name='lecteur_reserver_livre'),
    path('lecteur/reservation/<int:pk>/annuler/', views.lecteur_annuler_reservation, name='lecteur_annuler_reservation'),
    
    # Gestion des collections
    path('collections/', views.collections_list, name='collections_list'),
    path('collections/creer/', views.creer_collection, name='creer_collection'),
    path('collections/<int:pk>/', views.collection_detail, name='collection_detail'),
    path('collections/<int:pk>/modifier/', views.modifier_collection, name='modifier_collection'),
    path('collections/<int:pk>/supprimer/', views.supprimer_collection, name='supprimer_collection'),
]
