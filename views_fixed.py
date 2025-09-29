@login_required
@bibliothecaire_required
def emprunt_return(request, pk):
    emprunt = get_object_or_404(Emprunt, pk=pk)
    
    # Vérification que l'emprunt est actif ou en retard
    if emprunt.status not in ['active', 'overdue']:
        messages.error(request, 'Cet emprunt ne peut pas être retourné car il n\'est pas actif.')
        return redirect('bibliothequaire:emprunt_detail', pk=emprunt.pk)
    
    if request.method == 'POST':
        form = RetourEmpruntForm(request.POST)
        if form.is_valid():
            # Évaluer l'état de retard AVANT de modifier le statut
            was_overdue = (emprunt.status == 'overdue')
            try:
                now_date = timezone.now().date()
                if hasattr(emprunt, 'due_date') and emprunt.due_date:
                    was_overdue = was_overdue or (now_date > emprunt.due_date)
            except Exception:
                # En cas d'anomalie de date, on conserve la valeur initiale
                pass

            # Renseigner les informations de retour
            emprunt.returned_date = timezone.now()
            emprunt.returned_to_staff = request.user

            # Calcul des frais de retard le cas échéant (avant changement de statut)
            if was_overdue:
                emprunt.late_fee = emprunt.calculate_late_fee()
            
            # Gestion de l'état du livre retourné
            etat = form.cleaned_data['etat']
            notes = form.cleaned_data['notes']
            
            if etat == 'perdu':
                emprunt.status = 'lost'
                # Mettre à jour le statut de l'exemplaire comme perdu
                emprunt.exemplaire.status = 'perdu'
                emprunt.exemplaire.save()
            else:
                # Mise à jour du statut de l'exemplaire
                emprunt.exemplaire.status = 'disponible'
                # Mise à jour de l'état de l'exemplaire si nécessaire
                if etat == 'abime':
                    emprunt.exemplaire.etat = 'Abîmé - Nécessite réparation'
                emprunt.exemplaire.save()

            # Ajout des notes si présentes
            if notes:
                emprunt.notes = notes

            # Si ce n'est pas un cas "perdu", passer l'emprunt en "returned"
            if etat != 'perdu':
                emprunt.status = 'returned'

            emprunt.save()
            
            messages.success(request, 'Retour enregistré avec succès!')
            return redirect('bibliothequaire:emprunt_detail', pk=emprunt.pk)
        else:
            messages.error(request, 'Erreur lors de l\'enregistrement du retour. Veuillez vérifier les données saisies.')
    else:
        form = RetourEmpruntForm()
    
    # Date et heure actuelles pour l'affichage
    current_date = timezone.now().date()
    current_time = timezone.now().time()
    
    context = {
        'emprunt': emprunt,
        'form': form,
        'current_date': current_date,
        'current_time': current_time
    }
    
    return render(request, 'emprunts/emprunt_return.html', context)
