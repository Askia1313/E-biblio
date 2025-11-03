#!/bin/bash

# Script de déploiement pour PythonAnywhere
# Usage: bash deploy.sh

echo "🚀 Déploiement du projet E-Biblio sur PythonAnywhere"
echo "=================================================="

# Couleurs
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Fonction pour afficher les messages
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_info() {
    echo -e "${YELLOW}ℹ${NC} $1"
}

# Étape 1: Vérifier les dépendances
print_info "Étape 1: Vérification des dépendances..."
if ! command -v python3 &> /dev/null; then
    print_error "Python3 n'est pas installé"
    exit 1
fi
print_status "Python3 trouvé"

if ! command -v git &> /dev/null; then
    print_error "Git n'est pas installé"
    exit 1
fi
print_status "Git trouvé"

# Étape 2: Créer l'environnement virtuel
print_info "Étape 2: Création de l'environnement virtuel..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    print_status "Environnement virtuel créé"
else
    print_status "Environnement virtuel existe déjà"
fi

# Étape 3: Activer l'environnement virtuel
print_info "Étape 3: Activation de l'environnement virtuel..."
source venv/bin/activate
print_status "Environnement virtuel activé"

# Étape 4: Installer les dépendances
print_info "Étape 4: Installation des dépendances..."
pip install -r requirements.txt --quiet
print_status "Dépendances installées"

# Étape 5: Créer le fichier .env
print_info "Étape 5: Vérification du fichier .env..."
if [ ! -f ".env" ]; then
    print_error ".env n'existe pas"
    print_info "Créez le fichier .env en copiant .env.example"
    cp .env.example .env
    print_status ".env créé à partir de .env.example"
    print_error "Veuillez éditer .env avec vos paramètres"
    exit 1
fi
print_status ".env trouvé"

# Étape 6: Migrations de base de données
print_info "Étape 6: Exécution des migrations..."
python manage.py migrate --noinput
print_status "Migrations exécutées"

# Étape 7: Collecte des fichiers statiques
print_info "Étape 7: Collecte des fichiers statiques..."
python manage.py collectstatic --noinput --clear
print_status "Fichiers statiques collectés"

# Étape 8: Vérification du déploiement
print_info "Étape 8: Vérification du déploiement..."
python manage.py check --deploy
if [ $? -eq 0 ]; then
    print_status "Vérification du déploiement réussie"
else
    print_error "Vérification du déploiement échouée"
    exit 1
fi

echo ""
echo "=================================================="
echo -e "${GREEN}✓ Déploiement préparé avec succès!${NC}"
echo "=================================================="
echo ""
echo "Prochaines étapes:"
echo "1. Pousser le code sur GitHub:"
echo "   git add ."
echo "   git commit -m 'Préparation pour déploiement PythonAnywhere'"
echo "   git push origin main"
echo ""
echo "2. Sur PythonAnywhere:"
echo "   - Cloner le repository"
echo "   - Créer un environnement virtuel"
echo "   - Installer les dépendances"
echo "   - Configurer les fichiers statiques"
echo "   - Configurer le fichier WSGI"
echo "   - Redémarrer l'application web"
echo ""
echo "Pour plus de détails, consultez DEPLOYMENT_GUIDE.md"
