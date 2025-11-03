from django.core.management.base import BaseCommand
from lecteur.concept_generator import ConceptWeeklyGenerator


class Command(BaseCommand):
    help = 'Génère automatiquement le Concept de la Semaine avec l\'IA Gemini'

    def add_arguments(self, parser):
        parser.add_argument(
            '--topic',
            type=str,
            help='Sujet optionnel pour le concept (ex: "Python", "Algorithmes")',
        )

    def handle(self, *args, **options):
        topic = options.get('topic')
        
        self.stdout.write(self.style.SUCCESS('🤖 Génération du concept de la semaine...'))
        
        concept = ConceptWeeklyGenerator.generate_concept(topic=topic)
        
        if concept:
            self.stdout.write(
                self.style.SUCCESS(f'✅ Concept généré avec succès!')
            )
            self.stdout.write(f'   Titre: {concept.titre}')
            self.stdout.write(f'   Questions: {concept.questions.count()}')
            self.stdout.write(f'   Semaine: {concept.semaine_debut} à {concept.semaine_fin}')
        else:
            self.stdout.write(
                self.style.ERROR('❌ Erreur lors de la génération du concept')
            )
