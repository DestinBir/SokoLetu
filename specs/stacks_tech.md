# SokoLetu — Engineering Rules

# Objectif

Définir les règles techniques obligatoires pour maintenir la qualité et la scalabilité du projet.

---

# 1. Architecture

## Interdictions

❌ Business logic dans views Django
❌ Requêtes SQL dans templates
❌ Duplication de logique
❌ Variables globales métier
❌ Couplage direct entre apps

---

# 2. Structure de Code

Chaque app doit contenir :

```text
services/
selectors/
policies/
tests/
models/
views/
```

---

# 3. Naming

## Models

Singulier.

```python
Product
Order
Discount
```

## Services

Suffixe obligatoire :

```python
OrderService
PricingService
DiscountService
```

---

# 4. Views

Views ultra-minces.

Maximum :

* validation,
* appel service,
* réponse.

---

# 5. Templates

Les templates ne doivent contenir :

* aucune logique complexe,
* aucun calcul métier.

---

# 6. Forms

Validation métier critique interdite dans forms.

Utiliser :

* services,
* policies.

---

# 7. Pricing Engine

Tous les calculs passent obligatoirement par :

```python
PricingService
```

Aucun calcul de prix ailleurs.

---

# 8. Discounts

Le système de réduction doit être entièrement configurable.

Interdiction :

* hardcoded discounts,
* promotions statiques.

---

# 9. Messaging

Aucune communication directe client ↔ vendeur.

Toutes les discussions passent par :

* support,
* logistique,
* notifications système.

---

# 10. Permissions

Toujours utiliser :

```python
Policy classes
```

Jamais :

```python
if request.user.is_staff
```

partout dans le projet.

---

# 11. Database

## Interdictions

❌ requêtes N+1
❌ suppression cascade incontrôlée
❌ champs JSON anarchiques

---

# 12. Images Produits

* compression obligatoire,
* thumbnails,
* lazy loading.

---

# 13. Logs

Logger :

* commandes,
* changements de prix,
* validation livraison,
* promotions,
* actions admin.

---

# 14. Git Workflow

## Branches

```text
main
develop
feature/*
hotfix/*
```

---

# 15. Pull Requests

Toute PR doit inclure :

* description,
* impact technique,
* screenshots UI,
* tests.

---

# 16. Documentation

Toute feature doit avoir :

* spec,
* architecture impact,
* tests.

---

# 17. UX Rules

## Obligatoire

* responsive,
* mobile-first,
* vitesse prioritaire,
* interface dense mais claire.

---

# 18. Alibaba-Inspired UX

## Catalogue

* sidebar filtres,
* cartes compactes,
* badges promotions,
* prix très visibles,
* CTA rapides.

---

# 19. Future AI Integration

Préparer :

* recommandations,
* pricing intelligent,
* détection fraude,
* prédiction demande.

---

# 20. Dette Technique

Toute dette technique doit être :

* documentée,
* datée,
* priorisée.

La dette non documentée est interdite.

---
