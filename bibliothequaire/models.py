from django.db import models
import uuid
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings

# Import déplacé pour éviter l'import circulaire
from django.apps import apps

# Create your models here.

class Bibliotheque(models.Model):
    """Représente une bibliothèque physique dans le système multi-tenant"""
    id = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True)
    adresse = models.TextField(blank=True)
    telephone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    responsable = models.ForeignKey('authentification.CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='bibliotheques_gerees')
    horaires = models.JSONField(default=dict, blank=True)
    description = models.TextField(blank=True)
    logo = models.ImageField(upload_to='bibliotheques/logos/', null=True, blank=True)
    est_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.nom
    
    class Meta:
        verbose_name = "Bibliothèque"
        verbose_name_plural = "Bibliothèques"
        ordering = ['nom']

class ExemplaireLivre(models.Model):
    """Représente un exemplaire physique unique d'un livre"""
    STATUS_CHOICES = [
        ('disponible', 'Disponible'),
        ('emprunte', 'Emprunté'),
        ('reserve', 'Réservé'),
        ('en_reparation', 'En réparation'),
        ('perdu', 'Perdu'),
        ('retire', 'Retiré de la circulation'),
    ]
    
    id = models.AutoField(primary_key=True)
    # Utilisation de apps.get_model pour éviter l'import circulaire
    livre = models.ForeignKey('authentification.Livre', on_delete=models.CASCADE, related_name='exemplaires')
    bibliotheque = models.ForeignKey(Bibliotheque, on_delete=models.CASCADE, related_name='exemplaires', null=True, blank=True)
    code_exemplaire = models.CharField(max_length=20, unique=True)
    etat = models.CharField(max_length=50, default='Bon état')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='disponible')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        # Générer automatiquement un code unique si non défini
        if not self.code_exemplaire:
            # Format: LIV-{ID du livre}-{UUID court}
            short_uuid = str(uuid.uuid4())[:8]
            self.code_exemplaire = f"LIV-{self.livre.id}-{short_uuid}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.livre.titre} - {self.code_exemplaire}"
    
    def est_disponible(self):
        return self.status == 'disponible'
    
    class Meta:
        verbose_name = "Exemplaire de livre"
        verbose_name_plural = "Exemplaires de livres"


@receiver(post_save, sender='authentification.Livre')
def create_book_copies(sender, instance, created, **kwargs):
    """
    Signal pour créer automatiquement des exemplaires lorsqu'un livre est créé
    ou que sa quantité est modifiée
    """
    # Pas besoin d'importer ExemplaireLivre ici car nous sommes déjà dans le même module
    
    # Récupérer le nombre actuel d'exemplaires pour ce livre
    exemplaires_existants = ExemplaireLivre.objects.filter(livre=instance).count()
    
    # Si le nombre d'exemplaires souhaité est supérieur au nombre actuel
    if instance.quantite > exemplaires_existants:
        # Créer les exemplaires manquants
        for i in range(exemplaires_existants, instance.quantite):
            ExemplaireLivre.objects.create(livre=instance)
    
    # Si le nombre d'exemplaires souhaité est inférieur au nombre actuel
    # On pourrait marquer les exemplaires en trop comme "retirés" au lieu de les supprimer
    elif instance.quantite < exemplaires_existants:
        # Récupérer les exemplaires disponibles (non empruntés)
        exemplaires_disponibles = ExemplaireLivre.objects.filter(
            livre=instance, 
            status='disponible'
        ).order_by('-created_at')  # Du plus récent au plus ancien
        
        # Calculer combien d'exemplaires doivent être retirés
        a_retirer = exemplaires_existants - instance.quantite
        
        # Marquer les exemplaires en trop comme "retirés"
        for exemplaire in exemplaires_disponibles[:a_retirer]:
            exemplaire.status = 'retire'
            exemplaire.save()
