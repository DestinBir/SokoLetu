# Guide de collaboration

Ce document sert de reference pour travailler a deux sur SokoLetu sans se marcher dessus.

## Repartition conseillee

- Personne 1 : modele de donnees, vues Django, administration centrale, logique metier.
- Personne 2 : templates, interface Tailwind, formulaires, experience utilisateur.

## Regles de travail

- Avant de modifier une zone, verifier si elle est deja touchee par l'autre personne.
- Faire des changements petits et limites a un seul sujet.
- Ne pas modifier les fichiers du voisin sans prévenir.
- Tester localement apres chaque bloc important.

## Convention de branches

- `feature/nom-fonctionnalite`
- `fix/nom-bug`
- `docs/nom-documentation`

## Convention de commits

- `feat: ...` pour une nouvelle fonctionnalite.
- `fix: ...` pour une correction.
- `docs: ...` pour la documentation.
- `style: ...` pour les changements visuels ou de format.

## Flux de travail

1. Créer une branche depuis `main`.
2. Faire un changement cible.
3. Lancer les verifications utiles.
4. Commiter avec un message clair.
5. Ouvrir une revue ou synchroniser avec l'autre personne.

## Points sensibles du projet

- Les contacts des boutiques ne doivent pas etre visibles au public.
- L'administration centrale est reservee aux comptes autorises.
- Les produits proposes par les clients doivent passer par un statut en attente avant publication.
- Les messages de discussion doivent rester attaches au produit ou a la commande concernée.

## Verifications minimales

- `python manage.py check`
- `python manage.py migrate`
- Test manuel du catalogue, de la connexion et de l'administration centrale
