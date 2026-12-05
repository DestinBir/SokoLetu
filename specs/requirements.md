# SokoLetu: Product Requirements Document (PRD)

## Vision Produit

SokoLetu est une plateforme de commerce local inspirée des grandes marketplaces B2B/B2C modernes, adaptée au contexte africain.

Le système agit comme intermédiaire total entre clients et vendeurs afin de :

* réduire les fraudes,
* centraliser la logistique,
* contrôler les prix,
* améliorer la confiance,
* standardiser les échanges commerciaux.

Le vendeur et le client ne communiquent jamais directement.

---

# Objectifs Stratégiques

## Objectif Principal

Créer une infrastructure e-commerce locale scalable capable de :

* centraliser les catalogues de boutiques,
* gérer les négociations de prix,
* contrôler les commandes,
* orchestrer les livraisons,
* sécuriser les transactions.

---

# Nouveau Modèle Métier

## Ancien modèle

Client ↔ Vendeur direct.

## Nouveau modèle

Client → Plateforme SokoLetu → Vendeur.

Toutes les interactions transitent par la plateforme.

---

# Fonctionnalités Principales

## 1. Catalogue Public

### Fonctionnalités

* recherche de produits,
* filtres avancés,
* tri dynamique,
* recommandations,
* système de promotions.

### Filtres

* catégorie,
* ville,
* disponibilité,
* gamme de prix,
* boutique,
* popularité,
* promotions actives.

---

# 2. Système de Négociation Encadrée

Le client définit :

* prix minimum acceptable,
* prix maximum acceptable.

Le système calcule automatiquement :

* marge plateforme,
* frais logistiques,
* commissions,
* rentabilité minimale.

Le vendeur reçoit uniquement :

* une proposition validée par le système.

---

# 3. Pricing Engine

Le moteur de prix doit être configurable depuis le dashboard.

## Paramètres administrables

* pourcentage plateforme,
* coût livraison,
* marge minimale,
* taux de réduction,
* commissions,
* taxes éventuelles.

---

# 4. Système de Réduction

## Types de réductions

* promotions globales,
* réduction boutique,
* réduction catégorie,
* réduction événementielle,
* coupons.

## Paramètres

* date début,
* date fin,
* nombre maximal d’utilisations,
* seuil minimum de commande,
* cumul autorisé ou non.

---

# 5. Gestion des Commandes

## Etats de commande

* pending
* validated
* preparing
* shipping
* delivered
* completed
* cancelled
* refunded

Les statuts de commande sont geres par l'administration ; la confirmation
vendeur ne fait pas partie du flux actuel.

---

# 6. Validation Double Livraison

La livraison est confirmée uniquement si :

* le livreur valide,
* ET le client valide.

Sans double validation :

* la commande reste en attente.

---

# 7. Paiement

## Modes supportés

* cash à la livraison,
* Mobile money à la livraison.

## Important

Les paiements électroniques sont réalisés hors système dans la première version.

Le système ne gère que :

* preuves,
* statuts,
* validations.

---

# 8. Système de Messagerie

## Nouvelle logique

Messagerie uniquement entre :

* client ↔ système/logistique/support.

Aucune discussion directe avec le vendeur.

---

# 9. Dashboard Administration Centrale

## Modules

* gestion produits,
* validation produits,
* pricing engine,
* gestion boutiques,
* promotions,
* gestion livreurs,
* analytics,
* logs,
* support.

---

# 10. Dashboard Boutique

Le vendeur peut :

* publier produits,
* gérer stock,
* suivre commandes,
* voir statistiques,
* recevoir validations.

Le vendeur ne voit jamais :

* coordonnées client,
* paiements client,
* contacts directs.

---

# Design System

## Référence UX

Interface inspirée de :

* Alibaba,
* Temu,
* Amazon Marketplace,
* Jumia.

## Principes UX

* navigation dense mais claire,
* cartes produit compactes,
* sidebar de filtres,
* recherche omniprésente,
* mobile first,
* performance prioritaire.

---

# Contraintes Techniques

## Backend

* Django 5.x
* Django ORM
* Services modulaires
* Architecture domain-driven

## Frontend

* Tailwind CSS
* Alpine.js ou HTMX
* Composants réutilisables

## Base de données

* SQLite dev
* MySQL production

---

# Roadmap

## V1

* catalogue,
* commandes,
* négociation,
* pricing,
* dashboard,
* livraison.

## V2

* moteur IA de recommandation,
* prédiction prix,
* optimisation logistique,
* scoring vendeur.

## V3

* wallet interne,
* paiement intégré,
* API publique,
* multi-pays.

---
