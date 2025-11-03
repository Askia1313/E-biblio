from django.urls import path
from . import views
from . import gamification_views

app_name = 'lecteur'
urlpatterns = [
    path('', views.accueil, name='accueil'),
    path('catalogue/', views.catalogue, name='catalogue'),
    path('livre/<int:pk>/', views.livre_detail, name='livre_detail'),
    path('livre/<int:pk>/reserver/', views.reserver_livre, name='reserver_livre'),
    path('livre/<int:pk>/telecharger/', views.telecharger_livre_numerique, name='telecharger_livre_numerique'),
    path('mes-emprunts/', views.mes_emprunts, name='mes_emprunts'),
    path('mes-reservations/', views.mes_reservations, name='mes_reservations'),
    path('reservation/<int:pk>/annuler/', views.annuler_reservation, name='annuler_reservation'),
    path('profil/', views.profil, name='profil'),
    path('livre/<int:pk>/noter/', views.noter_livre, name='noter_livre'),
    path('livre/<int:pk>/commenter/', views.commenter_livre, name='commenter_livre'),
    path('livre/<int:pk>/liker/', views.liker_livre, name='liker_livre'),
    path('collections/', views.collections_list, name='collections_list'),
    path('collections/<int:pk>/', views.collection_detail, name='collection_detail'),
    path('chat/', views.chat_general, name='chat_general'),
    path('api/chat/messages/', views.api_chat_messages, name='api_chat_messages'),
    path('api/collections/', views.api_collections, name='api_collections'),
    path('collections/<int:collection_id>/chat/', views.collection_chat, name='collection_chat'),
    path('api/collection/<int:collection_id>/chat/messages/', views.api_collection_chat_messages, name='api_collection_chat_messages'),
    path('livre/<int:pk>/recommandations/', views.get_recommendations, name='get_recommendations'),
    path('recommandations/', views.recommendations, name='recommendations'),
    path('chatbot/', views.chatbot_page, name='chatbot_page'),
    path('api/chatbot/', views.chatbot_api, name='chatbot_api'),
    
    # Gamification et Concept de la Semaine
    path('concept-semaine/', gamification_views.concept_semaine, name='concept_semaine'),
    path('concours/<int:concept_id>/', gamification_views.concours_samedi, name='concours_samedi'),
    path('api/concours/<int:concept_id>/soumettre/', gamification_views.api_soumettre_concours, name='api_soumettre_concours'),
    path('classement/', gamification_views.classement_global, name='classement_global'),
    path('profil-gamification/', gamification_views.profil_gamification, name='profil_gamification'),
]
