from django.contrib.auth.backends import ModelBackend
from .models import CustomUser

class EmailBackend(ModelBackend):
    """
    Authentifie en utilisant l'email à la place du username.
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        # username = email ici
        if username is None:
            username = kwargs.get('email')
        try:
            user = CustomUser.objects.get(email=username)
        except CustomUser.DoesNotExist:
            return None
        if user.check_password(password):
            return user
        return None

    def get_user(self, user_id):
        try:
            return CustomUser.objects.get(pk=user_id)
        except CustomUser.DoesNotExist:
            return None
