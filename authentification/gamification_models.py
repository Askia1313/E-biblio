"""
Modèles pour le système de Concept de la Semaine avec Gamification
"""

from django.db import models
from django.contrib.auth import get_user_model
from django.apps import apps

CustomUser = get_user_model()

def get_livre_model():
    """Get Livre model lazily to avoid circular imports"""
    return apps.get_model('authentification', 'Livre')


class WeeklyConceptChallenge(models.Model):
    """Concept de la semaine avec résumé, explication et projet"""
    id = models.AutoField(primary_key=True)
    
    # Informations du concept
    titre = models.CharField(max_length=200)
    description_courte = models.CharField(max_length=500)
    explication_complete = models.TextField()
    
    # Ressources
    liens_documentation = models.JSONField(default=list, blank=True)
    ressources_livres = models.ManyToManyField('Livre', related_name='weekly_challenges', blank=True)
    
    # Projet concret
    projet_titre = models.CharField(max_length=200)
    projet_description = models.TextField()
    projet_difficulte = models.CharField(
        max_length=20,
        choices=[('facile', 'Facile'), ('moyen', 'Moyen'), ('difficile', 'Difficile')],
        default='moyen'
    )
    projet_ressources = models.TextField(blank=True)
    
    # Dates
    semaine_debut = models.DateField()
    semaine_fin = models.DateField()
    concours_samedi_heure = models.TimeField(default='21:30')
    concours_samedi_duree_minutes = models.IntegerField(default=10)
    
    # Métadonnées
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'weekly_concept_challenges'
        ordering = ['-semaine_debut']
    
    def __str__(self):
        return f"{self.titre} ({self.semaine_debut})"


class ConceptQuestion(models.Model):
    """Questions QCM pour le concours du samedi"""
    id = models.AutoField(primary_key=True)
    challenge = models.ForeignKey(WeeklyConceptChallenge, on_delete=models.CASCADE, related_name='questions')
    
    question_text = models.TextField()
    niveau_difficulte = models.CharField(
        max_length=20,
        choices=[('facile', 'Facile'), ('moyen', 'Moyen'), ('difficile', 'Difficile')],
        default='moyen'
    )
    points = models.IntegerField(default=10)
    
    reponse_a = models.CharField(max_length=500)
    reponse_b = models.CharField(max_length=500)
    reponse_c = models.CharField(max_length=500)
    reponse_d = models.CharField(max_length=500)
    
    reponse_correcte = models.CharField(max_length=1, choices=[('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')])
    explication = models.TextField(blank=True)
    ordre = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'concept_questions'
        ordering = ['challenge', 'ordre']
    
    def __str__(self):
        return f"Q{self.ordre}: {self.question_text[:50]}"


class ConcoursSamediParticipation(models.Model):
    """Participation d'un utilisateur au concours du samedi"""
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='concours_participations')
    challenge = models.ForeignKey(WeeklyConceptChallenge, on_delete=models.CASCADE, related_name='participations')
    
    score = models.IntegerField(default=0)
    nombre_bonnes_reponses = models.IntegerField(default=0)
    nombre_questions = models.IntegerField(default=0)
    pourcentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    temps_total_secondes = models.IntegerField(default=0)
    date_participation = models.DateTimeField(auto_now_add=True)
    bonus_rapidite = models.IntegerField(default=0)
    cheating_attempt = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'concours_samedi_participations'
        unique_together = ('user', 'challenge')
        ordering = ['-score', 'temps_total_secondes']
    
    def __str__(self):
        return f"{self.user.username} - {self.challenge.titre}: {self.score} pts"


class UserGameification(models.Model):
    """Système de gamification pour chaque utilisateur"""
    id = models.AutoField(primary_key=True)
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='gamification')
    
    points_totaux = models.IntegerField(default=0)
    niveau = models.IntegerField(default=1)
    points_pour_prochain_niveau = models.IntegerField(default=100)
    
    badges = models.JSONField(default=list, blank=True)
    
    nombre_concours_participations = models.IntegerField(default=0)
    nombre_concours_gagnes = models.IntegerField(default=0)
    meilleur_score = models.IntegerField(default=0)
    
    classement_global = models.IntegerField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'user_gamification'
    
    def __str__(self):
        return f"{self.user.username} - Niveau {self.niveau} ({self.points_totaux} pts)"


class UserBadge(models.Model):
    """Badges gagnés par les utilisateurs"""
    BADGE_TYPES = [
        ('expert_python', 'Expert Python'),
        ('expert_java', 'Expert Java'),
        ('expert_web', 'Expert Web'),
        ('expert_database', 'Expert Bases de Données'),
        ('speedrunner', 'Speedrunner'),
        ('perfectionist', 'Perfectionniste'),
        ('consistent', 'Régulier'),
        ('champion', 'Champion'),
        ('contributor', 'Contributeur'),
    ]
    
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='badges')
    badge_type = models.CharField(max_length=50, choices=BADGE_TYPES)
    description = models.TextField()
    icon = models.CharField(max_length=50, blank=True)
    
    date_obtenu = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'user_badges'
        unique_together = ('user', 'badge_type')
    
    def __str__(self):
        return f"{self.user.username} - {self.get_badge_type_display()}"
