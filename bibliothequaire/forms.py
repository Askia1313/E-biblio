from django import forms
from authentification.models import Livre, Author, Publisher, Category, Language, CustomUser, Emprunt, Reservation, BookCollection
from bibliothequaire.models import ExemplaireLivre
from django.core.exceptions import ValidationError
from datetime import datetime, timedelta

class LivreForm(forms.ModelForm):
    class Meta:
        model = Livre
        fields = [
            'titre', 'sous_titre', 'isbn', 'isbn13', 'auteurs', 
            'categorie', 'editeur', 'language', 'description', 
            'resume', 'nombre_de_pages', 'date_publication', 
            'edition', 'quantite', 'image_couverture', 
            'resume_gratuit', 'prix_version_physique'
        ]
        widgets = {
            'titre': forms.TextInput(attrs={'class': 'form-control'}),
            'sous_titre': forms.TextInput(attrs={'class': 'form-control'}),
            'isbn': forms.TextInput(attrs={'class': 'form-control'}),
            'isbn13': forms.TextInput(attrs={'class': 'form-control'}),
            'auteurs': forms.SelectMultiple(attrs={'class': 'form-control select2'}),
            'categorie': forms.Select(attrs={'class': 'form-control select2'}),
            'editeur': forms.Select(attrs={'class': 'form-control select2'}),
            'language': forms.Select(attrs={'class': 'form-control select2'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'resume': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'nombre_de_pages': forms.NumberInput(attrs={'class': 'form-control'}),
            'date_publication': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'edition': forms.TextInput(attrs={'class': 'form-control'}),
            'quantite': forms.NumberInput(attrs={'class': 'form-control'}),
            'prix_version_physique': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

class AuthorForm(forms.ModelForm):
    class Meta:
        model = Author
        fields = [
            'first_name', 'last_name', 'birth_date', 'death_date',
            'nationality', 'biography', 'photo', 'website'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'birth_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'death_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'nationality': forms.TextInput(attrs={'class': 'form-control'}),
            'biography': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'website': forms.URLInput(attrs={'class': 'form-control'}),
        }

class PublisherForm(forms.ModelForm):
    class Meta:
        model = Publisher
        fields = [
            'name', 'website', 'email', 'phone', 'address', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'website': forms.URLInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = [
            'nom', 'description', 'parent', 'is_active'
        ]
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'parent': forms.Select(attrs={'class': 'form-control select2'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class EmpruntForm(forms.ModelForm):
    user = forms.ModelChoiceField(
        queryset=CustomUser.objects.filter(user_type='Lecteur'),
        label='Adhérent',
        widget=forms.Select(attrs={'class': 'form-control select2'})
    )
    exemplaire = forms.ModelChoiceField(
        queryset=ExemplaireLivre.objects.filter(status='disponible'),
        label='Exemplaire',
        widget=forms.Select(attrs={'class': 'form-control select2'})
    )
    
    # Nouveau champ pour la durée d'emprunt en jours
    duree_jours = forms.IntegerField(
        label='Durée d\'emprunt (jours)',
        min_value=1,
        max_value=365,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'id': 'duree_jours'})
    )
    
    class Meta:
        model = Emprunt
        fields = ['user', 'exemplaire', 'duree_jours', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Récupérer la durée d'emprunt par défaut depuis les paramètres de la bibliothèque
        from authentification.models import LibrarySettings
        try:
            settings = LibrarySettings.objects.first()
            default_days = settings.default_loan_period_days if settings else 14
        except:
            default_days = 14
            
        # Définir la durée d'emprunt par défaut
        if not self.initial.get('duree_jours'):
            self.initial['duree_jours'] = default_days

class RetourEmpruntForm(forms.Form):
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        label='Notes sur le retour'
    )
    etat = forms.ChoiceField(
        choices=[
            ('bon', 'Bon état'),
            ('abime', 'Abîmé'),
            ('perdu', 'Perdu')
        ],
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='État de l\'exemplaire'
    )

class ProlongationEmpruntForm(forms.Form):
    jours_prolongation = forms.IntegerField(
        required=True,
        min_value=1,
        max_value=90,
        initial=14,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '90'}),
        label='Nombre de jours de prolongation'
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        label='Notes sur la prolongation'
    )

class ReservationForm(forms.ModelForm):
    user = forms.ModelChoiceField(
        queryset=CustomUser.objects.filter(user_type='Lecteur'),
        label='Adhérent',
        widget=forms.Select(attrs={'class': 'form-control select2'})
    )
    # On garde book pour la réservation car on réserve un livre, pas un exemplaire spécifique
    book = forms.ModelChoiceField(
        queryset=Livre.objects.all(),
        label='Livre',
        widget=forms.Select(attrs={'class': 'form-control select2'})
    )
    
    class Meta:
        model = Reservation
        fields = ['user', 'book', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class BookCollectionForm(forms.ModelForm):
    """Formulaire pour créer/modifier une collection"""
    books = forms.ModelMultipleChoiceField(
        queryset=Livre.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        label='Sélectionner les livres',
        required=False
    )
    
    class Meta:
        model = BookCollection
        fields = ['name', 'description', 'books', 'cover_image', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nom de la collection'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Description'}),
            'cover_image': forms.FileInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
