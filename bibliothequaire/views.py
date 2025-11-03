from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q, Count, Avg, Sum
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.conf import settings
from django.template.loader import render_to_string
from authentification.models import Livre, Author, Publisher, Category, Language, CustomUser, Emprunt, Reservation, BookCollection
from django.http import JsonResponse, HttpResponseRedirect
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from django.db.models.functions import TruncMonth
from bibliothequaire.forms import LivreForm, AuthorForm, PublisherForm, CategoryForm, EmpruntForm, RetourEmpruntForm, ReservationForm, ProlongationEmpruntForm, BookCollectionForm
from authentification.forms import AdherentCreationForm
from bibliothequaire.models import ExemplaireLivre

# Fonction pour vérifier si l'utilisateur est un bibliothécaire
def is_bibliothecaire(user):
    return user.is_authenticated and user.user_type == 'Bibliothecaire'

# Décorateur pour les vues réservées aux bibliothécaires
def bibliothecaire_required(view_func):
    decorated_view = user_passes_test(is_bibliothecaire)(view_func)
    return decorated_view

# Fonction pour vérifier si l'utilisateur est un lecteur
def is_lecteur(user):
    return user.is_authenticated and user.user_type == 'Lecteur'

# Décorateur pour les vues réservées aux lecteurs
def lecteur_required(view_func):
    decorated_view = user_passes_test(is_lecteur)(view_func)
    return decorated_view

def logout_view(request):
    logout(request)
    return redirect('authentification:login')
# Vue d'accueil du bibliothécaire
@login_required
@bibliothecaire_required
def acceuil_view(request):
    # Statistiques pour le tableau de bord - Données réelles
    total_livres = Livre.objects.count()
    total_auteurs = Author.objects.count()
    total_categories = Category.objects.count()
    total_editeurs = Publisher.objects.count()
    
    # Statistiques des adhérents
    total_adherents = CustomUser.objects.filter(user_type='Lecteur').count()
    
    # Statistiques des emprunts
    emprunts_actifs = Emprunt.objects.filter(status='active').count()
    emprunts_en_retard = Emprunt.objects.filter(status='overdue').count()
    
    # Statistiques des réservations
    reservations_en_attente = Reservation.objects.filter(status='pending').count()
    reservations_pret = Reservation.objects.filter(status='ready').count()
    
    # Livres récemment ajoutés
    recent_books = Livre.objects.all().order_by('-created_at')[:5]
    
    # Activité récente (emprunts et retours)
    recent_activity = Emprunt.objects.all().select_related('user', 'exemplaire__livre').order_by('-created_at')[:10]
    
    context = {
        'total_livres': total_livres,
        'total_auteurs': total_auteurs,
        'total_categories': total_categories,
        'total_editeurs': total_editeurs,
        'total_adherents': total_adherents,
        'emprunts_actifs': emprunts_actifs,
        'emprunts_en_retard': emprunts_en_retard,
        'reservations_en_attente': reservations_en_attente,
        'reservations_pret': reservations_pret,
        'recent_books': recent_books,
        'recent_activity': recent_activity,
    }
    
    return render(request, 'Acceuil_bibliotequaire.html', context)

# Vue du tableau de bord du catalogue
@login_required
@bibliothecaire_required
def catalogue_view(request):
    # Statistiques pour le tableau de bord du catalogue, filtrées par bibliothèque
    if request.user.bibliotheque:
        # Compter uniquement les livres qui ont des exemplaires dans la bibliothèque de l'utilisateur
        books_count = Livre.objects.filter(exemplairelivre__bibliotheque=request.user.bibliotheque).distinct().count()
        # Livres récemment ajoutés (avec des exemplaires dans cette bibliothèque)
        recent_books = Livre.objects.filter(exemplairelivre__bibliotheque=request.user.bibliotheque).distinct().order_by('-created_at')[:8]
    else:
        books_count = Livre.objects.count()
        recent_books = Livre.objects.all().order_by('-created_at')[:8]
    
    # Ces compteurs ne sont pas filtrés par bibliothèque car ce sont des entités de référence
    authors_count = Author.objects.count()
    categories_count = Category.objects.count()
    publishers_count = Publisher.objects.count()
    
    # Date et heure actuelles pour l'affichage
    from datetime import datetime
    current_date = datetime.now()
    current_time = datetime.now()
    
    context = {
        'books_count': books_count,
        'authors_count': authors_count,
        'categories_count': categories_count,
        'publishers_count': publishers_count,
        'recent_books': recent_books,
        'current_date': current_date,
        'current_time': current_time,
    }
    
    return render(request, 'catalogue.html', context)

# ====================================================================
# GESTION DES LIVRES
# ====================================================================

@login_required
@bibliothecaire_required
def livre_list(request):
    query = request.GET.get('q', '')
    categorie_id = request.GET.get('categorie', '')
    editeur_id = request.GET.get('editeur', '')
    
    # Filtrer les livres par bibliothèque de l'utilisateur
    if request.user.bibliotheque:
        # Récupérer les livres qui ont au moins un exemplaire dans la bibliothèque de l'utilisateur
        livres = Livre.objects.filter(exemplairelivre__bibliotheque=request.user.bibliotheque).distinct()
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, montrer tous les livres
        livres = Livre.objects.all()
    
    # Filtrage
    if query:
        livres = livres.filter(
            Q(titre__icontains=query) | 
            Q(isbn__icontains=query) | 
            Q(auteurs__last_name__icontains=query)
        ).distinct()
    
    if categorie_id:
        livres = livres.filter(categorie_id=categorie_id)
        
    if editeur_id:
        livres = livres.filter(editeur_id=editeur_id)
    
    # Pagination
    paginator = Paginator(livres.order_by('titre'), 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Listes pour les filtres
    categories = Category.objects.all()
    editeurs = Publisher.objects.all()
    
    context = {
        'page_obj': page_obj,
        'query': query,
        'categories': categories,
        'editeurs': editeurs,
        'categorie_id': categorie_id,
        'editeur_id': editeur_id,
    }
    
    return render(request, 'catalogue/livre_list.html', context)

@login_required
@bibliothecaire_required
def livre_detail(request, pk):
    # Vérifier si l'utilisateur a accès à ce livre (s'il a des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si le livre a des exemplaires dans la bibliothèque de l'utilisateur
        livre = get_object_or_404(Livre, pk=pk, exemplairelivre__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        livre = get_object_or_404(Livre, pk=pk)
    return render(request, 'catalogue/livre_detail.html', {'livre': livre})

@login_required
@bibliothecaire_required
def livre_create(request):
    if request.method == 'POST':
        form = LivreForm(request.POST, request.FILES)
        if form.is_valid():
            livre = form.save(commit=False)
            # Créer les exemplaires dans la bibliothèque de l'utilisateur
            # Note: le livre lui-même n'est pas lié à une bibliothèque, ce sont ses exemplaires qui le sont
            livre.save()
            messages.success(request, 'Livre ajouté avec succès!')
            return redirect('bibliothequaire:livre_detail', pk=livre.pk)
        else:
            messages.error(request, 'Erreur lors de la création du livre. Veuillez vérifier les données saisies.')
    else:
        form = LivreForm()
    
    context = {
        'form': form,
        'title': 'Ajouter un livre',
    }
    
    return render(request, 'catalogue/livre_form.html', context)

@login_required
@bibliothecaire_required
def livre_update(request, pk):
    # Vérifier si l'utilisateur a accès à ce livre (s'il a des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si le livre a des exemplaires dans la bibliothèque de l'utilisateur
        livre = get_object_or_404(Livre, pk=pk, exemplairelivre__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        livre = get_object_or_404(Livre, pk=pk)
    
    if request.method == 'POST':
        form = LivreForm(request.POST, request.FILES, instance=livre)
        if form.is_valid():
            livre = form.save()
            messages.success(request, 'Livre mis à jour avec succès!')
            return redirect('bibliothequaire:livre_detail', pk=livre.pk)
        else:
            messages.error(request, 'Erreur lors de la mise à jour du livre. Veuillez vérifier les données saisies.')
    else:
        form = LivreForm(instance=livre)
    
    context = {
        'form': form,
        'livre': livre,
        'title': 'Modifier un livre',
    }
    
    return render(request, 'catalogue/livre_form.html', context)

@login_required
@bibliothecaire_required
def livre_delete(request, pk):
    # Vérifier si l'utilisateur a accès à ce livre (s'il a des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si le livre a des exemplaires dans la bibliothèque de l'utilisateur
        livre = get_object_or_404(Livre, pk=pk, exemplairelivre__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        livre = get_object_or_404(Livre, pk=pk)
    
    if request.method == 'POST':
        livre.delete()
        messages.success(request, 'Livre supprimé avec succès!')
        return redirect('bibliothequaire:livre_list')
    
    return render(request, 'catalogue/livre_confirm_delete.html', {'livre': livre})

# --- Exemplaires: ajout, perdus, restauration ---
@login_required
@bibliothecaire_required
def livre_add_exemplaire(request, pk):
    """Ajoute un exemplaire pour un livre en incrémentant sa quantité (signal crée l'exemplaire)."""
    # Vérifier si l'utilisateur a accès à ce livre (s'il a des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si le livre a des exemplaires dans la bibliothèque de l'utilisateur
        livre = get_object_or_404(Livre, pk=pk, exemplairelivre__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        livre = get_object_or_404(Livre, pk=pk)
    if request.method == 'POST':
        try:
            livre.quantite = (livre.quantite or 0) + 1
            livre.save()  # Le signal post_save crée l'exemplaire manquant
            messages.success(request, "Un exemplaire a été ajouté avec succès.")
        except Exception as e:
            messages.error(request, f"Erreur lors de l'ajout d'un exemplaire: {e}")
        return redirect('bibliothequaire:livre_detail', pk=livre.pk)
    return redirect('bibliothequaire:livre_detail', pk=livre.pk)

@login_required
@bibliothecaire_required
def exemplaires_perdus_list(request):
    """Affiche la liste des exemplaires marqués comme perdus pour la bibliothèque de l'utilisateur."""
    # Filtrer par la bibliothèque de l'utilisateur connecté
    if request.user.bibliotheque:
        perdus = ExemplaireLivre.objects.filter(
            status='perdu',
            bibliotheque=request.user.bibliotheque
        ).select_related('livre').order_by('-updated_at')
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, montrer tous les exemplaires
        perdus = ExemplaireLivre.objects.filter(status='perdu').select_related('livre').order_by('-updated_at')
    
    context = {
        'exemplaires_perdus': perdus,
        'current_date': timezone.now().date(),
        'current_time': timezone.now().time(),
        'bibliotheque': request.user.bibliotheque,
    }
    return render(request, 'catalogue/livres_perdus.html', context)

@login_required
@bibliothecaire_required
def exemplaire_restore(request, pk):
    """Restaure un exemplaire perdu en le rendant disponible."""
    # Vérifier que l'exemplaire appartient à la bibliothèque de l'utilisateur
    if request.user.bibliotheque:
        exemplaire = get_object_or_404(ExemplaireLivre, pk=pk, bibliotheque=request.user.bibliotheque)
    else:
        exemplaire = get_object_or_404(ExemplaireLivre, pk=pk)
    
    if request.method == 'POST':
        exemplaire.status = 'disponible'
        exemplaire.save()
        messages.success(request, "Exemplaire restauré en disponible.")
        return redirect('bibliothequaire:livres_perdus')
    return redirect('bibliothequaire:livres_perdus')

# ====================================================================
# GESTION DES AUTEURS
# ====================================================================

@login_required
@bibliothecaire_required
def auteur_list(request):
    query = request.GET.get('q', '')
    
    # Filtrer les auteurs par bibliothèque de l'utilisateur
    if request.user.bibliotheque:
        # Récupérer les auteurs qui ont des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        auteurs = Author.objects.filter(livre__exemplairelivre__bibliotheque=request.user.bibliotheque).distinct()
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, montrer tous les auteurs
        auteurs = Author.objects.all()
    
    # Filtrage
    if query:
        auteurs = auteurs.filter(
            Q(first_name__icontains=query) | 
            Q(last_name__icontains=query)
        )
    
    # Pagination
    paginator = Paginator(auteurs.order_by('last_name'), 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'query': query,
    }
    
    return render(request, 'catalogue/auteur_list.html', context)

@login_required
@bibliothecaire_required
def auteur_detail(request, pk):
    # Vérifier si l'utilisateur a accès à cet auteur (s'il a des livres avec des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'auteur a des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        auteur = get_object_or_404(Author, pk=pk, livre__exemplairelivre__bibliotheque=request.user.bibliotheque)
        # Filtrer les livres de l'auteur pour ne montrer que ceux qui ont des exemplaires dans la bibliothèque de l'utilisateur
        livres = Livre.objects.filter(auteurs=auteur, exemplairelivre__bibliotheque=request.user.bibliotheque).distinct()
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        auteur = get_object_or_404(Author, pk=pk)
        livres = Livre.objects.filter(auteurs=auteur)
    
    context = {
        'auteur': auteur,
        'livres': livres,
    }
    
    return render(request, 'catalogue/auteur_detail.html', context)

@login_required
@bibliothecaire_required
def auteur_create(request):
    if request.method == 'POST':
        form = AuthorForm(request.POST, request.FILES)
        if form.is_valid():
            auteur = form.save()
            messages.success(request, 'Auteur ajouté avec succès!')
            return redirect('bibliothequaire:auteur_detail', pk=auteur.pk)
        else:
            messages.error(request, 'Erreur lors de la création de l\'auteur. Veuillez vérifier les données saisies.')
    else:
        form = AuthorForm()
    
    context = {
        'form': form,
        'title': 'Ajouter un auteur',
    }
    
    return render(request, 'catalogue/auteur_form.html', context)

@login_required
@bibliothecaire_required
def auteur_update(request, pk):
    # Vérifier si l'utilisateur a accès à cet auteur (s'il a des livres avec des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'auteur a des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        auteur = get_object_or_404(Author, pk=pk, livre__exemplairelivre__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        auteur = get_object_or_404(Author, pk=pk)
    
    if request.method == 'POST':
        form = AuthorForm(request.POST, request.FILES, instance=auteur)
        if form.is_valid():
            auteur = form.save()
            messages.success(request, 'Auteur mis à jour avec succès!')
            return redirect('bibliothequaire:auteur_detail', pk=auteur.pk)
        else:
            messages.error(request, 'Erreur lors de la mise à jour de l\'auteur. Veuillez vérifier les données saisies.')
    else:
        form = AuthorForm(instance=auteur)
    
    context = {
        'form': form,
        'auteur': auteur,
        'title': 'Modifier un auteur',
    }
    
    return render(request, 'catalogue/auteur_form.html', context)

@login_required
@bibliothecaire_required
def auteur_delete(request, pk):
    # Vérifier si l'utilisateur a accès à cet auteur (s'il a des livres avec des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'auteur a des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        auteur = get_object_or_404(Author, pk=pk, livre__exemplairelivre__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        auteur = get_object_or_404(Author, pk=pk)
    
    if request.method == 'POST':
        auteur.delete()
        messages.success(request, 'Auteur supprimé avec succès!')
        return redirect('bibliothequaire:auteur_list')
    
    return render(request, 'catalogue/auteur_confirm_delete.html', {'auteur': auteur})

# ====================================================================
# GESTION DES ÉDITEURS
# ====================================================================

@login_required
@bibliothecaire_required
def editeur_list(request):
    query = request.GET.get('q', '')
    
    # Filtrer les éditeurs par bibliothèque de l'utilisateur
    if request.user.bibliotheque:
        # Récupérer les éditeurs qui ont des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        editeurs = Publisher.objects.filter(livre__exemplairelivre__bibliotheque=request.user.bibliotheque).distinct()
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, montrer tous les éditeurs
        editeurs = Publisher.objects.all()
    
    # Filtrage
    if query:
        editeurs = editeurs.filter(name__icontains=query)
    
    # Pagination
    paginator = Paginator(editeurs.order_by('name'), 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'query': query,
    }
    
    return render(request, 'catalogue/editeur_list.html', context)

@login_required
@bibliothecaire_required
def editeur_detail(request, pk):
    # Vérifier si l'utilisateur a accès à cet éditeur (s'il a des livres avec des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'éditeur a des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        editeur = get_object_or_404(Publisher, pk=pk, livre__exemplairelivre__bibliotheque=request.user.bibliotheque)
        # Filtrer les livres de l'éditeur pour ne montrer que ceux qui ont des exemplaires dans la bibliothèque de l'utilisateur
        livres = Livre.objects.filter(editeur=editeur, exemplairelivre__bibliotheque=request.user.bibliotheque).distinct()
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        editeur = get_object_or_404(Publisher, pk=pk)
        livres = Livre.objects.filter(editeur=editeur)
    
    context = {
        'editeur': editeur,
        'livres': livres,
    }
    
    return render(request, 'catalogue/editeur_detail.html', context)

@login_required
@bibliothecaire_required
def editeur_create(request):
    if request.method == 'POST':
        form = PublisherForm(request.POST, request.FILES)
        if form.is_valid():
            editeur = form.save()
            messages.success(request, 'Éditeur ajouté avec succès!')
            return redirect('bibliothequaire:editeur_detail', pk=editeur.pk)
        else:
            messages.error(request, 'Erreur lors de la création de l\'éditeur. Veuillez vérifier les données saisies.')
    else:
        form = PublisherForm()
    
    context = {
        'form': form,
        'title': 'Ajouter un éditeur',
    }
    
    return render(request, 'catalogue/editeur_form.html', context)

@login_required
@bibliothecaire_required
def editeur_update(request, pk):
    # Vérifier si l'utilisateur a accès à cet éditeur (s'il a des livres avec des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'éditeur a des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        editeur = get_object_or_404(Publisher, pk=pk, livre__exemplairelivre__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        editeur = get_object_or_404(Publisher, pk=pk)
    
    if request.method == 'POST':
        form = PublisherForm(request.POST, request.FILES, instance=editeur)
        if form.is_valid():
            editeur = form.save()
            messages.success(request, 'Éditeur mis à jour avec succès!')
            return redirect('bibliothequaire:editeur_detail', pk=editeur.pk)
        else:
            messages.error(request, 'Erreur lors de la mise à jour de l\'éditeur. Veuillez vérifier les données saisies.')
    else:
        form = PublisherForm(instance=editeur)
    
    context = {
        'form': form,
        'editeur': editeur,
        'title': 'Modifier un éditeur',
    }
    
    return render(request, 'catalogue/editeur_form.html', context)

@login_required
@bibliothecaire_required
def editeur_delete(request, pk):
    # Vérifier si l'utilisateur a accès à cet éditeur (s'il a des livres avec des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'éditeur a des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        editeur = get_object_or_404(Publisher, pk=pk, livre__exemplairelivre__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        editeur = get_object_or_404(Publisher, pk=pk)
    
    if request.method == 'POST':
        editeur.delete()
        messages.success(request, 'Éditeur supprimé avec succès!')
        return redirect('bibliothequaire:editeur_list')
    
    return render(request, 'catalogue/editeur_confirm_delete.html', {'editeur': editeur})

# ====================================================================
# GESTION DES CATÉGORIES
# ====================================================================

@login_required
@bibliothecaire_required
def categorie_list(request):
    query = request.GET.get('q', '')
    
    # Filtrer les catégories par bibliothèque de l'utilisateur
    if request.user.bibliotheque:
        # Récupérer les catégories qui ont des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        categories = Category.objects.filter(livre__exemplairelivre__bibliotheque=request.user.bibliotheque).distinct()
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, montrer toutes les catégories
        categories = Category.objects.all()
    
    # Filtrage
    if query:
        categories = categories.filter(nom__icontains=query)
    
    # Pagination
    paginator = Paginator(categories.order_by('nom'), 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'query': query,
    }
    
    return render(request, 'catalogue/categorie_list.html', context)

@login_required
@bibliothecaire_required
def categorie_detail(request, pk):
    # Vérifier si l'utilisateur a accès à cette catégorie (si elle a des livres avec des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si la catégorie a des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        categorie = get_object_or_404(Category, pk=pk, livre__exemplairelivre__bibliotheque=request.user.bibliotheque)
        # Filtrer les livres de la catégorie pour ne montrer que ceux qui ont des exemplaires dans la bibliothèque de l'utilisateur
        livres = Livre.objects.filter(categorie=categorie, exemplairelivre__bibliotheque=request.user.bibliotheque).distinct()
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        categorie = get_object_or_404(Category, pk=pk)
        livres = Livre.objects.filter(categorie=categorie)
    
    context = {
        'categorie': categorie,
        'livres': livres,
    }
    
    return render(request, 'catalogue/categorie_detail.html', context)

@login_required
@bibliothecaire_required
def categorie_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            categorie = form.save()
            messages.success(request, 'Catégorie ajoutée avec succès!')
            return redirect('bibliothequaire:categorie_detail', pk=categorie.pk)
        else:
            messages.error(request, 'Erreur lors de la création de la catégorie. Veuillez vérifier les données saisies.')
    else:
        form = CategoryForm()
    
    context = {
        'form': form,
        'title': 'Ajouter une catégorie',
    }
    
    return render(request, 'catalogue/categorie_form.html', context)

@login_required
@bibliothecaire_required
def categorie_update(request, pk):
    # Vérifier si l'utilisateur a accès à cette catégorie (si elle a des livres avec des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si la catégorie a des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        categorie = get_object_or_404(Category, pk=pk, livre__exemplairelivre__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        categorie = get_object_or_404(Category, pk=pk)
    
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=categorie)
        if form.is_valid():
            categorie = form.save()
            messages.success(request, 'Catégorie mise à jour avec succès!')
            return redirect('bibliothequaire:categorie_detail', pk=categorie.pk)
        else:
            messages.error(request, 'Erreur lors de la mise à jour de la catégorie. Veuillez vérifier les données saisies.')
    else:
        form = CategoryForm(instance=categorie)
    
    context = {
        'form': form,
        'categorie': categorie,
        'title': 'Modifier une catégorie',
    }
    
    return render(request, 'catalogue/categorie_form.html', context)

@login_required
@bibliothecaire_required
def categorie_delete(request, pk):
    # Vérifier si l'utilisateur a accès à cette catégorie (si elle a des livres avec des exemplaires dans sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si la catégorie a des livres avec des exemplaires dans la bibliothèque de l'utilisateur
        categorie = get_object_or_404(Category, pk=pk, livre__exemplairelivre__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        categorie = get_object_or_404(Category, pk=pk)
    
    if request.method == 'POST':
        # Vérifier si la catégorie est utilisée par des livres
        if Livre.objects.filter(categorie=categorie).exists():
            messages.error(request, f"La catégorie '{categorie.name}' ne peut pas être supprimée car elle est utilisée par des livres.")
            return redirect('bibliothequaire:categorie_detail', pk=pk)
        
        categorie.delete()
        messages.success(request, f"La catégorie '{categorie.name}' a été supprimée avec succès.")
        return redirect('bibliothequaire:categorie_list')
    
    return render(request, 'catalogue/categorie_confirm_delete.html', {'categorie': categorie})

# ====================================================================
# GESTION DES ADHÉRENTS
# ====================================================================
from authentification.models import LibrarySettings

@login_required
@bibliothecaire_required
def adherent_list(request):
    query = request.GET.get('q', '')
    
    # Filtrer les adhérents par bibliothèque de l'utilisateur
    if request.user.bibliotheque:
        # Récupérer les adhérents associés à la bibliothèque de l'utilisateur
        adherents = CustomUser.objects.filter(user_type='Lecteur', bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, montrer tous les adhérents
        adherents = CustomUser.objects.filter(user_type='Lecteur')
    
    # Filtrage
    if query:
        adherents = adherents.filter(
            Q(nom__icontains=query) | 
            Q(prenom__icontains=query) |
            Q(code_lecteur__icontains=query) |
            Q(email__icontains=query)
        )
    
    # Pagination
    paginator = Paginator(adherents.order_by('nom'), 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
 
    # Récupérer le nom de la bibliothèque (sécurisé si non configuré)
    try:
        _settings = LibrarySettings.objects.first()
        nom_bibliotheque = _settings.name if _settings else 'Bibliothèque'
    except Exception:
        nom_bibliotheque = 'Bibliothèque'
    
    context = {
        'page_obj': page_obj,
        'query': query,
        'nom_bibliotheque': nom_bibliotheque,
    }
    
    return render(request, 'adherents/adherent_list.html', context)

@login_required
@bibliothecaire_required
def adherent_detail(request, pk):
    # Vérifier si l'utilisateur a accès à cet adhérent (s'il appartient à sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'adhérent appartient à la bibliothèque de l'utilisateur
        adherent = get_object_or_404(CustomUser, pk=pk, bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        adherent = get_object_or_404(CustomUser, pk=pk)
    return render(request, 'adherents/adherent_detail.html', {'adherent': adherent})

@login_required
@bibliothecaire_required
def adherent_create(request):
    if request.method == 'POST':
        form = AdherentCreationForm(request.POST)
        if form.is_valid():
            # Créer l'adhérent sans mot de passe ni email
            adherent = form.save(commit=False)
            adherent.user_type = 'Lecteur'
            
            # Générer un nom d'utilisateur unique basé sur le nom et prénom
            nom = form.cleaned_data['nom']
            prenom = form.cleaned_data['prenom']
            username_base = f"{prenom.lower()}.{nom.lower()}"
            username = username_base
            counter = 1
            
            # Vérifier si le nom d'utilisateur existe déjà
            while CustomUser.objects.filter(username=username).exists():
                username = f"{username_base}{counter}"
                counter += 1
            
            adherent.username = username
            adherent.save()
            
            messages.success(request, 'Adhérent ajouté avec succès!')
            return redirect('bibliothequaire:adherent_detail', pk=adherent.pk)
    else:
        form = AdherentCreationForm()
    
    return render(request, 'adherents/adherent_form.html', {'form': form})

@login_required
@bibliothecaire_required
def adherent_update(request, pk):
    adherent = get_object_or_404(CustomUser, pk=pk)
    
    if request.method == 'POST':
        # Réutiliser le formulaire de création pour l'édition (mêmes champs profil)
        from authentification.forms import AdherentCreationForm
        form = AdherentCreationForm(request.POST, instance=adherent)
        if form.is_valid():
            form.save()
            messages.success(request, "Adhérent modifié avec succès.")
            return redirect('bibliothequaire:adherent_detail', pk=adherent.pk)
        else:
            messages.error(request, "Veuillez corriger les erreurs du formulaire.")
    else:
        from authentification.forms import AdherentCreationForm
        form = AdherentCreationForm(instance=adherent)

    return render(request, 'adherents/adherent_form.html', {
        'form': form,
        'adherent': adherent,
    })

@login_required
@bibliothecaire_required
def adherent_delete(request, pk):
    # Vérifier si l'utilisateur a accès à cet adhérent (s'il appartient à sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'adhérent appartient à la bibliothèque de l'utilisateur
        adherent = get_object_or_404(CustomUser, pk=pk, bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        adherent = get_object_or_404(CustomUser, pk=pk)
    
    if request.method == 'POST':
        nom_complet = f"{adherent.prenom} {adherent.nom}"
        adherent.delete()
        messages.success(request, f"L'adhérent {nom_complet} a été supprimé avec succès.")
        return redirect('bibliothequaire:adherent_list')
    
    return render(request, 'adherents/adherent_confirm_delete.html', {'adherent': adherent})


@login_required
@bibliothecaire_required
def profil_utilisateur(request):
    """Affiche le profil de l'utilisateur connecté (bibliothécaire)"""
    user = request.user
    
    # Statistiques personnelles pour le bibliothécaire
    context = {
        'user': user,
        'bibliotheque': user.bibliotheque,
        'total_adherents': CustomUser.objects.filter(
            user_type='Lecteur', 
            bibliotheque=user.bibliotheque
        ).count() if user.bibliotheque else 0,
        'emprunts_actifs': Emprunt.objects.filter(
            status='active',
            exemplaire__bibliotheque=user.bibliotheque
        ).count() if user.bibliotheque else 0,
        'reservations_en_attente': Reservation.objects.filter(
            status='pending',
            book__exemplairelivre__bibliotheque=user.bibliotheque
        ).count() if user.bibliotheque else 0,
    }
    
    return render(request, 'profil_utilisateur.html', context)

@login_required
@bibliothecaire_required
def adherent_card_pdf(request, pk):
    """Génère un PDF de la carte d'adhérent côté serveur via WeasyPrint."""
    # Vérifier si l'utilisateur a accès à cet adhérent (s'il appartient à sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'adhérent appartient à la bibliothèque de l'utilisateur
        adherent = get_object_or_404(CustomUser, pk=pk, bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        adherent = get_object_or_404(CustomUser, pk=pk)

    # Charger les paramètres de la bibliothèque
    try:
        settings_obj = LibrarySettings.objects.first()
    except Exception:
        settings_obj = None

    # Optionnel: générer un QR code embarqué (si la lib qrcode est dispo)
    qr_data_uri = None
    try:
        import qrcode
        import io, base64
        qr = qrcode.QRCode(version=1, box_size=10, border=2)
        qr_value = f"{adherent.code_lecteur}"
        qr.add_data(qr_value)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        qr_base64 = base64.b64encode(buffer.getvalue()).decode('ascii')
        qr_data_uri = f"data:image/png;base64,{qr_base64}"
    except Exception:
        qr_data_uri = None

    # Construire une URL absolue pour le logo (WeasyPrint requiert des URLs résolubles)
    logo_url = None
    if settings_obj and getattr(settings_obj, 'logo', None):
        try:
            logo_url = request.build_absolute_uri(settings_obj.logo.url)
        except Exception:
            logo_url = None

    context = {
        'adherent': adherent,
        'nom_bibliotheque': (settings_obj.name if settings_obj else 'Bibliothèque'),
        'logo': (settings_obj.logo.url if settings_obj and getattr(settings_obj, 'logo', None) else None),
        'logo_url': logo_url,
        'qr_data_uri': qr_data_uri,
    }

    # Rendre le HTML du template (version par défaut pour WeasyPrint)
    html_string = render_to_string('adherents/adherent_card_pdf.html', context=context, request=request)

    # Génération du PDF via WeasyPrint, avec repli pdfkit (wkhtmltopdf) si échec
    pdf = None
    try:
        from weasyprint import HTML  # type: ignore
        pdf = HTML(string=html_string, base_url=request.build_absolute_uri('/')).write_pdf()
    except Exception as e_weasy:
        # Tentative de repli avec pdfkit / wkhtmltopdf
        try:
            import pdfkit  # type: ignore
            options = {
                'page-size': 'A6',
                'orientation': 'Portrait',
                'margin-top': '8mm',
                'margin-right': '8mm',
                'margin-bottom': '8mm',
                'margin-left': '8mm',
                'encoding': 'UTF-8',
                'enable-local-file-access': None,  # requis sous Windows
            }
            # Re-rendre le template avec styles compatibles wkhtml
            wk_context = {**context, 'wkhtml': True}
            html_wk = render_to_string('adherents/adherent_card_pdf.html', context=wk_context, request=request)
            # Laisser pdfkit détecter wkhtmltopdf via PATH
            pdf = pdfkit.from_string(html_wk, False, options=options)
        except Exception as e_pdfkit:
            if getattr(settings, 'DEBUG', False):
                return HttpResponse(
                    "Echec WeasyPrint et wkhtmltopdf.\n\n"
                    f"WeasyPrint: {e_weasy}\n"
                    f"pdfkit/wkhtmltopdf: {e_pdfkit}",
                    status=500,
                )
            messages.error(request, "Génération PDF indisponible (WeasyPrint/wkhtmltopdf).")
            return redirect('bibliothequaire:adherent_detail', pk=adherent.pk)

    response = HttpResponse(pdf, content_type='application/pdf')
    filename = f"Carte_Adherent_{adherent.nom}_{adherent.prenom}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


# ====================================================================
# GESTION DES EMPRUNTS
# ====================================================================

@login_required
@bibliothecaire_required
def emprunt_dashboard(request):
    # Date et heure actuelles pour l'affichage
    current_date = timezone.now().date()
    current_time = timezone.now().time()
    
    # Base de filtrage pour la bibliothèque de l'utilisateur
    if request.user.bibliotheque:
        base_query = Emprunt.objects.filter(exemplaire__bibliotheque=request.user.bibliotheque)
    else:
        base_query = Emprunt.objects.all()
    
    # Statistiques pour le tableau de bord
    stats = {
        'total_count': base_query.count(),
        'active_count': base_query.filter(status='active').count(),
        'overdue_count': base_query.filter(status='overdue').count(),
        'returned_today': base_query.filter(
            status='returned', returned_date__date=current_date
        ).count(),
        'borrowed_this_month': base_query.filter(
            borrowed_date__month=current_date.month,
            borrowed_date__year=current_date.year
        ).count(),
    }

    # Status distribution
    status_qs = (
        Emprunt.objects.values('status')
        .annotate(count=Count('id'))
    )
    status_labels = [row['status'] or 'unknown' for row in status_qs]
    status_values = [row['count'] for row in status_qs]

    # Last 14 days borrow and returns
    days_back = 14
    borrow_labels = []
    borrow_counts = []
    return_counts = []
    for i in range(days_back - 1, -1, -1):
        d = current_date - timedelta(days=i)
        borrow_labels.append(d.strftime('%d/%m'))
        borrow_counts.append(Emprunt.objects.filter(borrowed_date__date=d).count())
        return_counts.append(Emprunt.objects.filter(returned_date__date=d).count())

    # Monthly trend (last 6 months)
    six_months_ago = (current_date.replace(day=1) - timedelta(days=150))
    monthly_qs = (
        Emprunt.objects.filter(borrowed_date__date__gte=six_months_ago)
        .annotate(month=TruncMonth('borrowed_date'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )
    monthly_labels = [row['month'].strftime('%b %Y') if row['month'] else 'N/A' for row in monthly_qs]
    monthly_values = [row['count'] for row in monthly_qs]

    # Extensions stats
    ext_agg = Emprunt.objects.aggregate(total_ext=Sum('extended_count'), avg_ext=Avg('extended_count'))
    total_extensions = ext_agg.get('total_ext') or 0
    avg_extensions = round(ext_agg.get('avg_ext') or 0, 2)

    # Average loan duration (returned only)
    from django.db.models import DurationField, ExpressionWrapper, F
    duration_qs = Emprunt.objects.exclude(returned_date__isnull=True).annotate(
        duration=ExpressionWrapper(F('returned_date') - F('borrowed_date'), output_field=DurationField())
    ).aggregate(avg_duration=Avg('duration'))
    avg_duration_days = 0
    if duration_qs['avg_duration'] is not None:
        avg_duration_days = round(duration_qs['avg_duration'].total_seconds() / 86400, 1)

    # Overdue rate
    total_for_rate = stats['active_count'] + stats['overdue_count']
    overdue_rate = round((stats['overdue_count'] / total_for_rate) * 100, 1) if total_for_rate else 0.0

    # Top books (by number of loans)
    top_books_qs = (
        Emprunt.objects.values('exemplaire__livre__titre')
        .annotate(c=Count('id'))
        .order_by('-c')[:5]
    )
    top_books_labels = [row['exemplaire__livre__titre'] or 'Livre inconnu' for row in top_books_qs]
    top_books_values = [row['c'] for row in top_books_qs]

    # Top borrowers (by number of loans)
    top_borrowers_qs = (
        Emprunt.objects.values('user__prenom', 'user__nom')
        .annotate(c=Count('id'))
        .order_by('-c')[:5]
    )
    top_borrowers = [
        {'name': f"{row['user__prenom']} {row['user__nom']}", 'count': row['c']}
        for row in top_borrowers_qs
    ]
    
    # Inventaire des exemplaires (basé sur statut)
    in_circulation_qs = ExemplaireLivre.objects.exclude(status__in=['perdu', 'retire'])
    total_exemplaires = in_circulation_qs.count()
    available_exemplaires = in_circulation_qs.filter(status='disponible').count()
    borrowed_exemplaires = in_circulation_qs.filter(status='emprunte').count()
    reserved_exemplaires = in_circulation_qs.filter(status='reserve').count()
    repair_exemplaires = in_circulation_qs.filter(status='en_reparation').count()
    lost_exemplaires = ExemplaireLivre.objects.filter(status='perdu').count()
    retired_exemplaires = ExemplaireLivre.objects.filter(status='retire').count()
    
    # Emprunts en retard
    overdue_emprunts = Emprunt.objects.filter(status='overdue').order_by('due_date')[:10]
    
    # Emprunts à échéance proche (dans les 7 jours)
    due_soon_date = current_date + timedelta(days=7)
    due_soon_emprunts = Emprunt.objects.filter(
        status='active',
        due_date__lte=due_soon_date,
        due_date__gte=current_date
    ).order_by('due_date')[:10]
    
    # Derniers emprunts
    recent_emprunts = Emprunt.objects.filter(
        status__in=['active', 'overdue']
    ).order_by('-borrowed_date')[:10]
    
    # Derniers retours
    recent_returns = Emprunt.objects.filter(
        status='returned'
    ).order_by('-returned_date')[:10]
    
    context = {
        'stats': stats,
        'status_labels': status_labels,
        'status_values': status_values,
        'borrow_labels': borrow_labels,
        'borrow_counts': borrow_counts,
        'return_counts': return_counts,
        'monthly_labels': monthly_labels,
        'monthly_values': monthly_values,
        'total_extensions': total_extensions,
        'avg_extensions': avg_extensions,
        'avg_duration_days': avg_duration_days,
        'overdue_rate': overdue_rate,
        'top_books_labels': top_books_labels,
        'top_books_values': top_books_values,
        'top_borrowers': top_borrowers,
        # Inventaire exemplaires
        'total_exemplaires': total_exemplaires,
        'available_exemplaires': available_exemplaires,
        'borrowed_exemplaires': borrowed_exemplaires,
        'reserved_exemplaires': reserved_exemplaires,
        'repair_exemplaires': repair_exemplaires,
        'lost_exemplaires': lost_exemplaires,
        'retired_exemplaires': retired_exemplaires,
        'overdue_emprunts': overdue_emprunts,
        'due_soon_emprunts': due_soon_emprunts,
        'recent_emprunts': recent_emprunts,
        'recent_returns': recent_returns,
        'current_date': current_date,
        'current_time': current_time,
    }
    
    return render(request, 'emprunts/emprunt_dashboard.html', context)

@login_required
@bibliothecaire_required
def emprunt_stats(request):
    """Page dédiée aux statistiques des emprunts"""
    current_date = timezone.now().date()
    current_time = timezone.now().time()

    # KPIs de base
    stats = {
        'total_count': Emprunt.objects.count(),
        'active_count': Emprunt.objects.filter(status='active').count(),
        'overdue_count': Emprunt.objects.filter(status='overdue').count(),
        'returned_today': Emprunt.objects.filter(
            status='returned', returned_date__date=current_date
        ).count(),
        'borrowed_this_month': Emprunt.objects.filter(
            borrowed_date__year=current_date.year, borrowed_date__month=current_date.month
        ).count(),
    }

    # Répartition des statuts
    status_qs = Emprunt.objects.values('status').annotate(count=Count('id'))
    status_labels = [row['status'] or 'unknown' for row in status_qs]
    status_values = [row['count'] for row in status_qs]

    # 14 derniers jours (emprunts vs retours)
    days_back = 14
    borrow_labels, borrow_counts, return_counts = [], [], []
    for i in range(days_back - 1, -1, -1):
        d = current_date - timedelta(days=i)
        borrow_labels.append(d.strftime('%d/%m'))
        borrow_counts.append(Emprunt.objects.filter(borrowed_date__date=d).count())
        return_counts.append(Emprunt.objects.filter(returned_date__date=d).count())

    # Tendance mensuelle (6 derniers mois)
    six_months_ago = (current_date.replace(day=1) - timedelta(days=150))
    monthly_qs = (
        Emprunt.objects.filter(borrowed_date__date__gte=six_months_ago)
        .annotate(month=TruncMonth('borrowed_date'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )
    monthly_labels = [row['month'].strftime('%b %Y') if row['month'] else 'N/A' for row in monthly_qs]
    monthly_values = [row['count'] for row in monthly_qs]

    # Statistiques de prolongations
    ext_agg = Emprunt.objects.aggregate(total_ext=Sum('extended_count'), avg_ext=Avg('extended_count'))
    total_extensions = ext_agg.get('total_ext') or 0
    avg_extensions = round(ext_agg.get('avg_ext') or 0, 2)

    # Durée moyenne d'emprunt (jours)
    from django.db.models import DurationField, ExpressionWrapper, F
    duration_qs = Emprunt.objects.exclude(returned_date__isnull=True).annotate(
        duration=ExpressionWrapper(F('returned_date') - F('borrowed_date'), output_field=DurationField())
    ).aggregate(avg_duration=Avg('duration'))
    avg_duration_days = 0
    if duration_qs['avg_duration'] is not None:
        avg_duration_days = round(duration_qs['avg_duration'].total_seconds() / 86400, 1)

    # Taux de retard
    total_for_rate = stats['active_count'] + stats['overdue_count']
    overdue_rate = round((stats['overdue_count'] / total_for_rate) * 100, 1) if total_for_rate else 0.0

    # Top livres
    top_books_qs = (
        Emprunt.objects.values('exemplaire__livre__titre')
        .annotate(c=Count('id'))
        .order_by('-c')[:5]
    )
    top_books_labels = [row['exemplaire__livre__titre'] or 'Livre inconnu' for row in top_books_qs]
    top_books_values = [row['c'] for row in top_books_qs]

    # Top emprunteurs
    top_borrowers_qs = (
        Emprunt.objects.values('user__prenom', 'user__nom')
        .annotate(c=Count('id'))
        .order_by('-c')[:5]
    )
    top_borrowers = [
        {'name': f"{row['user__prenom']} {row['user__nom']}", 'count': row['c']}
        for row in top_borrowers_qs
    ]

    # Statistiques livres
    books_total = Livre.objects.count()
    authors_total = Author.objects.count()
    categories_total = Category.objects.count()
    publishers_total = Publisher.objects.count()

    # Comptage basé sur le statut des exemplaires
    # Exemplaires en circulation: on exclut les perdus et retirés
    in_circulation_qs = ExemplaireLivre.objects.exclude(status__in=['perdu', 'retire'])
    total_exemplaires = in_circulation_qs.count()
    # Comptes par statut utile
    available_exemplaires = in_circulation_qs.filter(status='disponible').count()
    borrowed_exemplaires = in_circulation_qs.filter(status='emprunte').count()
    reserved_exemplaires = in_circulation_qs.filter(status='reserve').count()
    repair_exemplaires = in_circulation_qs.filter(status='en_reparation').count()
    # Comptes hors circulation (informatif)
    lost_exemplaires = ExemplaireLivre.objects.filter(status='perdu').count()
    retired_exemplaires = ExemplaireLivre.objects.filter(status='retire').count()

    # Top auteurs par nombre de livres
    top_authors_qs = (
        Livre.objects.values('auteurs__first_name', 'auteurs__last_name')
        .annotate(c=Count('id'))
        .order_by('-c')[:5]
    )
    def _author_label(row):
        fn = (row.get('auteurs__first_name') or '').strip()
        ln = (row.get('auteurs__last_name') or '').strip()
        full = f"{fn} {ln}".strip()
        return full if full else 'Inconnu'

    top_authors_labels = [_author_label(row) for row in top_authors_qs]
    top_authors_values = [row['c'] for row in top_authors_qs]

    # Derniers livres ajoutés
    recent_books = Livre.objects.all().order_by('-created_at')[:5]

    context = {
        'stats': stats,
        'status_labels': status_labels,
        'status_values': status_values,
        'borrow_labels': borrow_labels,
        'borrow_counts': borrow_counts,
        'return_counts': return_counts,
        'monthly_labels': monthly_labels,
        'monthly_values': monthly_values,
        'total_extensions': total_extensions,
        'avg_extensions': avg_extensions,
        'avg_duration_days': avg_duration_days,
        'overdue_rate': overdue_rate,
        'top_books_labels': top_books_labels,
        'top_books_values': top_books_values,
        'top_borrowers': top_borrowers,
        # Livres
        'books_total': books_total,
        'authors_total': authors_total,
        'categories_total': categories_total,
        'publishers_total': publishers_total,
        'total_exemplaires': total_exemplaires,
        'available_exemplaires': available_exemplaires,
        'borrowed_exemplaires': borrowed_exemplaires,
        'reserved_exemplaires': reserved_exemplaires,
        'repair_exemplaires': repair_exemplaires,
        'lost_exemplaires': lost_exemplaires,
        'retired_exemplaires': retired_exemplaires,
        'top_authors_labels': top_authors_labels,
        'top_authors_values': top_authors_values,
        'recent_books': recent_books,
        'current_date': current_date,
        'current_time': current_time,
    }

    return render(request, 'emprunts/emprunt_stats.html', context)

@login_required
@bibliothecaire_required
def emprunt_list(request):
    # Récupération des paramètres de filtrage
    search = request.GET.get('search', '')
    status = request.GET.get('status', '')
    
    # Récupération des emprunts avec select_related pour optimiser
    # Filtrer par la bibliothèque de l'utilisateur connecté
    if request.user.bibliotheque:
        # Récupérer les emprunts dont l'exemplaire appartient à la bibliothèque de l'utilisateur
        emprunts = Emprunt.objects.filter(exemplaire__bibliotheque=request.user.bibliotheque).select_related('user', 'exemplaire__livre')
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, montrer tous les emprunts
        emprunts = Emprunt.objects.all().select_related('user', 'exemplaire__livre')
    
    # Filtrage par statut
    if status:
        emprunts = emprunts.filter(status=status)
    
    # Recherche - Exclure les emprunts sans exemplaire
    if search:
        emprunts = emprunts.exclude(exemplaire__isnull=True).filter(
            Q(user__prenom__icontains=search) | 
            Q(user__nom__icontains=search) | 
            Q(user__code_lecteur__icontains=search) | 
            Q(exemplaire__livre__titre__icontains=search) | 
            Q(exemplaire__livre__isbn__icontains=search)
        )
    
    # Tri par date d'emprunt (les plus récents d'abord)
    emprunts = emprunts.order_by('-borrowed_date')
    
    # Pagination
    paginator = Paginator(emprunts, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Date et heure actuelles pour l'affichage
    current_date = timezone.now().date()
    current_time = timezone.now().time()
    
    context = {
        'page_obj': page_obj,
        'search': search,
        'status': status,
        'current_date': current_date,
        'current_time': current_time,
    }
    
    return render(request, 'emprunts/emprunt_list.html', context)

@login_required
@bibliothecaire_required
def emprunt_detail(request, pk):
    # Vérifier si l'utilisateur a accès à cet emprunt (s'il appartient à sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'emprunt concerne un exemplaire de la bibliothèque de l'utilisateur
        emprunt = get_object_or_404(Emprunt, pk=pk, exemplaire__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        emprunt = get_object_or_404(Emprunt, pk=pk)
    
    # Date et heure actuelles pour l'affichage
    current_date = timezone.now().date()
    current_time = timezone.now().time()
    
    context = {
        'emprunt': emprunt,
        'current_date': current_date,
        'current_time': current_time,
    }
    
    return render(request, 'emprunts/emprunt_detail.html', context)

@login_required
@bibliothecaire_required
def emprunt_create(request):
    # Gestion des requêtes AJAX pour la recherche d'adhérents
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' and 'search_adherent' in request.GET:
        query = request.GET.get('query', '')
        
        # Base query: tous les utilisateurs de type Lecteur
        adherents = CustomUser.objects.filter(user_type='Lecteur')
        
        # Appliquer le filtre de recherche seulement si la requête n'est pas vide
        if query.strip():
            adherents = adherents.filter(
                Q(first_name__icontains=query) | 
                Q(last_name__icontains=query) | 
                Q(email__icontains=query) |
                Q(username__icontains=query)
            )
        
        # Limiter à 10 résultats
        adherents = adherents[:10]
        
        data = [{
            'id': adherent.id,
            'nom': f"{adherent.last_name} {adherent.first_name}",
            'email': adherent.email,
            'username': adherent.username
        } for adherent in adherents]
        
        return JsonResponse({'adherents': data})
    
    # Gestion des requêtes AJAX pour la recherche d'exemplaires
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' and 'search_exemplaire' in request.GET:
        query = request.GET.get('query', '')
        filter_status = request.GET.get('status', 'disponible')
        
        # Construire la requête de base
        exemplaires = ExemplaireLivre.objects.select_related('livre')
        
        # Filtrer par statut si spécifié
        if filter_status:
            exemplaires = exemplaires.filter(status=filter_status)
        
        # Recherche par titre de livre ou code d'exemplaire seulement si la requête n'est pas vide
        if query.strip():
            exemplaires = exemplaires.filter(
                Q(livre__titre__icontains=query) | 
                Q(code_exemplaire__icontains=query) |
                Q(livre__isbn__icontains=query) |
                Q(livre__isbn13__icontains=query)
            )
        
        # Limiter à 10 résultats
        exemplaires = exemplaires[:10]
        
        data = [{
            'id': exemplaire.id,
            'code': exemplaire.code_exemplaire,
            'titre': exemplaire.livre.titre,
            'auteurs': exemplaire.livre.authors_list if hasattr(exemplaire.livre, 'authors_list') else '',
            'status': exemplaire.get_status_display() if hasattr(exemplaire, 'get_status_display') else exemplaire.status,
            'etat': exemplaire.etat
        } for exemplaire in exemplaires]
        
        return JsonResponse({'exemplaires': data})
    
    # Traitement du formulaire d'emprunt
    if request.method == 'POST':
        form = EmpruntForm(request.POST)
        if form.is_valid():
            # Vérification de la disponibilité de l'exemplaire
            exemplaire = form.cleaned_data['exemplaire']
            if exemplaire.status != 'disponible':
                messages.error(request, f'L\'exemplaire "{exemplaire.code_exemplaire}" du livre "{exemplaire.livre.titre}" n\'est pas disponible pour l\'emprunt.')
            else:
                # Création de l'emprunt
                emprunt = form.save(commit=False)
                emprunt.borrowed_by_staff = request.user
                emprunt.borrowed_date = timezone.now()
                
                # Utiliser la durée d'emprunt spécifiée par le bibliothécaire
                duree_jours = form.cleaned_data.get('duree_jours', 14)
                emprunt.due_date = timezone.now() + timedelta(days=duree_jours)
                
                emprunt.status = 'active'
                emprunt.save()
                
                # Mise à jour du statut de l'exemplaire
                exemplaire.status = 'emprunte'
                exemplaire.save()
                
                messages.success(request, 'Emprunt enregistré avec succès!')
                return redirect('bibliothequaire:emprunt_detail', pk=emprunt.pk)
        else:
            messages.error(request, 'Erreur lors de l\'enregistrement de l\'emprunt. Veuillez vérifier les données saisies.')
    else:
        form = EmpruntForm()
    
    # Date et heure actuelles pour l'affichage
    current_date = timezone.now().date()
    current_time = timezone.now().time()
    
    context = {
        'form': form,
        'current_date': current_date,
        'current_time': current_time,
    }
    
    return render(request, 'emprunts/emprunt_form.html', context)

@login_required
@bibliothecaire_required
def emprunt_return(request, pk):
    # Vérifier si l'utilisateur a accès à cet emprunt (s'il appartient à sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'emprunt concerne un exemplaire de la bibliothèque de l'utilisateur
        emprunt = get_object_or_404(Emprunt, pk=pk, exemplaire__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        emprunt = get_object_or_404(Emprunt, pk=pk)
    
    # Vérification que l'emprunt est actif ou en retard
    if emprunt.status not in ['active', 'overdue']:
        messages.error(request, 'Cet emprunt ne peut pas être retourné car il n\'est pas actif.')
        return redirect('bibliothequaire:emprunt_detail', pk=emprunt.pk)
    
    if request.method == 'POST':
        form = RetourEmpruntForm(request.POST)
        if form.is_valid():
            # Évaluer l'état de retard AVANT de modifier le statut
            was_overdue = (emprunt.status == 'overdue')
            try:
                now_date = timezone.now().date()
                if hasattr(emprunt, 'due_date') and emprunt.due_date:
                    was_overdue = was_overdue or (now_date > emprunt.due_date)
            except Exception:
                # En cas d'anomalie de date, on conserve la valeur initiale
                pass

            # Renseigner les informations de retour
            emprunt.returned_date = timezone.now()
            emprunt.returned_to_staff = request.user

            # Calcul des frais de retard le cas échéant (avant changement de statut)
            if was_overdue:
                emprunt.late_fee = emprunt.calculate_late_fee()
            
            # Gestion de l'état du livre retourné
            etat = form.cleaned_data['etat']
            notes = form.cleaned_data['notes']
            
            if etat == 'perdu':
                emprunt.status = 'lost'
                # Mettre à jour le statut de l'exemplaire comme perdu
                emprunt.exemplaire.status = 'perdu'
                emprunt.exemplaire.save()
            else:
                # Mise à jour du statut de l'exemplaire
                emprunt.exemplaire.status = 'disponible'
                # Mise à jour de l'état de l'exemplaire si nécessaire
                if etat == 'abime':
                    emprunt.exemplaire.etat = 'Abîmé - Nécessite réparation'
                emprunt.exemplaire.save()

            # Ajout des notes si présentes
            if notes:
                emprunt.notes = notes

            # Si ce n'est pas un cas "perdu", passer l'emprunt en "returned"
            if etat != 'perdu':
                emprunt.status = 'returned'

            emprunt.save()
            
            messages.success(request, 'Retour enregistré avec succès!')
            return redirect('bibliothequaire:emprunt_detail', pk=emprunt.pk)
        else:
            messages.error(request, 'Erreur lors de l\'enregistrement du retour. Veuillez vérifier les données saisies.')
    else:
        form = RetourEmpruntForm()
    
    # Date et heure actuelles pour l'affichage
    current_date = timezone.now().date()
    current_time = timezone.now().time()
    
    context = {
        'emprunt': emprunt,
        'form': form,
        'current_date': current_date,
        'current_time': current_time,
        'remaining_prolongations': remaining_prolongations,
        'new_due_date': new_due_date,
        'remaining_after_prolongation': remaining_after_prolongation,
    }
    
    return render(request, 'emprunts/emprunt_return.html', context)

@login_required
@bibliothecaire_required
def emprunt_extend(request, pk):
    # Vérifier si l'utilisateur a accès à cet emprunt (s'il appartient à sa bibliothèque)
    if request.user.bibliotheque:
        # Vérifier si l'emprunt concerne un exemplaire de la bibliothèque de l'utilisateur
        emprunt = get_object_or_404(Emprunt, pk=pk, exemplaire__bibliotheque=request.user.bibliotheque)
    else:
        # Si l'utilisateur n'est pas associé à une bibliothèque, accès normal
        emprunt = get_object_or_404(Emprunt, pk=pk)
    
    # Vérification que l'emprunt est actif et peut être prolongé
    if emprunt.status != 'active':
        messages.error(request, 'Cet emprunt ne peut pas être prolongé car il n\'est pas actif.')
        return redirect('bibliothequaire:emprunt_detail', pk=emprunt.pk)
    
    if emprunt.extended_count >= 2:
        messages.error(request, 'Cet emprunt a déjà été prolongé 2 fois, ce qui est le maximum autorisé.')
        return redirect('bibliothequaire:emprunt_detail', pk=emprunt.pk)
    
    # Calcul des prolongations restantes (max 2)
    remaining_prolongations = max(0, 2 - (emprunt.extended_count or 0))
    
    if request.method == 'POST':
        form = ProlongationEmpruntForm(request.POST)
        if form.is_valid():
            # Récupération du nombre de jours personnalisé
            jours_prolongation = form.cleaned_data['jours_prolongation']
            
            # Prolongation de l'emprunt avec le nombre de jours spécifié
            emprunt.due_date = emprunt.due_date + timedelta(days=jours_prolongation)
            emprunt.extended_count += 1
            
            # Ajout des notes si présentes
            notes = form.cleaned_data['notes']
            if notes:
                if emprunt.notes:
                    emprunt.notes += f'\n[{timezone.now().date()}] Prolongation de {jours_prolongation} jours: {notes}'
                else:
                    emprunt.notes = f'[{timezone.now().date()}] Prolongation de {jours_prolongation} jours: {notes}'
            else:
                if emprunt.notes:
                    emprunt.notes += f'\n[{timezone.now().date()}] Prolongation de {jours_prolongation} jours'
                else:
                    emprunt.notes = f'[{timezone.now().date()}] Prolongation de {jours_prolongation} jours'
            
            emprunt.save()
            
            messages.success(request, f'Prolongation de {jours_prolongation} jours enregistrée avec succès! La nouvelle date d\'échéance est le {emprunt.due_date.strftime("%d/%m/%Y")}.')
            return redirect('bibliothequaire:emprunt_detail', pk=emprunt.pk)
        else:
            messages.error(request, 'Erreur lors de l\'enregistrement de la prolongation. Veuillez vérifier les données saisies.')
    else:
        # Initialisation du formulaire avec la valeur par défaut de 14 jours
        form = ProlongationEmpruntForm()
    
    # Date et heure actuelles pour l'affichage
    current_date = timezone.now().date()
    current_time = timezone.now().time()
    
    # Calcul dynamique de la nouvelle date d'échéance en fonction du nombre de jours (par défaut 14)
    new_due_date = emprunt.due_date + timedelta(days=14)
    remaining_after_prolongation = max(0, 2 - ((emprunt.extended_count or 0) + 1))
    
    context = {
        'emprunt': emprunt,
        'form': form,
        'current_date': current_date,
        'current_time': current_time,
        'remaining_prolongations': remaining_prolongations,
        'new_due_date': new_due_date,
        'remaining_after_prolongation': remaining_after_prolongation,
    }
    
    return render(request, 'emprunts/emprunt_extend.html', context)


# API pour la recherche d'adhérents
@login_required
@bibliothecaire_required
def api_search_adherent(request):
    query = request.GET.get('query', '')
    if len(query) < 2:
        return JsonResponse([], safe=False)
    
    adherents = CustomUser.objects.filter(
        Q(prenom__icontains=query) | 
        Q(nom__icontains=query) | 
        Q(code_lecteur__icontains=query) | 
        Q(telephone__icontains=query)
    ).filter(user_type='Lecteur')[:10]
    
    results = []
    for adherent in adherents:
        results.append({
            'id': adherent.id,
            'prenom': adherent.prenom,
            'nom': adherent.nom,
            'code_lecteur': adherent.code_lecteur,
            'telephone': adherent.telephone
        })
    
    return JsonResponse(results, safe=False)

# API pour la recherche de livres
@login_required
@bibliothecaire_required
def api_search_livre(request):
    query = request.GET.get('query', '')
    if len(query) < 2:
        return JsonResponse([], safe=False)
    
    livres = Livre.objects.filter(
        Q(titre__icontains=query) | 
        Q(isbn__icontains=query) | 
        Q(auteurs__last_name__icontains=query)
    ).distinct()[:10]
    
    results = []
    for livre in livres:
        results.append({
            'id': livre.id,
            'titre': livre.titre,
            'isbn': livre.isbn,
            'disponible': livre.is_available()
        })
    
    return JsonResponse(results, safe=False)

# ====================================================================
# VUES CÔTÉ LECTEUR
# ====================================================================

@login_required
@lecteur_required
def lecteur_accueil(request):
    # Récupération des emprunts actifs de l'utilisateur
    emprunts_actifs = Emprunt.objects.filter(
        user=request.user,
        status__in=['active', 'overdue']
    ).order_by('due_date')
    
    # Récupération des réservations actives de l'utilisateur
    reservations_actives = Reservation.objects.filter(
        user=request.user,
        status__in=['pending', 'ready']
    ).order_by('created_at')
    
    # Livres recommandés (basés sur les catégories des livres empruntés)
    categories_empruntees = Emprunt.objects.filter(
        user=request.user
    ).values_list('book__categorie', flat=True).distinct()
    
    livres_recommandes = Livre.objects.filter(
        categorie__in=categories_empruntees
    ).exclude(
        id__in=Emprunt.objects.filter(user=request.user).values_list('book', flat=True)
    ).order_by('?')[:4]  # Sélection aléatoire
    
    context = {
        'emprunts_actifs': emprunts_actifs,
        'reservations_actives': reservations_actives,
        'livres_recommandes': livres_recommandes,
    }
    
    return render(request, 'lecteur/accueil.html', context)

@login_required
@lecteur_required
def lecteur_mes_emprunts(request):
    # Récupération des emprunts de l'utilisateur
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
def lecteur_mes_reservations(request):
    # Récupération des réservations de l'utilisateur
    reservations = Reservation.objects.filter(user=request.user).order_by('-created_at')
    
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
def lecteur_catalogue(request):
    query = request.GET.get('q', '')
    categorie_id = request.GET.get('categorie', '')
    
    livres = Livre.objects.all()
    
    # Filtrage
    if query:
        livres = livres.filter(
            Q(titre__icontains=query) | 
            Q(isbn__icontains=query) | 
            Q(auteurs__last_name__icontains=query)
        ).distinct()
    
    if categorie_id:
        livres = livres.filter(categorie_id=categorie_id)
    
    # Pagination
    paginator = Paginator(livres.order_by('titre'), 12)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Listes pour les filtres
    categories = Category.objects.all()
    
    context = {
        'page_obj': page_obj,
        'query': query,
        'categories': categories,
        'categorie_id': categorie_id,
    }
    
    return render(request, 'lecteur/catalogue.html', context)

@login_required
@lecteur_required
def lecteur_livre_detail(request, pk):
    livre = get_object_or_404(Livre, pk=pk)
    
    # Vérification si l'utilisateur a déjà emprunté ce livre
    deja_emprunte = Emprunt.objects.filter(
        user=request.user,
        book=livre,
        status__in=['active', 'overdue']
    ).exists()
    
    # Vérification si l'utilisateur a déjà réservé ce livre
    deja_reserve = Reservation.objects.filter(
        user=request.user,
        book=livre,
        status__in=['pending', 'ready']
    ).exists()
    
    # Vérification de la disponibilité du livre
    disponible = livre.is_available()
    
    context = {
        'livre': livre,
        'deja_emprunte': deja_emprunte,
        'deja_reserve': deja_reserve,
        'disponible': disponible,
    }
    
    return render(request, 'lecteur/livre_detail.html', context)

@login_required
@lecteur_required
def lecteur_reserver_livre(request, pk):
    livre = get_object_or_404(Livre, pk=pk)
    
    # Vérification si l'utilisateur a déjà emprunté ce livre
    if Emprunt.objects.filter(
        user=request.user,
        book=livre,
        status__in=['active', 'overdue']
    ).exists():
        messages.error(request, 'Vous avez déjà emprunté ce livre.')
        return redirect('bibliothequaire:lecteur_livre_detail', pk=livre.pk)
    
    # Vérification si l'utilisateur a déjà réservé ce livre
    if Reservation.objects.filter(
        user=request.user,
        book=livre,
        status__in=['pending', 'ready']
    ).exists():
        messages.error(request, 'Vous avez déjà réservé ce livre.')
        return redirect('bibliothequaire:lecteur_livre_detail', pk=livre.pk)
    
    # Création de la réservation
    reservation = Reservation(
        user=request.user,
        book=livre,
        status='pending'
    )
    reservation.save()
    
    messages.success(request, 'Réservation enregistrée avec succès! Vous serez notifié lorsque le livre sera disponible.')
    return redirect('bibliothequaire:lecteur_mes_reservations')

@login_required
@lecteur_required
def lecteur_annuler_reservation(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk, user=request.user)
    
    # Vérification que la réservation est active
    if reservation.status not in ['pending', 'ready']:
        messages.error(request, 'Cette réservation ne peut pas être annulée car elle n\'est pas active.')
        return redirect('bibliothequaire:lecteur_mes_reservations')
    
    # Annulation de la réservation
    reservation.status = 'cancelled'
    reservation.save()
    
    messages.success(request, 'Réservation annulée avec succès!')
    return redirect('bibliothequaire:lecteur_mes_reservations')


# ====================================================================
# VUES POUR LES COLLECTIONS
# ====================================================================

@login_required
@bibliothecaire_required
def collections_list(request):
    """Liste des collections"""
    collections = BookCollection.objects.all().order_by('-created_at')
    
    # Pagination
    paginator = Paginator(collections, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    return render(request, 'catalogue/collections_list.html', context)


@login_required
@bibliothecaire_required
def creer_collection(request):
    """Créer une nouvelle collection"""
    if request.method == 'POST':
        form = BookCollectionForm(request.POST, request.FILES)
        if form.is_valid():
            collection = form.save(commit=False)
            collection.created_by = request.user
            collection.save()
            form.save_m2m()  # Sauvegarder les livres
            
            messages.success(request, "Collection créée avec succès!")
            return redirect('bibliothequaire:collection_detail', pk=collection.pk)
    else:
        form = BookCollectionForm()
    
    context = {'form': form}
    return render(request, 'catalogue/creer_collection.html', context)


@login_required
@bibliothecaire_required
def collection_detail(request, pk):
    """Détail d'une collection"""
    collection = get_object_or_404(BookCollection, pk=pk)
    livres = collection.books.all()
    
    context = {
        'collection': collection,
        'livres': livres,
    }
    return render(request, 'catalogue/collection_detail.html', context)


@login_required
@bibliothecaire_required
def modifier_collection(request, pk):
    """Modifier une collection"""
    collection = get_object_or_404(BookCollection, pk=pk)
    
    if request.method == 'POST':
        form = BookCollectionForm(request.POST, request.FILES, instance=collection)
        if form.is_valid():
            form.save()
            messages.success(request, "Collection modifiée avec succès!")
            return redirect('bibliothequaire:collection_detail', pk=collection.pk)
    else:
        form = BookCollectionForm(instance=collection)
    
    context = {'form': form, 'collection': collection}
    return render(request, 'catalogue/modifier_collection.html', context)


@login_required
@bibliothecaire_required
def supprimer_collection(request, pk):
    """Supprimer une collection"""
    collection = get_object_or_404(BookCollection, pk=pk)
    
    if request.method == 'POST':
        collection.delete()
        messages.success(request, "Collection supprimée avec succès!")
        return redirect('bibliothequaire:collections_list')
    
    context = {'collection': collection}
    return render(request, 'catalogue/supprimer_collection.html', context)


# ====================================================================
# GESTION DES RÉSERVATIONS
# ====================================================================

@login_required
@bibliothecaire_required
def reservation_list(request):
    """Liste toutes les réservations"""
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('q', '')
    
    # Récupérer toutes les réservations
    reservations = Reservation.objects.all().select_related('user', 'book').order_by('-reservation_date')
    
    # Filtrer par statut
    if status_filter:
        reservations = reservations.filter(status=status_filter)
    
    # Filtrer par recherche
    if search_query:
        reservations = reservations.filter(
            Q(user__username__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(book__titre__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(reservations, 20)
    page_number = request.GET.get('page')
    reservations_page = paginator.get_page(page_number)
    
    # Statistiques
    stats = {
        'total': Reservation.objects.count(),
        'pending': Reservation.objects.filter(status='pending').count(),
        'ready': Reservation.objects.filter(status='ready').count(),
        'completed': Reservation.objects.filter(status='completed').count(),
        'cancelled': Reservation.objects.filter(status='cancelled').count(),
        'expired': Reservation.objects.filter(status='expired').count(),
    }
    
    context = {
        'reservations': reservations_page,
        'status_filter': status_filter,
        'search_query': search_query,
        'stats': stats,
    }
    return render(request, 'emprunts/reservation_list.html', context)


@login_required
@bibliothecaire_required
def reservation_detail(request, pk):
    """Détails d'une réservation"""
    reservation = get_object_or_404(Reservation, pk=pk)
    
    context = {'reservation': reservation}
    return render(request, 'emprunts/reservation_detail.html', context)


@login_required
@bibliothecaire_required
def reservation_update_status(request, pk):
    """Mettre à jour le statut d'une réservation"""
    reservation = get_object_or_404(Reservation, pk=pk)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Reservation.STATUS_CHOICES):
            reservation.status = new_status
            
            # Si le statut passe à "ready", enregistrer la date de disponibilité
            if new_status == 'ready':
                reservation.available_date = timezone.now()
            
            # Si le statut passe à "completed", enregistrer la date de retrait
            if new_status == 'completed':
                reservation.pickup_date = timezone.now()
            
            reservation.save()
            messages.success(request, f"Statut de la réservation mis à jour en '{new_status}'")
        else:
            messages.error(request, "Statut invalide")
    
    return redirect('bibliothequaire:reservation_detail', pk=pk)


@login_required
@bibliothecaire_required
def reservation_cancel(request, pk):
    """Annuler une réservation"""
    reservation = get_object_or_404(Reservation, pk=pk)
    
    if request.method == 'POST':
        reservation.status = 'cancelled'
        reservation.save()
        messages.success(request, "Réservation annulée avec succès")
        return redirect('bibliothequaire:reservation_list')
    
    context = {'reservation': reservation}
    return render(request, 'emprunts/reservation_confirm_cancel.html', context)
