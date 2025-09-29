from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from django.utils.crypto import get_random_string
from django.core.mail import send_mail
from django.conf import settings
from .models import CustomUser
from .forms import CustomUserCreationForm, CustomAuthenticationForm, CustomPasswordResetForm, CustomSetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str

# Accueil
def acceuil_view(request):
    from .models import Livre, Category
    from authentification.models import CustomUser, Note
    from django.core.paginator import Paginator
    
    # Statistiques générales
    total_livres = Livre.objects.count()
    total_lecteurs = CustomUser.objects.filter(user_type='lecteur').count()
    total_avis = Note.objects.count()
    
    # Tous les livres avec évaluations
    livres = Livre.objects.all().prefetch_related('likes', 'notes').order_by('-created_at')
    
    # Pagination
    paginator = Paginator(livres, 12)
    page_number = request.GET.get('page', 1)
    livres_page = paginator.get_page(page_number)
    
    # Livres les mieux notés (top 6)
    livres_populaires = Livre.objects.filter(
        notes__isnull=False
    ).prefetch_related('likes', 'notes').order_by('-note_moyenne')[:6]
    
    # Catégories pour les filtres
    categories = Category.objects.all()
    
    context = {
        'total_livres': total_livres,
        'total_lecteurs': total_lecteurs,
        'total_avis': total_avis,
        'livres': livres_page,
        'livres_populaires': livres_populaires,
        'categories': categories,
    }
    
    return render(request, 'Acceuil.html', context)

# Inscription
def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False # Désactiver le compte jusqu'à vérification
            user.username = user.email 
            user.verification_token = get_random_string(48)
            user.save()
            # Envoi mail de vérification
            verification_url = request.build_absolute_uri(reverse('authentification:verify_email', args=[user.pk, user.verification_token]))
            subject = "Vérification de votre adresse email"
            message = f"Bonjour {user.username},\n\nMerci de vous être inscrit sur notre bibliothèque.\nCliquez sur ce lien pour vérifier votre adresse email : {verification_url}\n\nSi vous n'êtes pas à l'origine de cette demande, ignorez ce message."
            send_mail(subject, message, settings.EMAIL_HOST_USER, [user.email], fail_silently=False)
            messages.success(request, "Inscription réussie ! Vérifiez votre email pour activer votre compte.")
            return redirect('authentification:login')
    else:
        form = CustomUserCreationForm()
    return render(request, 'register.html', {'form': form})

# Vérification email
from django.http import HttpResponse

def verify_email_view(request, uid, token):
    try:
        user = CustomUser.objects.get(pk=uid, verification_token=token)
        user.is_active = True
        user.est_verifie = True
        user.verification_token = ''
        user.save()
        # Connecter l'utilisateur après vérification de l'email
        login(request, user)
        messages.success(request, "Votre email a été vérifié. Veuillez compléter votre profil.")
        return redirect('authentification:profile_completion', uid=user.pk)
    except CustomUser.DoesNotExist:
        return HttpResponse("Lien de vérification invalide ou expiré.", status=400)

# Connexion
def is_profile_complete(user):
    return all([
        user.telephone,
        user.date_de_naissance,
        user.ville,
        user.pays
    ])

def login_view(request):
    from django.urls import reverse
    from django.contrib.auth import authenticate
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            # Authentifier explicitement
            email = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=email, password=password)
            if user is not None:
                if not user.est_verifie:
                    request.session['pending_user_id'] = user.pk
                    messages.info(request, "Votre compte n'est pas encore vérifié.", extra_tags='email_verification_needed')
                    return render(request, 'login.html', {'form': form, 'user_email': user.email})
                login(request, user)
                if user.user_type == 'Bibliothecaire':
                    return redirect('bibliothequaire:acceuil_bibliothequaire')
                elif user.user_type == 'Lecteur':
                    if not is_profile_complete(user):
                        return redirect('authentification:profile_completion', uid=user.pk)
                    return redirect('lecteur:accueil')
                if not is_profile_complete(user):
                    return redirect('authentification:profile_completion', uid=user.pk)
                return redirect('authentification:acceuil')
            else:
                # Cas rare, mais sécurité
                messages.error(request, "Identifiants invalides.")
        # Sinon erreurs de formulaire classiques
    else:
        form = CustomAuthenticationForm()
    return render(request, 'login.html', {'form': form})

# Activation par code lecteur
from .forms import CodeLecteurActivationForm
from django.contrib.auth import login

def login_code_lecteur_view(request):
    from .models import CustomUser
    if request.method == 'POST':
        form = CodeLecteurActivationForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code_lecteur']
            telephone = form.cleaned_data['telephone']
            email = form.cleaned_data['email']
            password = form.cleaned_data['password1']
            
            try:
                user = CustomUser.objects.get(code_lecteur=code, telephone=telephone)
            except CustomUser.DoesNotExist:
                form.add_error(None, "Code lecteur ou numéro de téléphone incorrect.")
                return render(request, 'login_code_lecteur.html', {'form': form})
            
            # Vérifier si l'email est déjà utilisé par un autre utilisateur
            if CustomUser.objects.filter(email=email).exclude(pk=user.pk).exists():
                form.add_error('email', "Cette adresse email est déjà utilisée.")
                return render(request, 'login_code_lecteur.html', {'form': form})
            
            # Mettre à jour l'utilisateur avec l'email et le mot de passe
            user.email = email
            user.username = email  # Maintenir la cohérence username = email
            user.set_password(password)
            user.email_verified = True  # Marquer l'email comme vérifié puisque l'identité est confirmée par le code lecteur + téléphone
            user.save()
            
            # Connecter l'utilisateur
            user.backend = 'authentification.backends.EmailBackend'
            login(request, user)
            
           
            # Rediriger vers la complétion du profil si nécessaire
            if not is_profile_complete(user):
                return redirect('authentification:profile_completion', uid=user.pk)
            if user.user_type == 'Bibliothecaire':
                return redirect('bibliothequaire:acceuil_bibliothequaire')
            elif user.user_type == 'Lecteur':
                return redirect('lecteur:accueil')
            return redirect('authentification:acceuil')
    else:
        form = CodeLecteurActivationForm()
    return render(request, 'login_code_lecteur.html', {'form': form})

# Vue pour demander à renvoyer l'email de confirmation
from django.conf import settings
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404

def resend_verification_email_view(request):
    user_id = request.session.get('pending_user_id')
    if not user_id:
        return redirect('authentification:login')
    user = get_object_or_404(CustomUser, pk=user_id)
    if request.method == 'POST':
        if 'resend' in request.POST:
            # Générer un nouveau token si besoin
            from django.utils.crypto import get_random_string
            if not user.verification_token:
                user.verification_token = get_random_string(48)
                user.save()
            verification_url = request.build_absolute_uri(reverse('authentification:verify_email', args=[user.pk, user.verification_token]))
            subject = "Vérification de votre adresse email"
            message = f"Bonjour {user.email},\n\nMerci de vous être inscrit sur notre bibliothèque.\nCliquez sur ce lien pour vérifier votre adresse email : {verification_url}\n\nSi vous n'êtes pas à l'origine de cette demande, ignorez ce message."
            send_mail(subject, message, settings.EMAIL_HOST_USER, [user.email], fail_silently=False)
            messages.success(request, "Un nouvel email de confirmation a été envoyé.")
        else:
            messages.info(request, "Vous pouvez vérifier votre email plus tard.")
        del request.session['pending_user_id']
        return redirect('authentification:login')
    return render(request, 'resend_verification_email.html', {'user_email': user.email})

# Décorateur pour forcer la complétion profil
from functools import wraps
from django.shortcuts import redirect

def profile_completed_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        user = request.user
        if user.is_authenticated and not is_profile_complete(user):
            return redirect('authentification:profile_completion', uid=user.pk)
        return view_func(request, *args, **kwargs)
    return _wrapped_view


# Déconnexion
@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "Vous avez été déconnecté.")
    return redirect('authentification:login')

# Mot de passe oublié
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView

class CustomPasswordResetView(PasswordResetView):
    form_class = CustomPasswordResetForm
    template_name = 'password_reset.html'
    email_template_name = 'password_reset_email.html'
    subject_template_name = 'password_reset_subject.txt'
    success_url = '/login/'

class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    form_class = CustomSetPasswordForm
    template_name = 'password_reset_confirm.html'
    success_url = '/login/'

# Complétion du profil après vérification email
from .forms import CustomUserProfileForm

def profile_completion_view(request, uid):
    user = CustomUser.objects.get(pk=uid)
    if request.method == 'POST':
        form = CustomUserProfileForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            # S'assurer que l'utilisateur est connecté
            if not request.user.is_authenticated:
                login(request, user)
            messages.success(request, "Votre profil a été complété avec succès.")
            if user.user_type == 'Bibliothecaire':
                return redirect('bibliothequaire:acceuil_bibliothequaire')
            elif user.user_type == 'Lecteur':
                return redirect('lecteur:accueil')
            return redirect('authentification:acceuil')
    else:
        form = CustomUserProfileForm(instance=user)
    return render(request, 'profile_completion.html', {'form': form})
