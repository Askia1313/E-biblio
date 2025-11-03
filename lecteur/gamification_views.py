"""
Vues pour le système de Concept de la Semaine et Gamification
"""

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from datetime import timedelta
import json
import logging

from authentification.gamification_models import (
    WeeklyConceptChallenge, ConceptQuestion, ConcoursSamediParticipation,
    UserGameification, UserBadge
)

logger = logging.getLogger(__name__)


def is_lecteur(user):
    """Vérifier si l'utilisateur est un lecteur"""
    return user.is_authenticated and user.user_type == 'Lecteur'


def lecteur_required(view_func):
    """Décorateur pour les vues réservées aux lecteurs"""
    decorated_view = user_passes_test(is_lecteur)(view_func)
    return decorated_view


@login_required
@lecteur_required
def concept_semaine(request):
    """Affiche le concept de la semaine actuelle"""
    today = timezone.now().date()
    
    # Trouver le concept actif pour cette semaine
    concept = WeeklyConceptChallenge.objects.filter(
        semaine_debut__lte=today,
        semaine_fin__gte=today,
        is_active=True
    ).first()
    
    if not concept:
        # Si pas de concept cette semaine, afficher le dernier
        concept = WeeklyConceptChallenge.objects.filter(is_active=True).first()
    
    # Vérifier si l'utilisateur a participé au concours
    participation = None
    if concept:
        participation = ConcoursSamediParticipation.objects.filter(
            user=request.user,
            challenge=concept
        ).first()
    
    # Récupérer le classement du concours
    classement = []
    if concept:
        classement = ConcoursSamediParticipation.objects.filter(
            challenge=concept
        ).select_related('user').order_by('-score', 'temps_total_secondes')[:10]
    
    context = {
        'concept': concept,
        'participation': participation,
        'classement': classement,
    }
    
    return render(request, 'lecteur/concept_semaine.html', context)


@login_required
@lecteur_required
def concours_samedi(request, concept_id):
    """Page du concours QCM du samedi - OUVERT UNIQUEMENT SAMEDI 21H30-21H40"""
    from datetime import datetime, time
    
    concept = get_object_or_404(WeeklyConceptChallenge, id=concept_id, is_active=True)
    
    # Vérifier si c'est samedi et entre 21H30 et 21H40
    now = timezone.now()
    is_saturday = now.weekday() == 5  # 5 = samedi
    current_time = now.time()
    start_time = time(21, 30)  # 21H30
    end_time = time(21, 40)    # 21H40
    
    # Vérifier si l'utilisateur a déjà participé
    participation_existante = ConcoursSamediParticipation.objects.filter(
        user=request.user,
        challenge=concept
    ).first()
    
    if participation_existante:
        # Rediriger vers les résultats
        return render(request, 'lecteur/concours_resultats.html', {
            'concept': concept,
            'participation': participation_existante,
        })
    
    # Vérifier la fenêtre de temps
    if not is_saturday or not (start_time <= current_time <= end_time):
        return render(request, 'lecteur/concours_fermé.html', {
            'concept': concept,
            'message': '❌ Le concours est ouvert UNIQUEMENT le samedi de 21H30 à 21H40',
            'heure_actuelle': now.strftime('%A %H:%M:%S'),
        })
    
    # Récupérer les questions
    questions = concept.questions.all().order_by('ordre')
    
    context = {
        'concept': concept,
        'questions': questions,
        'nombre_questions': questions.count(),
        'start_time': start_time.isoformat(),
        'end_time': end_time.isoformat(),
    }
    
    return render(request, 'lecteur/concours_samedi.html', context)


@login_required
@lecteur_required
@require_http_methods(["POST"])
def api_soumettre_concours(request, concept_id):
    """API pour soumettre les réponses du concours"""
    try:
        concept = get_object_or_404(WeeklyConceptChallenge, id=concept_id)
        data = json.loads(request.body)
        
        reponses = data.get('reponses', {})  # {question_id: 'A', ...}
        temps_total = data.get('temps_total', 0)  # en secondes
        cheating_attempt = data.get('cheating_attempt', False)
        
        # Vérifier si l'utilisateur a déjà participé
        if ConcoursSamediParticipation.objects.filter(
            user=request.user,
            challenge=concept
        ).exists():
            return JsonResponse({
                'success': False,
                'error': 'Vous avez déjà participé à ce concours'
            })
        
        # Si tentative de triche, créer une participation avec 0
        if cheating_attempt:
            participation = ConcoursSamediParticipation.objects.create(
                user=request.user,
                challenge=concept,
                score=0,
                nombre_bonnes_reponses=0,
                nombre_questions=concept.questions.count(),
                pourcentage=0,
                temps_total_secondes=temps_total,
                bonus_rapidite=0,
                cheating_attempt=True
            )
            return JsonResponse({
                'success': True,
                'message': 'Tentative de triche enregistrée. Vous recevez 0/20.'
            })
        
        # Calculer le score
        questions = concept.questions.all()
        score = 0
        bonnes_reponses = 0
        
        for question in questions:
            reponse_utilisateur = reponses.get(str(question.id))
            if reponse_utilisateur == question.reponse_correcte:
                score += question.points
                bonnes_reponses += 1
        
        # Bonus rapidité (si répondu en moins de 30 minutes)
        bonus_rapidite = 0
        if temps_total < 1800:  # 30 minutes
            bonus_rapidite = 50
            score += bonus_rapidite
        
        # Créer la participation
        participation = ConcoursSamediParticipation.objects.create(
            user=request.user,
            challenge=concept,
            score=score,
            nombre_bonnes_reponses=bonnes_reponses,
            nombre_questions=questions.count(),
            pourcentage=(bonnes_reponses / questions.count() * 100) if questions.count() > 0 else 0,
            temps_total_secondes=temps_total,
            bonus_rapidite=bonus_rapidite
        )
        
        # Mettre à jour la gamification
        gamification, created = UserGameification.objects.get_or_create(
            user=request.user
        )
        
        gamification.points_totaux += score
        gamification.nombre_concours_participations += 1
        
        if score > gamification.meilleur_score:
            gamification.meilleur_score = score
        
        # Vérifier les badges
        if bonnes_reponses == questions.count():
            # Perfectionist badge
            UserBadge.objects.get_or_create(
                user=request.user,
                badge_type='perfectionist',
                defaults={
                    'description': 'Toutes les réponses correctes!',
                    'icon': '🎯'
                }
            )
        
        if temps_total < 600:  # Moins de 10 minutes
            UserBadge.objects.get_or_create(
                user=request.user,
                badge_type='speedrunner',
                defaults={
                    'description': 'Concours complété en moins de 10 minutes!',
                    'icon': '⚡'
                }
            )
        
        # Vérifier le niveau
        if gamification.points_totaux >= gamification.points_pour_prochain_niveau:
            gamification.niveau += 1
            gamification.points_pour_prochain_niveau += 100
            
            UserBadge.objects.get_or_create(
                user=request.user,
                badge_type='champion',
                defaults={
                    'description': f'Atteint le niveau {gamification.niveau}!',
                    'icon': '👑'
                }
            )
        
        gamification.save()
        
        return JsonResponse({
            'success': True,
            'score': score,
            'bonnes_reponses': bonnes_reponses,
            'nombre_questions': questions.count(),
            'pourcentage': float(participation.pourcentage),
            'bonus_rapidite': bonus_rapidite,
            'nouveau_niveau': gamification.niveau,
            'points_totaux': gamification.points_totaux,
        })
    
    except Exception as e:
        logger.error(f"Erreur dans soumettre_concours: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@lecteur_required
def classement_global(request):
    """Affiche le classement global des utilisateurs"""
    classement = UserGameification.objects.all().order_by('-points_totaux', '-niveau')[:100]
    
    # Ajouter le rang
    for i, user_game in enumerate(classement, 1):
        user_game.rang = i
    
    # Créer ou récupérer la gamification de l'utilisateur
    utilisateur_gamification, created = UserGameification.objects.get_or_create(
        user=request.user
    )
    
    # Trouver la position de l'utilisateur actuel
    position_utilisateur = UserGameification.objects.filter(
        points_totaux__gt=utilisateur_gamification.points_totaux
    ).count() + 1
    
    context = {
        'classement': classement,
        'position_utilisateur': position_utilisateur,
        'utilisateur_gamification': utilisateur_gamification,
    }
    
    return render(request, 'lecteur/classement_global.html', context)


@login_required
@lecteur_required
def profil_gamification(request):
    """Affiche le profil de gamification de l'utilisateur"""
    gamification, created = UserGameification.objects.get_or_create(
        user=request.user
    )
    
    badges = UserBadge.objects.filter(user=request.user)
    participations = ConcoursSamediParticipation.objects.filter(
        user=request.user
    ).select_related('challenge').order_by('-date_participation')[:10]
    
    context = {
        'gamification': gamification,
        'badges': badges,
        'participations': participations,
    }
    
    return render(request, 'lecteur/profil_gamification.html', context)
