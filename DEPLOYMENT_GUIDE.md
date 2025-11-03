# 🚀 Guide de Déploiement sur PythonAnywhere

## 📋 Prérequis

- Compte PythonAnywhere (gratuit ou payant)
- Git installé localement
- Accès à la console PythonAnywhere

---

## 1️⃣ Préparation du projet

### Étape 1: Créer un fichier `.env` pour la production

```bash
# .env (à créer sur PythonAnywhere)
DEBUG=False
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=yourusername.pythonanywhere.com
EMAIL_HOST_PASSWORD=your-email-password
GEMINI_API_KEY=your-gemini-api-key
DATABASE_URL=your-database-url
```

### Étape 2: Vérifier les dépendances

Le fichier `requirements.txt` contient:
- Django==5.2.1
- python-dotenv==1.0.0
- Pillow==10.1.0
- google-generativeai==0.3.0
- python-docx==1.2.0

---

## 2️⃣ Déploiement sur PythonAnywhere

### Étape 1: Créer un compte et une application web

1. Aller sur [pythonanywhere.com](https://www.pythonanywhere.com)
2. Créer un compte gratuit
3. Aller dans "Web" → "Add a new web app"
4. Choisir "Manual configuration"
5. Sélectionner Python 3.10+

### Étape 2: Cloner le projet

Dans la console PythonAnywhere:

```bash
cd /home/yourusername
git clone https://github.com/yourusername/bibliothque.git
cd bibliothque
```

### Étape 3: Créer un environnement virtuel

```bash
mkvirtualenv --python=/usr/bin/python3.10 bibliothque
workon bibliothque
pip install -r requirements.txt
```

### Étape 4: Configurer les fichiers statiques

1. Aller dans "Web" → Votre application
2. Configurer les dossiers statiques:
   - URL: `/static/`
   - Directory: `/home/yourusername/bibliothque/static/`
   - URL: `/media/`
   - Directory: `/home/yourusername/bibliothque/media/`

### Étape 5: Créer les dossiers statiques

```bash
python manage.py collectstatic --noinput
```

### Étape 6: Configurer le fichier WSGI

Éditer `/var/www/yourusername_pythonanywhere_com_wsgi.py`:

```python
import os
import sys
from pathlib import Path

path = '/home/yourusername/bibliothque'
if path not in sys.path:
    sys.path.append(path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'bibliothque.settings'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

### Étape 7: Configurer la base de données

```bash
python manage.py migrate
python manage.py createsuperuser
```

### Étape 8: Redémarrer l'application web

1. Aller dans "Web"
2. Cliquer sur "Reload" pour votre application

---

## 3️⃣ Configuration de Django pour la production

### Modifier `settings.py`

```python
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# Production settings
DEBUG = os.getenv('DEBUG', 'False') == 'True'
SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key')
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'localhost').split(',')

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Static files
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'static'

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Security
SECURE_SSL_REDIRECT = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_SECURITY_POLICY = {
    'default-src': ("'self'",),
}

# Email configuration
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')

# Gemini API
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
```

---

## 4️⃣ Variables d'environnement

### Créer `.env` sur PythonAnywhere

```bash
# Sécurité
DEBUG=False
SECRET_KEY=django-insecure-your-very-long-secret-key-here
ALLOWED_HOSTS=yourusername.pythonanywhere.com,www.yourusername.pythonanywhere.com

# Email
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# API Gemini
GEMINI_API_KEY=your-gemini-api-key-here

# Database (optionnel pour PostgreSQL)
DATABASE_URL=postgresql://user:password@localhost/dbname
```

---

## 5️⃣ Vérification du déploiement

### Checklist

- ✅ `requirements.txt` créé
- ✅ `.env` configuré avec les bonnes variables
- ✅ `settings.py` modifié pour la production
- ✅ Dossiers statiques configurés
- ✅ Base de données migrée
- ✅ Superutilisateur créé
- ✅ Application web reloadée

### Tester l'application

1. Aller sur `https://yourusername.pythonanywhere.com`
2. Vérifier que la page d'accueil s'affiche
3. Tester la connexion
4. Vérifier les fichiers statiques (CSS, images)

---

## 6️⃣ Dépannage courant

### Erreur 500 - Internal Server Error

**Solution**:
```bash
# Vérifier les logs
tail -f /var/log/yourusername.pythonanywhere.com.error.log

# Vérifier les migrations
python manage.py migrate

# Vérifier les permissions
chmod -R 755 /home/yourusername/bibliothque
```

### Fichiers statiques non chargés

**Solution**:
```bash
# Recréer les fichiers statiques
python manage.py collectstatic --noinput

# Vérifier les permissions
chmod -R 755 /home/yourusername/bibliothque/static
```

### Email non envoyé

**Solution**:
- Vérifier `EMAIL_HOST_PASSWORD` dans `.env`
- Utiliser un mot de passe d'application Gmail (pas le mot de passe principal)
- Vérifier que le compte Gmail accepte les connexions moins sécurisées

### API Gemini ne fonctionne pas

**Solution**:
- Vérifier `GEMINI_API_KEY` dans `.env`
- Vérifier que la clé API est valide
- Vérifier la connexion Internet

---

## 7️⃣ Maintenance

### Mises à jour

```bash
# Mettre à jour les dépendances
pip install -r requirements.txt --upgrade

# Appliquer les migrations
python manage.py migrate

# Reloader l'application
# (depuis l'interface PythonAnywhere)
```

### Sauvegardes

```bash
# Sauvegarder la base de données
cp db.sqlite3 db.sqlite3.backup

# Sauvegarder les fichiers média
tar -czf media_backup.tar.gz media/
```

### Logs

```bash
# Erreurs
tail -f /var/log/yourusername.pythonanywhere.com.error.log

# Accès
tail -f /var/log/yourusername.pythonanywhere.com.access.log
```

---

## 8️⃣ Optimisations pour la production

### Caching

```python
# settings.py
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'unique-snowflake',
    }
}
```

### Compression

```python
# settings.py
MIDDLEWARE = [
    'django.middleware.gzip.GZipMiddleware',
    # ... autres middleware
]
```

### Base de données PostgreSQL (optionnel)

```bash
# Installer le driver
pip install psycopg2-binary

# Configurer dans settings.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'yourusername$dbname',
        'USER': 'yourusername',
        'PASSWORD': 'your-password',
        'HOST': 'yourusername.postgres.pythonanywhere-services.com',
        'PORT': '5432',
    }
}
```

---

## 📞 Support

- **Documentation Django**: https://docs.djangoproject.com/
- **Documentation PythonAnywhere**: https://help.pythonanywhere.com/
- **Forum PythonAnywhere**: https://www.pythonanywhere.com/forums/

---

**Dernière mise à jour**: 03 Novembre 2025
**Version**: 1.0
