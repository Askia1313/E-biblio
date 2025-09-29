from django.contrib import admin
from .models import Bibliotheque, ExemplaireLivre

# Register your models here.

@admin.register(Bibliotheque)
class BibliothequeAdmin(admin.ModelAdmin):
    list_display = ('nom', 'code', 'adresse', 'telephone', 'email', 'est_active')
    list_filter = ('est_active',)
    search_fields = ('nom', 'code', 'adresse', 'email')
    ordering = ('nom',)

@admin.register(ExemplaireLivre)
class ExemplaireLivreAdmin(admin.ModelAdmin):
    list_display = ('code_exemplaire', 'livre', 'bibliotheque', 'status', 'etat')
    list_filter = ('status', 'bibliotheque', 'etat')
    search_fields = ('code_exemplaire', 'livre__titre', 'notes')
    raw_id_fields = ('livre',)
