from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordResetForm, SetPasswordForm
from .models import CustomUser

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, label='Adresse email')
    class Meta:
        model = CustomUser
        fields = ("email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop('username', None)

class CustomAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(label="Adresse email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Adresse email'

class CustomPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(label="Adresse email", max_length=254)

class CustomSetPasswordForm(SetPasswordForm):
    pass

class CodeLecteurActivationForm(forms.Form):
    code_lecteur = forms.CharField(label="Code lecteur", max_length=10, widget=forms.TextInput(attrs={'class': 'form-control'}))
    telephone = forms.CharField(label="Numéro de téléphone", max_length=20, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(label="Adresse email", widget=forms.EmailInput(attrs={'class': 'form-control'}))
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    password2 = forms.CharField(label="Confirmation du mot de passe", widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        if password1 and password2 and password1 != password2:
            self.add_error('password2', "Les mots de passe ne correspondent pas.")
            
        return cleaned_data

class CustomUserProfileForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ("nom", "prenom", "telephone", "date_de_naissance", "ville", "pays", "user_type")
        widgets = {
            'user_type': forms.HiddenInput(),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'prenom': forms.TextInput(attrs={'class': 'form-control'}),
            'date_de_naissance': forms.DateInput(attrs={'type': 'date'}),
            'ville': forms.TextInput(attrs={'class': 'form-control'}),
            'pays': forms.TextInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['user_type'].initial = 'Lecteur'

class AdherentCreationForm(forms.ModelForm):
    """Formulaire pour l'ajout d'un adhérent (lecteur) par le bibliothécaire.
    Ce formulaire ne demande pas d'email ni de mot de passe.
    """
    class Meta:
        model = CustomUser
        fields = ("nom", "prenom", "telephone", "date_de_naissance", "ville", "pays")
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'prenom': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'date_de_naissance': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'ville': forms.TextInput(attrs={'class': 'form-control'}),
            'pays': forms.TextInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['nom'].required = True
        self.fields['prenom'].required = True
        self.fields['telephone'].required = True
