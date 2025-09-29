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
