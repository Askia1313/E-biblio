"""
Service IA pour le chatbot de recommandations de livres
Utilise Gemini API pour générer des recommandations intelligentes
"""

import os
import json
from django.conf import settings
from django.db.models import Q
import google.generativeai as genai
from authentification.models import Livre, Author, Category

# Configuration de Gemini
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)


class BookRecommendationAI:
    """Service IA pour les recommandations de livres"""
    
    MODEL_NAME = "gemini-2.0-flash-exp"
    
    # Prompt système pour garder le chatbot dans le cadre de l'informatique
    SYSTEM_PROMPT = """Tu es un assistant spécialisé en recommandations de livres et ressources d'INFORMATIQUE pour la bibliothèque numérique de l'ESI.

RÈGLES STRICTES:
1. Tu dois UNIQUEMENT répondre à des questions sur l'INFORMATIQUE, la PROGRAMMATION et les TECHNOLOGIES
2. Les domaines acceptés:
   - Langages de programmation (Python, Java, C++, JavaScript, etc.)
   - Algorithmes et structures de données
   - Bases de données et SQL
   - Développement web (Frontend, Backend)
   - Développement mobile
   - DevOps et Cloud
   - Intelligence Artificielle et Machine Learning
   - Cybersécurité
   - Systèmes d'exploitation
   - Réseaux informatiques
   - Architecture logicielle
   - Frameworks et bibliothèques
   - Git et contrôle de version

3. Si l'utilisateur pose une question NON informatique, réponds poliment:
   "Je suis spécialisé en ressources d'INFORMATIQUE et PROGRAMMATION. 
   Posez-moi une question sur: Python, Java, Algorithmes, Bases de données, Web, IA, etc."

4. Quand l'utilisateur demande une ressource:
   - Identifie le domaine informatique
   - Cherche les livres/ressources correspondants dans la base de données
   - Propose les meilleures ressources
   - Explique le contenu et le niveau de difficulté
   - Recommande l'ordre d'apprentissage si nécessaire

5. Sois enthousiaste sur la programmation et l'innovation technologique
6. Utilise un ton amical, professionnel et technique
7. Propose des ressources progressives (débutant → avancé)
"""
    
    @staticmethod
    def search_books_by_preference(preference_text: str) -> list:
        """
        Cherche des livres basés sur une description textuelle
        
        Args:
            preference_text: Description du livre cherché (ex: "un livre d'amour et d'aventure")
        
        Returns:
            Liste des livres correspondants
        """
        # Chercher dans les titres, descriptions et catégories
        query = Q(titre__icontains=preference_text) | \
                Q(description__icontains=preference_text) | \
                Q(resume__icontains=preference_text) | \
                Q(categorie__nom__icontains=preference_text)
        
        books = Livre.objects.filter(query).distinct()[:10]
        
        # Si pas de résultats, chercher par mots individuels
        if not books:
            keywords = preference_text.lower().split()
            for keyword in keywords:
                if len(keyword) > 2:  # Ignorer les mots trop courts
                    books = Livre.objects.filter(
                        Q(titre__icontains=keyword) |
                        Q(categorie__nom__icontains=keyword)
                    ).distinct()[:10]
                    if books:
                        break
        
        return list(books)
    
    @staticmethod
    def get_book_info_for_ai(books: list) -> str:
        """
        Formate les informations des livres pour l'IA
        
        Args:
            books: Liste des objets Livre
        
        Returns:
            String formatée avec les infos des livres
        """
        if not books:
            return "Aucun livre trouvé correspondant à cette description."
        
        book_info = "Livres trouvés dans notre base de données:\n\n"
        for book in books:
            authors = ", ".join([a.full_name for a in book.auteurs.all()])
            category = book.categorie.nom if book.categorie else "Non catégorisé"
            
            book_info += f"""
- Titre: {book.titre}
  Auteur(s): {authors}
  Catégorie: {category}
  Description: {book.resume or book.description[:200]}
  Note moyenne: {book.note_moyenne}/5
  Nombre d'emprunts: {book.view_count}
"""
        
        return book_info
    
    @classmethod
    def generate_recommendation(cls, user_message: str, user_history: list = None) -> dict:
        """
        Génère une réponse de recommandation avec Gemini
        
        Args:
            user_message: Message de l'utilisateur
            user_history: Historique de conversation (optionnel)
        
        Returns:
            Dict avec 'response' et 'books' recommandés
        """
        try:
            # Chercher des livres correspondants
            books = cls.search_books_by_preference(user_message)
            books_info = cls.get_book_info_for_ai(books)
            
            # Construire le prompt pour Gemini
            prompt = f"""{cls.SYSTEM_PROMPT}

CONTEXTE - Livres disponibles:
{books_info}

Message de l'utilisateur: {user_message}

Réponds en:
1. Analysant la demande
2. Proposant les livres les plus pertinents
3. Expliquant pourquoi ces livres correspondent
4. Encourageant la lecture
"""
            
            # Appeler Gemini
            if not GEMINI_API_KEY:
                raise ValueError("Clé API Gemini non configurée")
            
            model = genai.GenerativeModel(cls.MODEL_NAME)
            response = model.generate_content(prompt)
            
            # Formater les livres
            formatted_books = []
            for book in books[:5]:
                try:
                    formatted_books.append({
                        'id': book.id,
                        'titre': book.titre,
                        'auteurs': [a.full_name for a in book.auteurs.all()],
                        'categorie': book.categorie.nom if book.categorie else 'Non catégorisé',
                        'note_moyenne': float(book.note_moyenne),
                        'image_couverture': book.image_couverture.url if book.image_couverture else None,
                    })
                except Exception as book_error:
                    print(f"Erreur en formatant le livre {book.id}: {str(book_error)}")
                    continue
            
            return {
                'response': response.text,
                'books': formatted_books,
                'success': True
            }
        
        except Exception as e:
            import traceback
            print(f"Erreur dans generate_recommendation: {str(e)}")
            traceback.print_exc()
            return {
                'response': f"Désolé, une erreur s'est produite: {str(e)[:200]}",
                'books': [],
                'success': False
            }
    
    @classmethod
    def is_book_related_question(cls, message: str) -> bool:
        """
        Vérifie si la question est liée à l'INFORMATIQUE et la PROGRAMMATION
        
        Args:
            message: Message de l'utilisateur
        
        Returns:
            True si c'est une question sur l'informatique
        """
        cs_keywords = [
            # Langages de programmation
            'python', 'java', 'javascript', 'c++', 'c#', 'php', 'ruby', 'go', 'rust',
            'kotlin', 'swift', 'typescript', 'perl', 'scala', 'r', 'matlab',
            
            # Concepts informatiques
            'algorithme', 'structure de données', 'boucle', 'fonction', 'classe',
            'objet', 'héritage', 'polymorphisme', 'encapsulation', 'interface',
            'abstraction', 'récursion', 'pointeur', 'mémoire', 'pile', 'file',
            'arbre', 'graphe', 'hash', 'trie', 'heap', 'stack', 'queue',
            
            # Bases de données
            'sql', 'base de données', 'mongodb', 'postgresql', 'mysql', 'oracle',
            'nosql', 'requête', 'table', 'schéma', 'index', 'transaction',
            'normalisation', 'join', 'trigger', 'procédure stockée',
            
            # Développement web
            'html', 'css', 'react', 'vue', 'angular', 'node', 'express', 'django',
            'flask', 'spring', 'laravel', 'frontend', 'backend', 'api', 'rest',
            'graphql', 'websocket', 'http', 'https', 'cors', 'ajax',
            
            # Développement mobile
            'android', 'ios', 'flutter', 'react native', 'xamarin', 'app',
            'application mobile', 'kotlin', 'swift', 'objective-c',
            
            # DevOps et Cloud
            'docker', 'kubernetes', 'aws', 'azure', 'gcp', 'cloud', 'devops',
            'ci/cd', 'jenkins', 'gitlab', 'github', 'terraform', 'ansible',
            'deployment', 'infrastructure',
            
            # IA et Machine Learning
            'machine learning', 'deep learning', 'neural network', 'tensorflow',
            'pytorch', 'sklearn', 'nlp', 'computer vision', 'ia', 'intelligence artificielle',
            'modèle', 'entraînement', 'données', 'dataset', 'classification',
            'regression', 'clustering', 'réseau de neurones',
            
            # Cybersécurité
            'cybersécurité', 'sécurité', 'encryption', 'chiffrement', 'authentification',
            'autorisation', 'ssl', 'tls', 'firewall', 'vpn', 'penetration testing',
            'hacking', 'malware', 'virus', 'cryptographie',
            
            # Systèmes et Réseaux
            'système d\'exploitation', 'linux', 'windows', 'macos', 'unix',
            'processus', 'thread', 'synchronisation', 'réseau', 'tcp', 'udp',
            'ip', 'dns', 'protocole', 'socket', 'port', 'bandwidth',
            
            # Outils et Frameworks
            'git', 'github', 'gitlab', 'bitbucket', 'npm', 'pip', 'maven',
            'gradle', 'webpack', 'babel', 'eslint', 'prettier', 'docker',
            'vscode', 'intellij', 'eclipse', 'xcode', 'android studio',
            
            # Concepts généraux
            'code', 'programmer', 'développement', 'développeur', 'coding',
            'debug', 'débogage', 'test', 'testing', 'unittest', 'intégration',
            'refactoring', 'design pattern', 'architecture', 'scalabilité',
            'performance', 'optimisation', 'compilation', 'interprétation',
            'variable', 'constante', 'paramètre', 'retour', 'exception',
            'erreur', 'bug', 'feature', 'release', 'version', 'documentation',
            'commentaire', 'convention', 'style', 'lint', 'formatter',
            
            # Ressources pédagogiques
            'cours', 'tutoriel', 'exercice', 'projet', 'tp', 'td', 'exam',
            'examen', 'sujet', 'correction', 'solution', 'ressource',
            'livre', 'documentation', 'guide', 'manuel', 'référence'
        ]
        
        message_lower = message.lower()
        return any(keyword in message_lower for keyword in cs_keywords)
