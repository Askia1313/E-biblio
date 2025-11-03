from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.http import JsonResponse, FileResponse
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from datetime import timedelta
from authentification.models import Livre, CustomUser, Emprunt, Reservation, Note, Commentaire, LikeLivre, BookCollection, ChatMessage, CollectionChatMessage
from bibliothequaire.models import ExemplaireLivre
from .ai_service import BookRecommendationAI
import json
import logging

logger = logging.getLogger(__name__)

# Fonction pour vérifier si l'utilisateur est un lecteur
def is_lecteur(user):
    return user.is_authenticated and user.user_type == 'Lecteur'

# Décorateur pour les vues réservées aux lecteurs
def lecteur_required(view_func):
    decorated_view = user_passes_test(is_lecteur)(view_func)
    return decorated_view

@login_required
@lecteur_required
def accueil(request):
    """Page d'accueil du lecteur"""
    user = request.user
    
    # Statistiques du lecteur
    emprunts_actifs = Emprunt.objects.filter(user=user, status='active').count()
    emprunts_en_retard = Emprunt.objects.filter(
        user=user, 
        status='active',
        due_date__lt=timezone.now()
    ).count()
    reservations_actives = Reservation.objects.filter(
        user=user, 
        status__in=['pending', 'ready']
    ).count()
    
    # Livres récemment ajoutés avec préchargement des relations pour les évaluations
    if user.bibliotheque:
        nouveaux_livres = Livre.objects.filter(
            exemplairelivre__bibliotheque=user.bibliotheque
        ).distinct().prefetch_related('likes', 'notes').order_by('-created_at')[:6]
    else:
        nouveaux_livres = Livre.objects.all().prefetch_related('likes', 'notes').order_by('-created_at')[:6]
    
    # Emprunts récents
    emprunts_recents = Emprunt.objects.filter(
        user=user
    ).order_by('-borrowed_date')[:5]
    
    context = {
        'user': user,
        'emprunts_actifs': emprunts_actifs,
        'emprunts_en_retard': emprunts_en_retard,
        'reservations_actives': reservations_actives,
        'nouveaux_livres': nouveaux_livres,
        'emprunts_recents': emprunts_recents,
    }
    
    return render(request, 'lecteur/accueil.html', context)

@login_required
@lecteur_required
def catalogue(request):
    """Catalogue des livres disponibles"""
    query = request.GET.get('q', '')
    categorie_id = request.GET.get('categorie', '')
    auteur_id = request.GET.get('auteur', '')
    
    # Filtrer par bibliothèque de l'utilisateur si définie avec préchargement des évaluations
    if request.user.bibliotheque:
        livres = Livre.objects.filter(
            exemplairelivre__bibliotheque=request.user.bibliotheque
        ).distinct().prefetch_related('likes', 'notes')
    else:
        livres = Livre.objects.all().prefetch_related('likes', 'notes')
    
    # Filtrage par recherche
    if query:
        livres = livres.filter(
            Q(titre__icontains=query) | 
            Q(isbn__icontains=query) | 
            Q(auteurs__last_name__icontains=query) |
            Q(auteurs__first_name__icontains=query)
        ).distinct()
    
    if categorie_id:
        livres = livres.filter(categorie_id=categorie_id)
        
    if auteur_id:
        livres = livres.filter(auteurs__id=auteur_id)
    
    # Pagination
    paginator = Paginator(livres.order_by('titre'), 12)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Pour les filtres
    from authentification.models import Category, Author
    categories = Category.objects.all()
    auteurs = Author.objects.all()
    
    context = {
        'page_obj': page_obj,
        'query': query,
        'categories': categories,
        'auteurs': auteurs,
        'categorie_id': categorie_id,
        'auteur_id': auteur_id,
    }
    
    return render(request, 'lecteur/catalogue.html', context)

@login_required
@lecteur_required
def livre_detail(request, pk):
    """Détail d'un livre"""
    if request.user.bibliotheque:
        livre = get_object_or_404(
            Livre, 
            pk=pk, 
            exemplairelivre__bibliotheque=request.user.bibliotheque
        )
    else:
        livre = get_object_or_404(Livre, pk=pk)
    
    # Vérifier si l'utilisateur peut emprunter ce livre
    peut_reserver = livre.is_available()
    
    # Vérifier si l'utilisateur a déjà une réservation active
    emprunt_actif = Emprunt.objects.filter(
        user=request.user, 
        exemplaire__livre=livre, 
        status__in=['active', 'overdue']
    ).exists()
    
    reservation_existante = Reservation.objects.filter(
        user=request.user, 
        book=livre, 
        status__in=['pending', 'ready']
    ).exists()
    
    # Récupérer les notes, commentaires et likes
    user_note = None
    user_commentaire = None
    user_like = False
    
    if request.user.is_authenticated:
        try:
            user_note = Note.objects.get(user=request.user, livre=livre)
        except Note.DoesNotExist:
            pass
            
        try:
            user_commentaire = Commentaire.objects.get(user=request.user, livre=livre)
        except Commentaire.DoesNotExist:
            pass
            
        user_like = LikeLivre.objects.filter(user=request.user, livre=livre).exists()
    
    # Récupérer tous les commentaires du livre
    commentaires = Commentaire.objects.filter(livre=livre).select_related('user').order_by('-created_at')
    
    # Statistiques
    likes_count = livre.likes.count()
    
    context = {
        'livre': livre,
        'emprunt_actif': emprunt_actif,
        'reservation_existante': reservation_existante,
        'user_note': user_note,
        'user_commentaire': user_commentaire,
        'user_like': user_like,
        'commentaires': commentaires,
        'likes_count': likes_count,
    }
    
    return render(request, 'lecteur/livre_detail.html', context)

@login_required
@lecteur_required
def mes_emprunts(request):
    """Liste des emprunts du lecteur"""
    emprunts = Emprunt.objects.filter(user=request.user).order_by('-borrowed_date')
    
    # Pagination
    paginator = Paginator(emprunts, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    
    return render(request, 'lecteur/mes_emprunts.html', context)

@login_required
@lecteur_required
def mes_reservations(request):
    """Liste des réservations du lecteur"""
    reservations = Reservation.objects.filter(user=request.user).order_by('-reservation_date')
    
    # Pagination
    paginator = Paginator(reservations, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    
    return render(request, 'lecteur/mes_reservations.html', context)

@login_required
@lecteur_required
def reserver_livre(request, pk):
    """Réserver un livre"""
    if request.user.bibliotheque:
        livre = get_object_or_404(
            Livre, 
            pk=pk, 
            exemplairelivre__bibliotheque=request.user.bibliotheque
        )
    else:
        livre = get_object_or_404(Livre, pk=pk)
    
    # Vérifications
    if not livre.is_available():
        messages.error(request, "Ce livre n'est pas disponible pour la réservation.")
        return redirect('lecteur:livre_detail', pk=pk)
    
    # Vérifier si l'utilisateur a déjà une réservation
    if Reservation.objects.filter(
        user=request.user,
        book=livre,
        status__in=['pending', 'ready']
    ).exists():
        messages.error(request, "Vous avez déjà une réservation active pour ce livre.")
        return redirect('lecteur:livre_detail', pk=pk)
    
    # Créer la réservation
    reservation = Reservation.objects.create(
        user=request.user,
        book=livre,
        status='pending'
    )
    
    messages.success(request, f"Votre réservation pour '{livre.titre}' a été enregistrée.")
    return redirect('lecteur:mes_reservations')

@login_required
@lecteur_required
def annuler_reservation(request, pk):
    """Annuler une réservation"""
    reservation = get_object_or_404(Reservation, pk=pk, user=request.user)
    
    if reservation.status in ['pending', 'ready']:
        reservation.status = 'cancelled'
        reservation.save()
        messages.success(request, "Votre réservation a été annulée.")
    else:
        messages.error(request, "Cette réservation ne peut pas être annulée.")
    
    return redirect('lecteur:mes_reservations')

@login_required
@lecteur_required
def profil(request):
    """Profil du lecteur"""
    user = request.user
    
    # Statistiques
    total_emprunts = Emprunt.objects.filter(user=user).count()
    emprunts_actifs = Emprunt.objects.filter(user=user, status='active').count()
    emprunts_en_retard = Emprunt.objects.filter(
        user=user, 
        status='active',
        due_date__lt=timezone.now()
    ).count()
    total_reservations = Reservation.objects.filter(user=user).count()
    
    context = {
        'user': user,
        'total_emprunts': total_emprunts,
        'emprunts_actifs': emprunts_actifs,
        'emprunts_en_retard': emprunts_en_retard,
        'total_reservations': total_reservations,
    }
    
    return render(request, 'lecteur/profil.html', context)


# ====================================================================
# VUES POUR NOTES, COMMENTAIRES ET LIKES
# ====================================================================

@lecteur_required
def noter_livre(request, pk):
    """Permet à un lecteur de noter un livre"""
    livre = get_object_or_404(Livre, pk=pk)
    
    if request.method == 'POST':
        note_value = request.POST.get('note')
        if note_value and 1 <= int(note_value) <= 5:
            note, created = Note.objects.get_or_create(
                user=request.user,
                livre=livre,
                defaults={'note': int(note_value)}
            )
            if not created:
                note.note = int(note_value)
                note.save()
            
            # Mettre à jour la note moyenne du livre
            notes = Note.objects.filter(livre=livre)
            moyenne = sum([n.note for n in notes]) / len(notes)
            livre.note_moyenne = round(moyenne, 2)
            livre.note_count = len(notes)
            livre.save()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'note': note.note,
                    'moyenne': livre.note_moyenne,
                    'count': livre.note_count
                })
            messages.success(request, f"Votre note de {note_value} étoiles a été enregistrée.")
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': 'Note invalide'})
            messages.error(request, "Note invalide. Veuillez choisir entre 1 et 5 étoiles.")
    
    return redirect('lecteur:livre_detail', pk=pk)


@lecteur_required
def commenter_livre(request, pk):
    """Permet à un lecteur de commenter un livre"""
    livre = get_object_or_404(Livre, pk=pk)
    
    if request.method == 'POST':
        contenu = request.POST.get('commentaire', '').strip()
        if contenu:
            commentaire, created = Commentaire.objects.get_or_create(
                user=request.user,
                livre=livre,
                defaults={'contenu': contenu}
            )
            if not created:
                commentaire.contenu = contenu
                commentaire.save()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'commentaire': commentaire.contenu,
                    'user': commentaire.user.get_full_name() or commentaire.user.username,
                    'date': commentaire.created_at.strftime('%d/%m/%Y à %H:%M')
                })
            messages.success(request, "Votre commentaire a été enregistré.")
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': 'Commentaire vide'})
            messages.error(request, "Veuillez saisir un commentaire.")
    
    return redirect('lecteur:livre_detail', pk=pk)


@lecteur_required
def liker_livre(request, pk):
    """Permet à un lecteur de liker/unliker un livre"""
    livre = get_object_or_404(Livre, pk=pk)
    
    if request.method == 'POST':
        like, created = LikeLivre.objects.get_or_create(
            user=request.user,
            livre=livre
        )
        
        if not created:
            # Si le like existe déjà, on le supprime (unlike)
            like.delete()
            liked = False
        else:
            liked = True
        
        likes_count = livre.likes.count()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'liked': liked,
                'likes_count': likes_count
            })
        
        if liked:
            messages.success(request, "Livre ajouté à vos favoris ")
        else:
            messages.info(request, "Livre retiré de vos favoris")
    
    return redirect('lecteur:livre_detail', pk=pk)

# ====================================================================
# VUE POUR TÉLÉCHARGEMENT DE LIVRES NUMÉRIQUES
# ====================================================================

@login_required
@lecteur_required
def telecharger_livre_numerique(request, pk):
    """Permet à un lecteur de télécharger la version numérique d'un livre"""
    # Récupérer le livre
    if request.user.bibliotheque:
        livre = get_object_or_404(
            Livre, 
            pk=pk, 
            exemplairelivre__bibliotheque=request.user.bibliotheque,
            resume_gratuit__isnull=False
        )
    else:
        livre = get_object_or_404(Livre, pk=pk, resume_gratuit__isnull=False)
    
    # Vérifier que le fichier existe
    if not livre.resume_gratuit:
        messages.error(request, "La version numérique de ce livre n'est pas disponible.")
        return redirect('lecteur:livre_detail', pk=pk)
    
    try:
        # Incrémenter le compteur de téléchargements
        livre.download_count += 1
        livre.save(update_fields=['download_count'])
        
        # Enregistrer l'activité de téléchargement
        from authentification.models import UserActivity
        UserActivity.objects.create(
            user=request.user,
            action='reading_start',
            details={'book_id': livre.id, 'title': livre.titre}
        )
        
        # Retourner le fichier
        response = FileResponse(livre.resume_gratuit.open('rb'), as_attachment=True)
        response['Content-Disposition'] = f'attachment; filename="{livre.titre}.pdf"'
        return response
    except Exception as e:
        messages.error(request, f"Erreur lors du téléchargement: {str(e)}")
        return redirect('lecteur:livre_detail', pk=pk)


# ====================================================================
# VUES POUR LE CHAT EN TEMPS RÉEL
# ====================================================================

@login_required
@lecteur_required
@require_http_methods(["GET", "POST"])
def chat_general(request):
    """Affiche le chat général"""
    
    if request.method == 'POST':
        # Créer un nouveau message
        contenu = request.POST.get('contenu', '').strip()
        
        if contenu:
            message = ChatMessage.objects.create(
                auteur=request.user,
                contenu=contenu
            )
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': message.to_dict()})
            
            return redirect('lecteur:chat_general')
    
    # GET - Afficher les derniers messages
    messages_list = ChatMessage.objects.select_related('auteur').order_by('-created_at')[:50]  # Derniers 50 messages
    messages_list = list(reversed(messages_list))  # Inverser pour afficher du plus ancien au plus récent
    
    # Récupérer les collections
    collections = BookCollection.objects.filter(is_active=True).order_by('-created_at')
    
    context = {
        'messages': messages_list,
        'collections': collections,
    }
    return render(request, 'lecteur/chat_discord.html', context)


@login_required
@lecteur_required
@require_http_methods(["GET"])
def api_chat_messages(request):
    """API pour récupérer les nouveaux messages du chat général (polling)"""
    last_id = request.GET.get('last_id', 0)
    
    messages_list = ChatMessage.objects.filter(
        id__gt=last_id
    ).select_related('auteur')
    
    return JsonResponse({
        'messages': [msg.to_dict() for msg in messages_list]
    })


@login_required
@lecteur_required
def collection_chat(request, collection_id):
    """Affiche le chat d'une collection"""
    collection = get_object_or_404(BookCollection, id=collection_id, is_active=True)
    
    if request.method == 'POST':
        # Créer un nouveau message
        contenu = request.POST.get('contenu', '').strip()
        
        if contenu:
            message = CollectionChatMessage.objects.create(
                collection=collection,
                auteur=request.user,
                contenu=contenu
            )
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': message.to_dict()})
            
            return redirect('lecteur:collection_chat', collection_id=collection_id)
    
    # GET - Afficher les messages
    messages_list = CollectionChatMessage.objects.filter(collection=collection).select_related('auteur').order_by('-created_at')[:50]
    messages_list = list(reversed(messages_list))  # Inverser pour afficher du plus ancien au plus récent
    
    context = {
        'collection': collection,
        'messages': messages_list,
    }
    return render(request, 'lecteur/collection_chat_discord.html', context)


@login_required
@lecteur_required
@require_http_methods(["GET"])
def api_collection_chat_messages(request, collection_id):
    """API pour récupérer les nouveaux messages d'une collection"""
    collection = get_object_or_404(BookCollection, id=collection_id)
    last_id = request.GET.get('last_id', 0)
    
    messages_list = CollectionChatMessage.objects.filter(
        collection=collection,
        id__gt=last_id
    ).select_related('auteur')
    
    return JsonResponse({
        'messages': [msg.to_dict() for msg in messages_list]
    })


@login_required
@lecteur_required
@require_http_methods(["GET"])
def api_collections(request):
    """API pour récupérer la liste des collections"""
    collections = BookCollection.objects.filter(is_active=True).values('id', 'name').order_by('-created_at')
    
    return JsonResponse({
        'collections': list(collections)
    })


@login_required
@lecteur_required
def get_recommendations(request, pk):
    """Récupère les recommandations basées sur un livre"""
    livre = get_object_or_404(Livre, id=pk)
    
    # Récupérer les livres similaires basés sur:
    # 1. Même auteur
    # 2. Même catégorie
    # 3. Même collection
    
    livres_recommandes = Livre.objects.filter(
        Q(auteur=livre.auteur) |  # Même auteur
        Q(categorie=livre.categorie)  # Même catégorie
    ).exclude(id=pk).distinct()[:6]
    
    return render(request, 'lecteur/recommendations.html', {
        'livre': livre,
        'livres_recommandes': livres_recommandes,
    })


@login_required
@lecteur_required
def recommendations(request):
    """Affiche les recommandations personnalisées pour l'utilisateur"""
    user = request.user
    
    # Récupérer les emprunts de l'utilisateur
    emprunts = Emprunt.objects.filter(user=user).select_related('exemplaire__livre')
    livres_lus = [emprunt.exemplaire.livre for emprunt in emprunts]
    
    if not livres_lus:
        # Si aucun emprunt, recommander les livres populaires
        livres_recommandes = Livre.objects.all().order_by('-nombre_emprunts')[:12]
        collections_recommandees = BookCollection.objects.filter(is_active=True).order_by('-created_at')[:6]
    else:
        # Récupérer les auteurs et catégories des livres lus
        auteur_ids = set()
        categorie_ids = set()
        
        for livre in livres_lus:
            auteur_ids.update(livre.auteurs.values_list('id', flat=True))
            if livre.categorie:
                categorie_ids.add(livre.categorie.id)
        
        # Recommander des livres similaires
        livres_recommandes = Livre.objects.filter(
            Q(auteurs__id__in=auteur_ids) |
            Q(categorie__id__in=categorie_ids)
        ).exclude(id__in=[l.id for l in livres_lus]).distinct()[:12]
        
        # Recommander des collections basées sur les catégories
        collections_recommandees = BookCollection.objects.filter(
            is_active=True
        ).distinct()[:6]
    
    context = {
        'livres_recommandes': livres_recommandes,
        'collections_recommandees': collections_recommandees,
        'livres_lus_count': len(livres_lus),
    }
    return render(request, 'lecteur/recommendations_page.html', context)


# ====================================================================
# VUES POUR LES COLLECTIONS
# ====================================================================

@login_required
@lecteur_required
def collections_list(request):
    """Affiche toutes les collections publiques"""
    collections = BookCollection.objects.filter(is_active=True).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(collections, 12)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    return render(request, 'lecteur/collections_list.html', context)


@login_required
@lecteur_required
def collection_detail(request, pk):
    """Affiche les livres d'une collection"""
    collection = get_object_or_404(BookCollection, pk=pk, is_active=True)
    livres = collection.books.all()
    
    # Pagination
    paginator = Paginator(livres, 12)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'collection': collection,
        'page_obj': page_obj,
    }
    return render(request, 'lecteur/collection_detail.html', context)


# ====================================================================
# CHATBOT IA POUR RECOMMANDATIONS
# ====================================================================

@login_required
@lecteur_required
def chatbot_page(request):
    """Page du chatbot de recommandations"""
    return render(request, 'lecteur/chatbot.html')


@login_required
@lecteur_required
@require_http_methods(["POST"])
def chatbot_api(request):
    """API pour le chatbot - reçoit un message et retourne une réponse"""
    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return JsonResponse({
                'success': False,
                'error': 'Message vide'
            })
        
        # Vérifier si c'est une question sur les livres
        if not BookRecommendationAI.is_book_related_question(user_message):
            return JsonResponse({
                'success': True,
                'response': "Je suis spécialisé en recommandations de livres. Pouvez-vous me décrire le type de livre que vous cherchez? (ex: 'Je cherche un livre d'amour et d'aventure')",
                'books': [],
                'off_topic': True
            })
        
        # Générer la recommandation avec IA
        try:
            result = BookRecommendationAI.generate_recommendation(user_message)
            return JsonResponse(result)
        except Exception as ai_error:
            logger.error(f"Erreur IA: {str(ai_error)}", exc_info=True)
            return JsonResponse({
                'success': True,
                'response': f"Désolé, j'ai eu un problème pour traiter votre demande. Pouvez-vous reformuler? (Erreur: {str(ai_error)[:100]})",
                'books': [],
                'error_occurred': True
            })
    
    except json.JSONDecodeError as json_error:
        logger.error(f"Erreur JSON: {str(json_error)}")
        return JsonResponse({
            'success': False,
            'error': 'Format JSON invalide'
        })
    except Exception as e:
        logger.error(f"Erreur générale: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f"Erreur serveur: {str(e)[:100]}"
        })
