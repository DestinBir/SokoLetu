# SokoLetu

SokoLetu est une marketplace locale en Django pour publier des produits de boutiques, recevoir des commandes et organiser les discussions entre clients et vendeurs directement sur le site.

## Fonctionnalites principales

- Catalogue de produits avec filtres par categorie, boutique, modele, devise et prix.
- Fiches produit avec galerie de 6 photos maximum.
- Soumission de produit par client avec validation avant publication.
- Commande avec paiement a la livraison en cash ou Airtel Money.
- La commission plateforme est ajoutee au total du client ; le vendeur recoit le sous-total apres reduction. La livraison est calculee sur le sous-total majore de la commission.
- Messagerie sur les commandes et sur les produits.
- Espace d'administration maison distinct du Django admin.
- Contacts de boutique visibles uniquement pour l'administration centrale.

## Architecture

Le projet a été restructuré en **architecture modulaire basée sur les domaines** conformément aux spécifications SokoLetu:

- **catalog/** - Gestion du catalogue produits (Product, Category, Shop)
- **orders/** - Gestion des commandes avec services et policies
- **pricing/** - Moteur de tarification centralisé (CRITIQUE)
- **messaging/** - Messages produits (ProductMessage)
- **core/** - Utilitaires partagés (auth, exceptions)

### Design Patterns

- **Services Pattern** - Encapsule la logique métier
- **Selectors Pattern** - Encapsule les requêtes optimisées
- **Policies Pattern** - Encapsule les règles d'autorisation
- **Thin Views** - Les vues ne contiennent que la logique HTTP

Voir [specs/architecture.md](specs/architecture.md) pour les détails complets.

## Tech Stack

- Django 5.2
- SQLite pour le developpement local
- Tailwind CSS pour l'interface
- Pillow pour la gestion des images

## Installation

```bash
python -m venv env
source env/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

## Commandes utiles

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
python manage.py createsuperuser
python manage.py check
python manage.py test                    # Lancer les tests
python manage.py test pricing            # Tester le moteur de tarification
```

## Pages principales

- `/` : catalogue public
- `/connexion/` : connexion utilisateur
- `/produits/nouveau/` : proposition de produit
- `/gestion/` : administration centrale
- `/boutiques/<slug>/administration/` : administration d'une boutique
- `/admin/` : Django admin standard

## Documentation

- [specs/architecture.md](specs/architecture.md) - Architecture technique et patterns
- [specs/requirements.md](specs/requirements.md) - Spécifications fonctionnelles
- [specs/architecture.md](specs/architecture.md) - Spécifications architecturales
- [specs/stacks_tech.md](specs/stacks_tech.md) - Règles d'ingénierie

## Logs

Les logs sont sauvegardés dans le dossier `logs/`:
- `orders.log` - Opérations sur les commandes
- `pricing.log` - Calculs de tarification
- `sokoletu.log` - Événements généraux

## Organisation du projet

- `market/` : application metier principale
- `sokoletu/` : configuration Django
- `templates/` : templates partages et pages de l'application
- `static/` : fichiers CSS et ressources statiques

## Paiement

Le paiement se fait a la livraison, soit en cash, soit via Airtel Money.
