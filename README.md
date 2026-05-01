# SokoLetu

SokoLetu est une marketplace locale en Django pour publier des produits de boutiques, recevoir des commandes et organiser les discussions entre clients et vendeurs directement sur le site.

## Fonctionnalites principales

- Catalogue de produits avec filtres par categorie, boutique, modele, devise et prix.
- Fiches produit avec galerie de 6 photos maximum.
- Soumission de produit par client avec validation avant publication.
- Commande avec paiement a la livraison en cash ou Airtel Money.
- Messagerie sur les commandes et sur les produits.
- Espace d'administration maison distinct du Django admin.
- Contacts de boutique visibles uniquement pour l'administration centrale.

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
```

## Pages principales

- `/` : catalogue public
- `/connexion/` : connexion utilisateur
- `/produits/nouveau/` : proposition de produit
- `/gestion/` : administration centrale
- `/boutiques/<slug>/administration/` : administration d'une boutique
- `/admin/` : Django admin standard

## Organisation du projet

- `market/` : application metier principale
- `sokoletu/` : configuration Django
- `templates/` : templates partages et pages de l'application
- `static/` : fichiers CSS et ressources statiques

## Paiement

Le paiement se fait a la livraison, soit en cash, soit via Airtel Money.
