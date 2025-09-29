from django import template
from datetime import datetime, timedelta

register = template.Library()

@register.filter(name='add_days')
def add_days(value, days):
    """
    Ajoute un nombre spécifié de jours à une date.
    Exemple d'utilisation: {{ date|add_days:14 }}
    """
    if isinstance(value, datetime):
        date_obj = value
    else:
        try:
            # Si c'est une chaîne, essayer de la convertir en date
            date_obj = datetime.strptime(str(value), '%d/%m/%Y')
        except ValueError:
            return value  # Retourner la valeur inchangée en cas d'erreur
    
    # Ajouter les jours
    new_date = date_obj + timedelta(days=int(days))
    
    # Retourner au format d/m/Y
    return new_date.strftime('%d/%m/%Y')
