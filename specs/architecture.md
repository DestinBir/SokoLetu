# SokoLetu — Architecture Specification

# Architecture Générale

Architecture modulaire Django orientée domaine.

Objectif :

* éviter un monolithe fragile,
* séparer les responsabilités métier,
* préparer la scalabilité future.

---

# Structure Recommandée

```text
sokoletu/
│
├── apps/
│   ├── accounts/
│   ├── catalog/
│   ├── pricing/
│   ├── negotiation/
│   ├── orders/
│   ├── delivery/
│   ├── payments/
│   ├── discounts/
│   ├── messaging/
│   ├── analytics/
│   ├── dashboard/
│   └── core/
│
├── config/
├── templates/
├── static/
├── media/
└── requirements/
```

---

# Principes d’Architecture

## 1. Fat Models interdits

La logique métier ne doit pas être placée dans les modèles Django.

Utiliser :

* services,
* selectors,
* repositories,
* policies.

---

# Pattern Recommandé

## Services

```python
class OrderPricingService:
    def calculate_total(self, order):
        ...
```

## Selectors

```python
class ProductSelector:
    def public_products():
        ...
```

## Policies

```python
class OrderValidationPolicy:
    def can_confirm_delivery():
        ...
```

---

# Domaine Pricing

Le pricing doit être isolé.

## Responsabilités

* calcul commissions,
* calcul marges,
* livraison,
* promotions,
* validation profitabilité.

---

# Domaine Delivery

Le système de livraison doit être découplé.

## Responsabilités

* affectation livreur,
* validation réception,
* suivi livraison,
* preuve livraison.

---

# Domaine Negotiation

Gestion :

* prix minimum,
* prix maximum,
* validation automatique,
* stratégie de matching.

---

# Sécurité

## Règles critiques

* le vendeur ne voit jamais les données privées client,
* toutes les actions critiques journalisées,
* permissions strictes par rôle.

---

# Rôles

## Super Admin

Contrôle global.

## Central Operator

Gestion opérationnelle.

## Seller

Gestion boutique.

## Delivery Agent

Gestion livraisons.

## Customer

Achat et suivi.

---

# Scalabilité

## Préparation Future

Le système doit permettre :

* multi-vendeurs massifs,
* moteur IA.

---

# Stack Future-Proof

## Backend

* Django
* Celery
* Redis

## Infra

* SQLIte pour dev,
* MySQL pour prod,
* Nginx
* Docker

---

# File Storage

Utiliser dès le départ une abstraction stockage.

Préparer :

* S3,
* Cloudflare R2,
* MinIO.

---

# Observabilité

## Logs

Centraliser :

* erreurs,
* commandes,
* paiements,
* activités sensibles.

## Monitoring futur

* Prometheus,
* Grafana,
* Sentry.

---

# Performance

## Obligatoire

* pagination partout,
* select_related,
* prefetch_related,
* cache catalogue,
* lazy loading images.

---

# API Strategy

Même si le frontend reste Django templates.

---

# Tests

## Minimum obligatoire

* tests services,
* tests permissions,
* tests pricing,
* tests commandes.

Couverture minimale :

* 70%.

---

# Dette Technique Interdite

Ne jamais :

* mélanger logique métier et vues,
* écrire des calculs critiques dans templates,
* dépendre du Django admin pour le business.

---
