from django.urls import path
from . import views

app_name = 'lecteur'
urlpatterns = [
    path('', views.accueil, name='accueil'),
    path('catalogue/', views.catalogue, name='catalogue'),
    path('livre/<int:pk>/', views.livre_detail, name='livre_detail'),
    path('livre/<int:pk>/reserver/', views.reserver_livre, name='reserver_livre'),
    path('mes-emprunts/', views.mes_emprunts, name='mes_emprunts'),
    path('mes-reservations/', views.mes_reservations, name='mes_reservations'),
    path('reservation/<int:pk>/annuler/', views.annuler_reservation, name='annuler_reservation'),
    path('profil/', views.profil, name='profil'),
    path('livre/<int:pk>/noter/', views.noter_livre, name='noter_livre'),
    path('livre/<int:pk>/commenter/', views.commenter_livre, name='commenter_livre'),
    path('livre/<int:pk>/liker/', views.liker_livre, name='liker_livre'),
]
