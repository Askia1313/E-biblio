"""
Service pour générer automatiquement le Concept de la Semaine avec l'IA Gemini
"""

import os
import json
from datetime import datetime, timedelta
from authentification.gamification_models import WeeklyConceptChallenge, ConceptQuestion
from .ai_service import BookRecommendationAI


class ConceptWeeklyGenerator:
    """Générateur de Concept de la Semaine avec IA"""
    
    MODEL_NAME = "gemini-2.0-flash-exp"
    
    SYSTEM_PROMPT = """Tu es un expert en informatique et en pédagogie. 
    Tu dois générer un concept informatique complet pour la semaine.
    
    Réponds TOUJOURS en JSON avec cette structure exacte:
    {
        "titre": "Titre du concept",
        "description_courte": "Description courte (max 500 caractères)",
        "explication_complete": "Explication détaillée et complète du concept",
        "liens_documentation": [
            {"titre": "Titre du lien", "url": "https://..."},
            {"titre": "Titre du lien", "url": "https://..."}
        ],
        "projet_titre": "Titre du projet",
        "projet_description": "Description détaillée du projet",
        "projet_difficulte": "facile|moyen|difficile",
        "projet_ressources": "Ressources et outils nécessaires",
        "questions": [
            {
                "question": "Question 1?",
                "reponse_a": "Option A",
                "reponse_b": "Option B",
                "reponse_c": "Option C",
                "reponse_d": "Option D",
                "reponse_correcte": "A|B|C|D",
                "explication": "Explication de la réponse",
                "difficulte": "facile|moyen|difficile",
                "points": 10
            }
        ]
    }
    """
    
    @classmethod
    def generate_concept(cls, topic=None):
        """
        Génère un concept de la semaine en utilisant le chatbot IA
        
        Args:
            topic: Sujet optionnel (ex: "Python", "Algorithmes", etc.)
        
        Returns:
            WeeklyConceptChallenge object ou None si erreur
        """
        try:
            # Déterminer le sujet si non fourni
            if not topic:
                topics = [
                    "Les Algorithmes de Tri",
                    "Les Structures de Données",
                    "La Programmation Orientée Objet",
                    "Les Bases de Données SQL",
                    "Le Développement Web avec Django",
                    "Les API REST",
                    "La Sécurité Informatique",
                    "Le Machine Learning",
                    "Les Design Patterns",
                    "Git et le Contrôle de Version"
                ]
                import random
                topic = random.choice(topics)
            
            print(f"🤖 Génération du concept sur: {topic}")
            
            # Utiliser le chatbot pour générer
            prompt = f"""Génère un concept informatique complet pour la semaine sur: "{topic}"

Réponds TOUJOURS en JSON avec cette structure EXACTE:
{{
    "titre": "Titre du concept",
    "description_courte": "Description courte (max 500 caractères)",
    "explication_complete": "Explication détaillée et complète du concept",
    "liens_documentation": [
        {{"titre": "Titre du lien", "url": "https://..."}},
        {{"titre": "Titre du lien", "url": "https://..."}}
    ],
    "projet_titre": "Titre du projet",
    "projet_description": "Description détaillée du projet",
    "projet_difficulte": "facile|moyen|difficile",
    "projet_ressources": "Ressources et outils nécessaires",
    "questions": [
        {{
            "question": "Question 1?",
            "reponse_a": "Option A",
            "reponse_b": "Option B",
            "reponse_c": "Option C",
            "reponse_d": "Option D",
            "reponse_correcte": "A|B|C|D",
            "explication": "Explication de la réponse",
            "difficulte": "facile|moyen|difficile",
            "points": 10
        }}
    ]
}}

Assure-toi que:
1. L'explication est détaillée et pédagogique
2. Le projet est concret et réalisable
3. Les questions sont variées (facile, moyen, difficile)
4. Les liens de documentation sont réels et pertinents
5. La réponse est TOUJOURS un JSON valide"""
            
            # Appeler le chatbot
            result = BookRecommendationAI.generate_recommendation(prompt)
            
            if not result.get('success'):
                print(f"❌ Erreur du chatbot: {result.get('response')}")
                return None
            
            response_text = result.get('response', '')
            
            # Extraire le JSON
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if not json_match:
                print("❌ Pas de JSON trouvé dans la réponse")
                return None
            
            data = json.loads(json_match.group())
            
            # Créer le concept
            semaine_debut = datetime.now().date()
            semaine_fin = semaine_debut + timedelta(days=6)
            
            concept = WeeklyConceptChallenge.objects.create(
                titre=data.get('titre', 'Concept'),
                description_courte=data.get('description_courte', '')[:500],
                explication_complete=data.get('explication_complete', ''),
                liens_documentation=data.get('liens_documentation', []),
                projet_titre=data.get('projet_titre', ''),
                projet_description=data.get('projet_description', ''),
                projet_difficulte=data.get('projet_difficulte', 'moyen'),
                projet_ressources=data.get('projet_ressources', ''),
                semaine_debut=semaine_debut,
                semaine_fin=semaine_fin,
                is_active=True
            )
            
            # Créer 20 questions (5 faciles, 10 moyennes, 5 difficiles)
            questions_data = data.get('questions', [])
            
            # Si pas assez de questions, en générer plus
            if len(questions_data) < 20:
                # Dupliquer et varier les questions existantes
                import random
                for _ in range(20 - len(questions_data)):
                    q = random.choice(questions_data)
                    questions_data.append(q)
            
            # Mélanger les questions
            import random
            random.shuffle(questions_data)
            
            # Créer les 20 questions
            for i, q_data in enumerate(questions_data[:20]):
                ConceptQuestion.objects.create(
                    challenge=concept,
                    question_text=q_data.get('question', ''),
                    reponse_a=q_data.get('reponse_a', ''),
                    reponse_b=q_data.get('reponse_b', ''),
                    reponse_c=q_data.get('reponse_c', ''),
                    reponse_d=q_data.get('reponse_d', ''),
                    reponse_correcte=q_data.get('reponse_correcte', 'A'),
                    explication=q_data.get('explication', ''),
                    niveau_difficulte=q_data.get('difficulte', 'moyen'),
                    points=q_data.get('points', 10),
                    ordre=i
                )
            
            print(f"✅ Concept généré: {concept.titre}")
            return concept
        
        except Exception as e:
            print(f"❌ Erreur lors de la génération: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    @classmethod
    def generate_concept_command(cls):
        """Commande Django pour générer le concept"""
        return cls.generate_concept()
