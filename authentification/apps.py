from django.apps import AppConfig


class AuthentificationConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'authentification'
    
    def ready(self):
        # Import gamification models to register them with Django
        from . import gamification_models
