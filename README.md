# 📚 Système de Gestion de Bibliothèque - Documentation Complète

## 🔐 IDENTIFIANTS DE TEST

### 👨‍💼 Compte Bibliothécaire
- **Email**: testdjango2000@gmail.com
- **Mot de passe**: Askiakonate-13
- **URL**: `/bibliothequaire/acceuil_bibliotequaire/`

### 📖 Compte Lecteur
- **Email**: Konateaskia1@gmail.com
- **Mot de passe**: Mounir-13
- **URL**: `/lecteur/`

---

## 🤖 CHATBOT IA - RECOMMANDATIONS INTELLIGENTES

### Qu'est-ce que c'est?

Notre système d'IA utilise **Google Gemini API** pour recommander des livres intelligemment. Le chatbot reste spécialisé en recommandations de livres et cherche automatiquement dans la base de données.

### Fonctionnalités principales

- ✅ **Recommandations intelligentes**: Décrivez le livre que vous cherchez, l'IA trouve les meilleurs résultats
- ✅ **Recherche automatique**: L'IA cherche dans le catalogue par titre, auteur, catégorie
- ✅ **Affichage en grille**: Les livres recommandés s'affichent avec couverture, auteur, note moyenne
- ✅ **Temps réel**: Interface Discord-like avec messages animés
- ✅ **concept du jour**: genere automatiquement un concept du jour et des questions afin de pousser les lestceur a la recherceche

### Comment l'utiliser?

1. Aller à `/lecteur/chatbot/`
2. Décrire le livre que vous cherchez (ex: "Je cherche un livre d'amour et d'aventure")
3. L'IA recommande des livres de la bibliothèque
4. Cliquer sur un livre pour voir les détails
5. 

### Exemple d'utilisation

```
Vous: "Je cherche un thriller psychologique"
IA: "Voici 5 livres parfaits pour vous! 📚"
[Affiche les livres en grille cliquable]
```

### Sécurité

- ✅ Authentification requise (lecteurs uniquement)
- ✅ Vérification que les questions concernent les livres
- ✅ Gestion d'erreurs complète
- ✅ Clé API sécurisée en variables d'environnement

---

## 📋 Table des matières

1. [Système d'authentification](#1-système-dauthentification)
2. [Interface Bibliothécaire](#2-interface-bibliothécaire)
3. [Interface Lecteur](#3-interface-lecteur)
4. [Gestion du catalogue](#4-gestion-du-catalogue)
5. [Gestion des emprunts](#5-gestion-des-emprunts)
6. [Gestion des réservations](#6-gestion-des-réservations)
7. [Gamification et classement](#7-gamification-et-classement)
8. [Chat et communauté](#8-chat-et-communauté)
9. [Dépannage et support](#9-dépannage-et-support)

---

# 1️⃣ SYSTÈME D'AUTHENTIFICATION

## Vue d'ensemble

Le système d'authentification gère deux types d'utilisateurs:
- **Bibliothécaire**: Gère le catalogue, les emprunts, les adhérents
- **Lecteur**: Consulte le catalogue, emprunte des livres, participe à la gamification

## Types d'authentification

### A. Inscription Simple (Lecteur)

**Description**: Permet à un utilisateur de créer un compte lecteur sans code d'accès.

**Processus**:
1. Cliquer sur "S'inscrire" depuis la page d'accueil
2. Remplir le formulaire (Email, Mot de passe, Confirmation, Prénom, Nom)
3. Recevoir un email de vérification
4. Cliquer sur le lien de vérification
5. Accès immédiat à l'espace lecteur

**Avantages**:
- ✅ Rapide et simple
- ✅ Accessible à tous
- ✅ Pas de restriction d'accès

### B. Inscription avec Code Lecteur

**Description**: Permet aux bibliothécaires de créer des comptes lecteur avec un code d'accès spécifique.

**Processus**:
1. Bibliothécaire génère un code lecteur unique
2. Lecteur reçoit le code
3. Cliquer sur "Connexion avec code lecteur"
4. Entrer Email, Code lecteur, Mot de passe
5. Système valide le code
6. Compte créé avec accès immédiat

**Avantages**:
- ✅ Contrôle d'accès par la bibliothèque
- ✅ Traçabilité des utilisateurs
- ✅ Codes uniques et non réutilisables
- ✅ Gestion centralisée

### C. Connexion Standard

**Description**: Connexion classique avec email et mot de passe.

**Processus**:
1. Accéder à la page de connexion
2. Entrer email et mot de passe
3. Système valide les identifiants
4. Redirection automatique:
   - Bibliothécaire → Dashboard Bibliothécaire
   - Lecteur → Espace Lecteur

## Rôles et permissions

### Bibliothécaire

**Permissions**:
- ✅ Accès au dashboard
- ✅ Gestion du catalogue (CRUD)
- ✅ Gestion des adhérents
- ✅ Gestion des emprunts
- ✅ Gestion des réservations
- ✅ Génération de codes lecteur
- ✅ Statistiques et rapports

**Restrictions**:
- ❌ Pas d'accès à l'espace lecteur
- ❌ Pas de participation à la gamification

### Lecteur

**Permissions**:
- ✅ Consultation du catalogue
- ✅ Réservation de livres
- ✅ Consultation des emprunts
- ✅ Participation à la gamification
- ✅ Accès au chat
- ✅ Notation et commentaires
- ✅ Accès au profil
- ✅ Accès à l'IA

**Restrictions**:
- ❌ Pas d'accès au dashboard bibliothécaire
- ❌ Pas de gestion du catalogue
- ❌ Pas de gestion des adhérents

## Sécurité

### Mesures implémentées

1. **Hachage des mots de passe**: PBKDF2
2. **Vérification d'email**: Lien d'activation unique
3. **Codes lecteur**: Uniques et non réutilisables
4. **Sessions sécurisées**: Cookies sécurisés, timeout
5. **Permissions basées sur les rôles**: Décorateurs `@bibliothecaire_required` et `@lecteur_required`

---

# 2️⃣ INTERFACE BIBLIOTHÉCAIRE

## Navigation principale

### 🏠 Dashboard
- **URL**: `/bibliothequaire/acceuil_bibliotequaire/`
- **Fonction**: Aperçu global de la bibliothèque
- **Contenu**: Statistiques, activité récente, emprunts en retard

### 📖 Catalogue
- **URL**: `/bibliothequaire/catalogue/`
- **Fonction**: Gestion complète du catalogue
- **Fonctionnalités**: Ajouter, modifier, supprimer livres et exemplaires

### 👥 Adhérents
- **URL**: `/bibliothequaire/adherents/`
- **Fonction**: Gestion des adhérents/lecteurs
- **Fonctionnalités**: CRUD adhérents, génération de cartes PDF

### 🔄 Emprunts
- **URL**: `/bibliothequaire/emprunts/liste/`
- **Fonction**: Gestion des emprunts
- **Fonctionnalités**: Créer, retourner, prolonger emprunts

### 📅 Réservations
- **URL**: `/bibliothequaire/reservations/`
- **Fonction**: Gestion des réservations
- **Fonctionnalités**: Filtrer, mettre à jour statut, annuler

### 📚 Collections
- **URL**: `/bibliothequaire/collections/`
- **Fonction**: Gestion des collections thématiques
- **Fonctionnalités**: Créer, modifier, supprimer collections

### 📊 Statistiques
- **URL**: `/bibliothequaire/emprunts/stats/`
- **Fonction**: Affichage des statistiques
- **Contenu**: Graphiques, tendances, livres populaires

### 👤 Profil
- **URL**: `/bibliothequaire/profil/`
- **Fonction**: Gestion du profil utilisateur
- **Fonctionnalités**: Modifier mot de passe, voir informations

### 🚪 Déconnexion
- **URL**: `/bibliothequaire/logout/`
- **Fonction**: Déconnexion de l'utilisateur

## Gestion du catalogue

### Ajouter un livre
1. Aller dans Catalogue → Ajouter un livre
2. Remplir les informations (Titre, Auteur, ISBN, Catégorie, etc.)
3. Cliquer sur "Ajouter"
4. Ajouter des exemplaires physiques

### Ajouter des exemplaires
1. Depuis la page du livre, cliquer sur "Ajouter un exemplaire"
2. Remplir: Code exemplaire, État, Localisation
3. Cliquer sur "Ajouter"

### Modifier un livre
1. Aller dans Catalogue → Cliquer sur le livre
2. Cliquer sur "Modifier"
3. Mettre à jour les informations
4. Cliquer sur "Enregistrer"

### Supprimer un livre
1. Aller dans Catalogue → Cliquer sur le livre
2. Cliquer sur "Supprimer"
3. Confirmer la suppression

---

# 3️⃣ INTERFACE LECTEUR

## Navigation principale

### 🏠 Accueil
- **URL**: `/lecteur/`
- **Fonction**: Page d'accueil personnalisée
- **Contenu**: Livres recommandés, emprunts en cours, réservations

### 📖 Catalogue
- **URL**: `/lecteur/catalogue/`
- **Fonction**: Exploration du catalogue
- **Fonctionnalités**: Recherche, filtrage, tri, pagination

### 🔄 Mes emprunts
- **URL**: `/lecteur/emprunts/`
- **Fonction**: Gestion personnelle des emprunts
- **Fonctionnalités**: Voir emprunts, renouveler, retourner

### 📅 Mes réservations
- **URL**: `/lecteur/reservations/`
- **Fonction**: Gestion personnelle des réservations
- **Fonctionnalités**: Voir réservations, annuler

### ⭐ Mes avis
- **URL**: `/lecteur/avis/`
- **Fonction**: Gestion des notes et commentaires
- **Fonctionnalités**: Modifier, supprimer avis

### 🏆 Gamification
- **URL**: `/lecteur/gamification/`
- **Fonction**: Suivi des points et classement
- **Fonctionnalités**: Voir profil, classement global, badges

### 💬 Chat
- **URL**: `/lecteur/chat/`
- **Fonction**: Communauté et discussions
- **Fonctionnalités**: Envoyer messages, discussions thématiques

### 📚 Collections
- **URL**: `/lecteur/collections/`
- **Fonction**: Consultation des collections
- **Fonctionnalités**: Voir collections, livres organisés

### 👤 Mon profil
- **URL**: `/lecteur/profil/`
- **Fonction**: Gestion du profil utilisateur
- **Fonctionnalités**: Modifier profil, télécharger carte

### 🚪 Déconnexion
- **URL**: `/lecteur/logout/`
- **Fonction**: Déconnexion de l'utilisateur

---

# 4️⃣ GESTION DU CATALOGUE

## Ajouter un livre
1. Aller dans Catalogue → Ajouter un livre
2. Remplir les informations (Titre, Auteur, ISBN, Catégorie, etc.)
3. Cliquer sur "Ajouter"
4. Ajouter des exemplaires physiques

## Ajouter des exemplaires
1. Depuis la page du livre, cliquer sur "Ajouter un exemplaire"
2. Remplir: Code exemplaire, État, Localisation
3. Cliquer sur "Ajouter"

## Modifier un livre
1. Aller dans Catalogue → Cliquer sur le livre
2. Cliquer sur "Modifier"
3. Mettre à jour les informations
4. Cliquer sur "Enregistrer"

## Supprimer un livre
1. Aller dans Catalogue → Cliquer sur le livre
2. Cliquer sur "Supprimer"
3. Confirmer la suppression

---

# 5️⃣ GESTION DES EMPRUNTS

## Créer un emprunt (Bibliothécaire)
1. Aller dans Emprunts → Nouvel emprunt
2. Sélectionner: Adhérent, Livre (exemplaire), Date de retour
3. Cliquer sur "Créer"
4. L'emprunt est enregistré avec statut "En cours"

## Emprunter un livre (Lecteur)
1. Aller dans Catalogue
2. Trouver le livre souhaité
3. Cliquer sur "Emprunter"
4. Confirmer l'emprunt
5. Le livre apparaît dans "Mes emprunts"

## Enregistrer un retour
1. Aller dans Emprunts → Cliquer sur l'emprunt
2. Cliquer sur "Retour du livre"
3. Vérifier l'état du livre
4. Cliquer sur "Enregistrer le retour"
5. L'emprunt passe au statut "Retourné"

## Prolonger un emprunt
1. Aller dans Mes emprunts → Cliquer sur l'emprunt
2. Cliquer sur "Prolonger"
3. Sélectionner la nouvelle date de retour
4. Cliquer sur "Prolonger"
5. Maximum 2 prolongations par emprunt

## Statuts d'emprunt
- 🟢 **En cours (actif)**: Livre actuellement emprunté
- 🔴 **En retard (overdue)**: Date de retour dépassée
- ✅ **Retourné (returned)**: Livre retourné à la bibliothèque
- ❌ **Perdu (lost)**: Livre perdu ou non retourné

---

# 6️⃣ GESTION DES RÉSERVATIONS

## Réserver un livre (Lecteur)
1. Aller dans Catalogue
2. Trouver le livre souhaité
3. Si indisponible, cliquer sur "Réserver"
4. Confirmer la réservation
5. Recevoir une confirmation par email
6. La réservation apparaît dans "Mes réservations"

## Recevoir une notification
Quand un livre réservé devient disponible:
- Email de notification automatique
- Délai de retrait: 7 jours
- Après 7 jours, la réservation expire

## Annuler une réservation
1. Aller dans Mes réservations
2. Cliquer sur "Annuler"
3. Confirmer l'annulation
4. La réservation est supprimée

## Statuts de réservation
- ⏳ **En attente (pending)**: En attente d'un exemplaire disponible
- ✅ **Prête à retirer (ready)**: Exemplaire disponible pour retrait
- ✓ **Complétée (completed)**: Réservation complétée
- ✗ **Annulée (cancelled)**: Réservation annulée
- ⏱️ **Expirée (expired)**: Délai de retrait dépassé

---

# 7️⃣ GAMIFICATION ET CLASSEMENT

## Système de points

Les points sont gagnés pour:
- **Emprunter un livre**: +10 points
- **Retourner un livre à temps**: +5 points
- **Noter un livre**: +2 points
- **Commenter un livre**: +3 points
- **Participer au chat**: +1 point par message
- **Participer à un défi**: +50 points (si réussi)

## Niveaux
- **Niveau 1**: 0-100 points
- **Niveau 2**: 101-250 points
- **Niveau 3**: 251-500 points
- **Niveau 4**: 501-1000 points
- **Niveau 5**: 1001+ points

## Classement global
1. Aller dans Gamification → Classement global
2. Voir votre position et score
3. Voir les 100 meilleurs lecteurs
4. Voir les points à atteindre pour progresser

## Badges et récompenses

Les badges sont obtenus pour:
- **Lecteur assidu**: 50 emprunts
- **Critique avisé**: 20 commentaires
- **Collecteur**: 100 livres lus
- **Participatif**: 100 messages au chat
- **Parfait**: Aucun retard pendant 6 mois

---

# 8️⃣ CHAT ET COMMUNAUTÉ

## Accéder au chat
1. Aller dans Chat
2. Sélectionner une catégorie de discussion
3. Voir l'historique des messages
4. Envoyer un message

## Envoyer un message
1. Cliquer dans la zone de texte
2. Écrire votre message
3. Cliquer sur "Envoyer" ou appuyer sur Entrée
4. Le message s'affiche immédiatement

## Discussions disponibles
- **Chat général**: Discussions libres
- **Chat par collection**: Discussions sur une collection spécifique
- **Recommandations**: Partager des livres
- **Débats littéraires**: Discussions thématiques

## Règles de la communauté

**À faire**:
- Respecter les autres lecteurs
- Partager des recommandations
- Poser des questions

**À ne pas faire**:
- Pas d'insultes ou de harcèlement
- Pas de spam
- Pas de contenu inapproprié

---

# 9️⃣ DÉPANNAGE ET SUPPORT

## Problèmes courants

| Problème | Cause | Solution |
|----------|-------|----------|
| Livre non disponible | Tous les exemplaires empruntés | Réserver le livre |
| Renouvellement impossible | Trop de renouvellements | Retourner et réemprunter |
| Réservation expirée | 7 jours sans retrait | Créer une nouvelle réservation |
| Frais de retard | Retour en retard | Payer à la bibliothèque |
| Avis non publié | En attente de modération | Attendre la validation |
| Notification non reçue | Email mal configuré | Vérifier l'adresse email |
| Inscription impossible | Email déjà utilisé | Utiliser un autre email ou se connecter |
| Code lecteur invalide | Code inexistant ou expiré | Vérifier le code auprès de la bibliothèque |

## Assistance

**Contacter la bibliothèque**:
- **Email**: contact@bibliotheque.fr
- **Téléphone**: 01 23 45 67 89
- **Horaires**: Lun-Ven 9h-18h, Sam 9h-12h
- **Adresse**: 123 Rue de la Bibliothèque, 75000 Paris

## FAQ - Questions Fréquemment Posées

**Q: Combien de livres puis-je emprunter?**
A: Jusqu'à 5 livres simultanément

**Q: Quelle est la durée d'un emprunt?**
A: 14 jours (renouvelable 2 fois)

**Q: Quel est le coût d'un retard?**
A: 0,50€ par jour de retard

**Q: Combien de temps pour une réservation?**
A: 7 jours après notification

**Q: Comment gagner des points?**
A: En empruntant, notant, commentant et participant

**Q: Puis-je modifier mon profil?**
A: Oui, depuis "Mon profil"

**Q: Comment télécharger ma carte de lecteur?**
A: Depuis "Mon profil" → "Télécharger la carte (PDF)"

**Q: Que faire si j'oublie mon mot de passe?**
A: Cliquer sur "Mot de passe oublié" sur la page de connexion

---

## 📞 Support et Maintenance

### Tâches régulières

1. **Quotidien**
   - Vérifier les emprunts en retard
   - Envoyer les rappels

2. **Hebdomadaire**
   - Consulter les statistiques
   - Archiver les réservations complétées

3. **Mensuel**
   - Générer les rapports
   - Mettre à jour le catalogue
   - Analyser les tendances

---

**Dernière mise à jour**: 03 Novembre 2025
**Version**: 1.0
