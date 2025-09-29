from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.utils import timezone
from datetime import timedelta
from authentification.models import Livre, CustomUser, Emprunt, Reservation, Note, Commentaire, LikeLivre
from bibliothequaire.models import ExemplaireLivre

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
            messages.success(request, "Livre ajouté à vos favoris ❤️")
        else:
            messages.info(request, "Livre retiré de vos favoris")
    
    return redirect('lecteur:livre_detail', pk=pk)
