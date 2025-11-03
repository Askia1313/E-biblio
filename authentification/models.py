from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.urls import reverse
from django.utils.text import slugify
from decimal import Decimal
import os
# Import du modèle ExemplaireLivre déplacé pour éviter l'import circulaire
# L'import sera fait dans la classe Emprunt

# ====================================================================
# 1. MODÈLES D'AUTHENTIFICATION ET UTILISATEURS
# ====================================================================

class CustomUser(AbstractUser):
    """Modèle utilisateur étendu"""
    USER_TYPE_CHOICES = [
        ('Lecteur', 'Lecteur'),
        ('Bibliothecaire', 'Bibliothécaire'),
        ('Admin', 'Administrateur'),
    ]
    code_lecteur = models.CharField(max_length=10, unique=True, null=True, blank=True)
    id = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=100, blank=True)
    prenom = models.CharField(max_length=100, blank=True)
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='Lecteur')
    telephone = models.CharField(max_length=20, blank=True) 
    date_de_naissance = models.DateField(null=True, blank=True)
    ville = models.CharField(max_length=100, blank=True)
    pays = models.CharField(max_length=50, blank=True)
    est_verifie = models.BooleanField(default=False)
    verification_token = models.CharField(max_length=100, blank=True)
    bibliotheque = models.ForeignKey('bibliothequaire.Bibliotheque', on_delete=models.SET_NULL, null=True, blank=True, related_name='utilisateurs')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def generate_code_lecteur(self):
        return f"LECT-{self.id:04d}"

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        # Générer le code lecteur avant le premier save
        if is_new and not self.code_lecteur:
            # Créer un code temporaire pour éviter les conflits
            import uuid
            self.code_lecteur = f"TEMP-{uuid.uuid4().hex[:8].upper()}"
        
        super().save(*args, **kwargs)
        
        # Remplacer le code temporaire par le code définitif
        if is_new and self.code_lecteur.startswith('TEMP-'):
            self.code_lecteur = self.generate_code_lecteur()
            super().save(update_fields=['code_lecteur'])

# ====================================================================
# 7. MODÈLES DE CONFIGURATION ET ADMINISTRATION
# ====================================================================

class LibrarySettings(models.Model):
    """Configuration générale de la bibliothèque"""
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    address = models.TextField(blank=True)
    telephone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    
    # Horaires d'ouverture (JSON)
    horaires_d_ouverture = models.JSONField(default=dict, blank=True)  # {"lundi": "09:00-18:00", ...}
    
    # Paramètres d'emprunt
    default_loan_period_days = models.IntegerField(default=14)
    max_renewals = models.IntegerField(default=2)
    max_livres_par_utilisateur = models.IntegerField(default=10)
    penalite_par_jour = models.DecimalField(max_digits=5, decimal_places=2, default=0.50)
    max_reservation_jours = models.IntegerField(default=7)
    
    # Paramètres de sécurité
    max_connexions = models.IntegerField(default=5)
    session_timeout_minutes = models.IntegerField(default=60)
    password_min_length = models.IntegerField(default=8)
    require_email_verification = models.BooleanField(default=True)
    
    # Paramètres e-commerce
    taxe = models.DecimalField(max_digits=5, decimal_places=2, default=0.20)
    devise = models.CharField(max_length=3, default='FCFA')
    
    # Métadonnées
    logo = models.ImageField(upload_to='library/', null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        # S'assurer qu'il n'y a qu'une seule instance de configuration
        if not self.pk and LibrarySettings.objects.exists():
            raise ValueError('Une seule configuration est autorisée')
        super().save(*args, **kwargs)









# ====================================================================
# 10. SIGNAUX DJANGO POUR AUTOMATISATION
# ====================================================================

from django.db.models.signals import post_save, pre_delete, m2m_changed
from django.dispatch import receiver
from django.utils import timezone
from datetime import timedelta

#@receiver(post_save, sender=Order)
#def create_user_library_entries(sender, instance, created, **kwargs): """Ajoute automatiquement les livres à la bibliothèque utilisateur après achat"""
#    if instance.payment_status == 'paid':
#        for item in instance.items.all():
#            UserLibrary.objects.get_or_create(
#                user=instance.user,
#                book=item.book,
#                defaults={'order_item': item}
#            )

#@receiver(post_save, sender=BookReview)
#def update_book_rating(sender, instance, **kwargs): """Met à jour la note moyenne du livre après ajout/modification d'un avis"""
#    livre = instance.livre
#    reviews = livre.reviews.filter(is_approved=True)
#    if reviews.exists():
#        avg_rating = reviews.aggregate(models.Avg('rating'))['rating__avg']
#        livre.average_rating = round(avg_rating, 2)
#        livre.rating_count = reviews.count()
#        livre.save(update_fields=['average_rating', 'rating_count'])

#@receiver(post_save, sender=CustomUser)
#def create_default_reading_list(sender, instance, created, **kwargs): """Crée une liste de lecture par défaut pour les nouveaux utilisateurs"""
#    if created and instance.user_type == 'reader':
#        ReadingList.objects.create(
#            user=instance,
#            name='Mes Favoris',
#            description='Ma liste de livres favoris',
#            is_default=True
#        )

#@receiver(post_save, sender=Borrowing)
#def update_physical_book_status(sender, instance, **kwargs): """Met à jour le statut du livre physique lors d'un emprunt/retour"""
#    if instance.status == 'returned' and instance.returned_date:
#        instance.physical_book.status = 'available'
#    elif instance.status == 'active':
#        instance.physical_book.status = 'borrowed'
#    elif instance.status == 'lost':
#        instance.physical_book.status = 'lost'
    
#    instance.physical_book.save(update_fields=['status'])

# ====================================================================
# 11. MANAGERS PERSONNALISÉS
# ====================================================================

class ActiveBookManager(models.Manager):
    """Manager pour les livres actifs uniquement"""
    def get_queryset(self):
        return super().get_queryset().filter(status='active')

class AvailablePhysicalBookManager(models.Manager):
    """Manager pour les livres physiques disponibles"""
    def get_queryset(self):
        return super().get_queryset().filter(status='available')



# ====================================================================
# 12. MÉTHODES UTILITAIRES
# ====================================================================

class LibraryUtils:
    """Classe utilitaire pour les opérations courantes"""
    

    
    @staticmethod
    def calculate_due_date(loan_period_days=None):
        """Calcule la date d'échéance d'un emprunt"""
        if not loan_period_days:
            settings = LibrarySettings.get_settings()
            loan_period_days = settings.default_loan_period_days
        
        return timezone.now() + timedelta(days=loan_period_days)
    
    @staticmethod
    def can_user_borrow(user):
        """Vérifie si un utilisateur peut emprunter des livres"""
        settings = LibrarySettings.get_settings()
        active_borrowings = Borrowing.objects.filter(
            user=user, 
            status='active'
        ).count()
        
        return active_borrowings < settings.max_books_per_user
    
    @staticmethod
    def get_popular_books(limit=10, days=30):
        """Récupère les livres populaires"""
        from django.utils import timezone
        from datetime import timedelta
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        return Book.active_objects.filter(
            analytics__metric_type='book_view',
            analytics__created_at__gte=cutoff_date
        ).annotate(
            popularity_score=models.Count('analytics')
        ).order_by('-popularity_score')[:limit]


class Language(models.Model):
    """Langues des livres"""
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50, unique=True)
    code = models.CharField(max_length=5, unique=True)  # fr, en, es, etc.
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Publisher(models.Model):
    """Éditeurs"""
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200, unique=True)
    website = models.URLField(blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Author(models.Model):
    """Auteurs"""
    id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    birth_date = models.DateField(null=True, blank=True)
    death_date = models.DateField(null=True, blank=True)
    nationality = models.CharField(max_length=100, blank=True)
    biography = models.TextField(blank=True)
    photo = models.ImageField(upload_to='authors/', null=True, blank=True)
    website = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __str__(self):
        return self.full_name

class Category(models.Model):
    """Catégories de livres"""
    id = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'categories'


class Livre(models.Model):
    """Livres - Catalogue principal"""
    FORMAT_CHOIX = [
        ('PHYSIQUE', 'Physique'),
        ('NUMERIQUE', 'Numérique'),
        ('PHYSIQUE + NUMERIQUE', 'Physique + Numérique'),
    ]

    id = models.AutoField(primary_key=True)
    titre= models.CharField(max_length=300)
    sous_titre = models.CharField(max_length=300, blank=True)
    isbn = models.CharField(max_length=17, unique=True, null=True, blank=True)
    isbn13 = models.CharField(max_length=17, unique=True, null=True, blank=True)
    auteurs = models.ManyToManyField(Author, related_name='books')
    categorie = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='books')
    editeur = models.ForeignKey(Publisher, on_delete=models.SET_NULL, null=True, related_name='books')
    language = models.ForeignKey(Language, on_delete=models.SET_NULL, null=True, related_name='books')
    
    # Détails du livre
    description = models.TextField(blank=True)
    resume = models.TextField(blank=True)  # Résumé court
    nombre_de_pages = models.IntegerField(null=True, blank=True)
    date_publication = models.DateField(null=True, blank=True)
    edition = models.CharField(max_length=50, blank=True)
    quantite = models.IntegerField(default=0)
    
    # Images et fichiers
    image_couverture = models.ImageField(upload_to='book_covers/', null=True, blank=True)
    resume_gratuit = models.FileField(upload_to='book_samples/', null=True, blank=True)  # Extrait gratuit ou version numérique complète
    

    
    # Prix et disponibilité numérique
    prix_version_physique = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Métadonnées
    tags = models.JSONField(default=list, blank=True) 
    
    # Statistiques
    view_count = models.IntegerField(default=0)
    download_count = models.IntegerField(default=0)
    note_moyenne = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    note_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_absolute_url(self):
        return reverse('book_detail', kwargs={'pk': self.pk})

    def increment_view_count(self):
        self.view_count += 1
        self.save(update_fields=['view_count'])

    @property
    def authors_list(self):
        return ", ".join([author.full_name for author in self.auteurs.all()])

    def __str__(self):
        return f"{self.titre} - {self.authors_list}"
        
    def is_available(self):
        """Vérifie si le livre est disponible pour l'emprunt"""
        # Vérifier si le livre a une quantité > 0
        if self.quantite <= 0:
            return False
            
        # Vérifier s'il y a des exemplaires disponibles
        exemplaires_disponibles = self.exemplaires.filter(status='disponible').count()
        return exemplaires_disponibles > 0



# ====================================================================
# 3. MODÈLES DE RÉSERVATIONS ET EMPRUNTS
# ====================================================================

class Reservation(models.Model):
    """Réservations de livres physiques"""
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('ready', 'Prêt à retirer'),
        ('completed', 'Terminée'),
        ('cancelled', 'Annulée'),
        ('expired', 'Expirée'),
    ]

    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='reservations')
    book = models.ForeignKey(Livre, on_delete=models.CASCADE, related_name='reservations')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    reservation_date = models.DateTimeField(auto_now_add=True)
    available_date = models.DateTimeField(null=True, blank=True)  # Date de disponibilité
    expiry_date = models.DateTimeField(null=True, blank=True)  # Date d'expiration de la réservation
    pickup_date = models.DateTimeField(null=True, blank=True)  # Date de retrait
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Réservation - {self.user.username} - {self.book.title}"



class Emprunt(models.Model):
    """Emprunts de livres physiques"""
    STATUS_CHOICES = [
        ('active', 'En cours'),
        ('returned', 'Rendu'),
        ('overdue', 'En retard'),
        ('lost', 'Perdu'),
    ]

    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='borrowings')
    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name='borrowings', null=True, blank=True)
    # Rendre le champ nullable temporairement pour la migration
    exemplaire = models.ForeignKey('bibliothequaire.ExemplaireLivre', on_delete=models.CASCADE, related_name='emprunts', null=True, blank=True)
    borrowed_date = models.DateTimeField(auto_now_add=True)
    due_date = models.DateTimeField()
    returned_date = models.DateTimeField(null=True, blank=True)
    extended_count = models.IntegerField(default=0)  # Nombre de prolongations
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    late_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    notes = models.TextField(blank=True)
    
    # Qui a enregistré l'emprunt/retour
    borrowed_by_staff = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_borrowings')
    returned_to_staff = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_returns')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_overdue(self):
        from django.utils import timezone
        return self.status == 'active' and timezone.now() > self.due_date

    def calculate_late_fee(self):
        if self.is_overdue:
            from django.utils import timezone
            days_late = (timezone.now() - self.due_date).days
            settings = LibrarySettings.objects.first()
            if settings:
                return days_late * settings.late_fee_per_day
        return Decimal('0.00')

    def __str__(self):
        return f"Emprunt - {self.user.username} - {self.exemplaire.livre.titre} ({self.exemplaire.code_exemplaire})"



# ====================================================================
# 5. MODÈLES DE CONTENU ET INTERACTION
# ====================================================================

class avis(models.Model):
    """Avis et notes des livres"""
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='reviews')
    book = models.ForeignKey(Livre, on_delete=models.CASCADE, related_name='reviews')
    note = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Avis de {self.user.username} ({self.note}/5)"



# ====================================================================
# 6. MODÈLES DE SÉCURITÉ ET PROTECTION
# ====================================================================

class DigitalRights(models.Model):
    """Gestion des droits numériques (DRM)"""
    id = models.AutoField(primary_key=True)
    book = models.ForeignKey(Livre, on_delete=models.CASCADE, related_name='digital_rights')
    access_token = models.CharField(max_length=255, unique=True)
    device_limit = models.IntegerField(default=5)
    download_limit = models.IntegerField(default=10)
    current_downloads = models.IntegerField(default=0)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Droits numériques - {self.book.titre}"
#==============================================================
#7. autres models
#==============================================================
class UserActivity(models.Model):
    """Historique des activités utilisateur"""
    ACTION_CHOICES = [
        ('login', 'Connexion'),
        ('logout', 'Déconnexion'),
        ('book_view', 'Consultation livre'),
        ('book_search', 'Recherche'),
        ('reservation', 'Réservation'),
        ('purchase', 'Achat'),
        ('reading_start', 'Début lecture'),
        ('reading_end', 'Fin lecture'),
    ]
    
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='activities')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    details = models.JSONField(default=dict, blank=True)  # Détails spécifiques à l'action
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_activities'
        indexes = [
            models.Index(fields=['user', 'action']),
            models.Index(fields=['created_at']),
        ]

class DeviceSession(models.Model):
    """Sessions de lecture sur différents appareils"""
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='device_sessions')
    device_id = models.CharField(max_length=255)  # Identifiant unique de l'appareil
    device_name = models.CharField(max_length=100, blank=True)  # Nom de l'appareil
    device_type = models.CharField(max_length=50, blank=True)  # mobile, desktop, tablet
    browser = models.CharField(max_length=100, blank=True)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    last_activity = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'device_sessions'
        unique_together = ['user', 'device_id']
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['last_activity']),
        ]

# ====================================================================
# 2. MODÈLES DE CATALOGUE
# ====================================================================




class SecurityLog(models.Model):
    """Logs de sécurité pour détecter les activités suspectes"""
    EVENT_TYPES = [
        ('login_attempt', 'Tentative de connexion'),
        ('login_success', 'Connexion réussie'),
        ('login_failed', 'Connexion échouée'),
        ('download_attempt', 'Tentative de téléchargement'),
        ('suspicious_activity', 'Activité suspecte'),
        ('drm_violation', 'Violation DRM'),
        ('multiple_devices', 'Connexions multiples'),
        ('book_access', 'Accès livre'),
        ('screenshot_attempt', 'Tentative de capture d\'écran'),
    ]

    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, null=True, blank=True, related_name='security_logs')
    event_type = models.CharField(max_length=50, choices=EVENT_TYPES)
    description = models.TextField()
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    book = models.ForeignKey(Livre, on_delete=models.SET_NULL, null=True, blank=True)
    severity = models.CharField(max_length=20, choices=[
        ('low', 'Faible'),
        ('medium', 'Moyen'),
        ('high', 'Élevé'),
        ('critical', 'Critique'),
    ], default='low')
    metadata = models.JSONField(default=dict, blank=True)  # Données supplémentaires
    created_at = models.DateTimeField(auto_now_add=True)

class Analytics(models.Model):
    """Données analytiques de l'application"""
    METRIC_TYPES = [
        ('page_view', 'Vue de page'),
        ('book_view', 'Vue de livre'),
        ('search', 'Recherche'),
        ('download', 'Téléchargement'),
        ('purchase', 'Achat'),
        ('registration', 'Inscription'),
        ('login', 'Connexion'),
    ]

    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)
    session_id = models.CharField(max_length=255, blank=True)
    metric_type = models.CharField(max_length=50, choices=METRIC_TYPES)
    
    # Données contextuelles
    book = models.ForeignKey(Livre, on_delete=models.SET_NULL, null=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Métadonnées techniques
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    referrer = models.URLField(blank=True)
    page_url = models.URLField(blank=True)
    
    # Données géographiques (optionnel)
    country = models.CharField(max_length=2, blank=True)
    city = models.CharField(max_length=100, blank=True)
    
    # Métadonnées supplémentaires
    metadata = models.JSONField(default=dict, blank=True)
    value = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # Valeur monétaire
    
    created_at = models.DateTimeField(auto_now_add=True)




class SearchQuery(models.Model):
    """Historique des recherches pour améliorer les recommandations"""
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)
    query = models.CharField(max_length=500)
    results_count = models.IntegerField(default=0)
    clicked_book = models.ForeignKey(Livre, on_delete=models.SET_NULL, null=True, blank=True)  # Livre cliqué
    filters_used = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


# ====================================================================
# 8. MODÈLES D'ANALYTICS ET REPORTING
# ====================================================================




class Report(models.Model):
    """Rapports générés automatiquement"""
    REPORT_TYPES = [
        ('daily_stats', 'Statistiques quotidiennes'),
        ('monthly_stats', 'Statistiques mensuelles'),
        ('book_popularity', 'Popularité des livres'),
        ('user_activity', 'Activité des utilisateurs'),
        ('revenue_report', 'Rapport de revenus'),
        ('overdue_books', 'Livres en retard'),
    ]

    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200)
    report_type = models.CharField(max_length=50, choices=REPORT_TYPES)
    description = models.TextField(blank=True)
    
    # Paramètres du rapport
    date_from = models.DateField()
    date_to = models.DateField()
    filters = models.JSONField(default=dict, blank=True)  # Filtres appliqués
    
    # Données du rapport
    data = models.JSONField(default=dict, blank=True)  # Données calculées
    file_path = models.FileField(upload_to='reports/', null=True, blank=True)  # PDF/Excel généré
    
    # Métadonnées
    generated_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)
    is_scheduled = models.BooleanField(default=False)  # Rapport automatique
    next_generation = models.DateTimeField(null=True, blank=True)  # Prochaine génération
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


# ====================================================================
# 9. MODÈLES POUR FONCTIONNALITÉS AVANCÉES
# ====================================================================




class Recommendation(models.Model):
    """Recommandations personnalisées"""
    RECOMMENDATION_TYPES = [
        ('collaborative', 'Filtrage collaboratif'),
        ('content_based', 'Basé sur le contenu'),
        ('popular', 'Populaire'),
        ('new_releases', 'Nouveautés'),
        ('similar_users', 'Utilisateurs similaires'),
    ]

    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='recommendations')
    book = models.ForeignKey(Livre, on_delete=models.CASCADE)
    recommendation_type = models.CharField(max_length=50, choices=RECOMMENDATION_TYPES)
    score = models.DecimalField(max_digits=5, decimal_places=2)  # Score de recommandation
    reason = models.CharField(max_length=500, blank=True)  # Raison de la recommandation
    
    # Suivi de performance
    was_clicked = models.BooleanField(default=False)
    was_purchased = models.BooleanField(default=False)
    was_reserved = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()  # Date d'expiration de la recommandation



class BookCollection(models.Model):
    """Collections thématiques de livres (créées par les bibliothécaires)"""
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200)
    description = models.TextField()
    books = models.ManyToManyField(Livre, related_name='collections')
    cover_image = models.ImageField(upload_to='collections/', null=True, blank=True)
    slug = models.SlugField(unique=True, blank=True)
    
    # Métadonnées
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sort_order = models.IntegerField(default=0)
    
    # SEO
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


# ====================================================================
# 4. MODÈLES D'ÉVALUATION ET INTERACTION
# ====================================================================

class Note(models.Model):
    """Notes/évaluations des livres par les lecteurs"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='notes')
    livre = models.ForeignKey(Livre, on_delete=models.CASCADE, related_name='notes')
    note = models.IntegerField(choices=[(i, i) for i in range(1, 6)], help_text="Note de 1 à 5 étoiles")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('user', 'livre')  # Un utilisateur ne peut noter qu'une fois par livre
        db_table = 'notes'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.livre.titre} ({self.note}★)"


class Commentaire(models.Model):
    """Commentaires des lecteurs sur les livres"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='commentaires')
    livre = models.ForeignKey(Livre, on_delete=models.CASCADE, related_name='commentaires')
    contenu = models.TextField(max_length=1000, help_text="Votre avis sur le livre")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('user', 'livre')  # Un utilisateur ne peut commenter qu'une fois par livre
        db_table = 'commentaires'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.livre.titre}"


class LikeLivre(models.Model):
    """J'aime des lecteurs sur les livres"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='likes_livres')
    livre = models.ForeignKey(Livre, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'livre')  # Un utilisateur ne peut liker qu'une fois par livre
        db_table = 'likes_livres'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} ❤️ {self.livre.titre}"


# ====================================================================
# SYSTÈME DE CHAT EN TEMPS RÉEL
# ====================================================================

class ChatMessage(models.Model):
    """Messages du chat général"""
    auteur = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='chat_messages')
    contenu = models.TextField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'chat_messages'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['-created_at']),
        ]
    
    def __str__(self):
        return f"{self.auteur.username} - {self.created_at}"
    
    def to_dict(self):
        """Convertir en dictionnaire pour JSON"""
        # Afficher le nom et prénom, sinon le prénom, sinon le nom, sinon l'email
        full_name = self.auteur.get_full_name().strip()
        if not full_name:
            full_name = self.auteur.first_name or self.auteur.last_name or self.auteur.email
        
        return {
            'id': self.id,
            'auteur': full_name,
            'auteur_id': self.auteur.id,
            'contenu': self.contenu,
            'created_at': self.created_at.strftime('%H:%M:%S'),
            'avatar': full_name[0].upper() if full_name else 'U'
        }


class CollectionChatMessage(models.Model):
    """Messages du chat par collection"""
    collection = models.ForeignKey(BookCollection, on_delete=models.CASCADE, related_name='chat_messages')
    auteur = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='collection_chat_messages')
    contenu = models.TextField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'collection_chat_messages'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['collection', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.auteur.username} - {self.collection.name}"
    
    def to_dict(self):
        """Convertir en dictionnaire pour JSON"""
        full_name = self.auteur.get_full_name().strip()
        if not full_name:
            full_name = self.auteur.first_name or self.auteur.last_name or self.auteur.email
        
        return {
            'id': self.id,
            'auteur': full_name,
            'auteur_id': self.auteur.id,
            'contenu': self.contenu,
            'created_at': self.created_at.strftime('%H:%M:%S'),
            'avatar': full_name[0].upper() if full_name else 'U'
        }
