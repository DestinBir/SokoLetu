# Dictionnaire des donnees - SokoLetu

## Vue generale

SokoLetu est une marketplace inspiree des plateformes comme Alibaba ou Shein. Le systeme tourne autour des boutiques : chaque proprietaire gere sa boutique, publie ses produits, controle son stock et discute avec les clients autour des commandes. Les clients peuvent aussi proposer un produit avec plusieurs photos, puis echanger directement sur la fiche produit.

Entites principales :

- **Utilisateur** : compte Django utilise comme proprietaire de boutique.
- **Boutique** : espace commercial gere par un proprietaire.
- **Categorie** : famille de produits.
- **Produit** : article vendu par une boutique avec prix, devise et stock.
- **Commande** : demande d'achat envoyee par un client.
- **Message de commande** : discussion entre le client et la boutique.
- **Message produit** : discussion autour d'un produit, visible sur la fiche du produit.
- **Soumission de produit** : produit propose par un client en attente de validation.
- **Administration centrale** : interface maison reservee aux administrateurs centraux.

## Table `auth_user`

Table native Django utilisee pour les proprietaires de boutiques.

| Champ | Type | Obligatoire | Description |
| --- | --- | --- | --- |
| `id` | Integer | Oui | Identifiant du compte utilisateur. |
| `username` | CharField | Oui | Nom d'utilisateur du proprietaire. |
| `email` | EmailField | Non | Adresse e-mail du proprietaire. |
| `password` | CharField | Oui | Mot de passe chiffre par Django. |
| `is_staff` | BooleanField | Oui | Autorise l'acces a l'administration si vrai. |
| `is_active` | BooleanField | Oui | Indique si le compte est actif. |
| `is_superuser` | BooleanField | Oui | Donne tous les droits, y compris l'administration centrale. |

## Table `market_shop`

| Champ | Type | Taille | Obligatoire | Contrainte | Description |
| --- | --- | ---: | --- | --- | --- |
| `id` | BigAutoField | - | Oui | Cle primaire | Identifiant unique de la boutique. |
| `owner_id` | ForeignKey | - | Oui | Vers `auth_user.id`, suppression protegee | Proprietaire de la boutique. |
| `name` | CharField | 160 | Oui | Unique | Nom public de la boutique. |
| `slug` | SlugField | 180 | Oui | Unique | Identifiant URL de la boutique. |
| `description` | TextField | - | Non | Peut etre vide | Presentation de la boutique. |
| `phone` | CharField | 40 | Non | Peut etre vide | Contact interne de la boutique, reserve a l'administration centrale. |
| `address` | CharField | 255 | Non | Peut etre vide | Adresse interne de la boutique, reservee a l'administration centrale. |
| `is_active` | BooleanField | - | Oui | Defaut : `True` | Indique si la boutique est active. |
| `created_at` | DateTimeField | - | Oui | Automatique | Date de creation de la boutique. |

## Table `market_category`

| Champ | Type | Taille | Obligatoire | Contrainte | Description |
| --- | --- | ---: | --- | --- | --- |
| `id` | BigAutoField | - | Oui | Cle primaire | Identifiant unique de la categorie. |
| `name` | CharField | 120 | Oui | Unique | Nom lisible de la categorie. |
| `slug` | SlugField | 140 | Oui | Unique | Identifiant URL de la categorie. |

## Table `market_product`

| Champ | Type | Taille | Obligatoire | Contrainte | Description |
| --- | --- | ---: | --- | --- | --- |
| `id` | BigAutoField | - | Oui | Cle primaire | Identifiant unique du produit. |
| `shop_id` | ForeignKey | - | Non actuellement | Vers `market_shop.id`, suppression protegee | Boutique qui vend le produit. |
| `category_id` | ForeignKey | - | Oui | Vers `market_category.id`, suppression protegee | Categorie du produit. |
| `name` | CharField | 200 | Oui | - | Nom commercial du produit. |
| `model` | CharField | 120 | Non | Peut etre vide | Modele ou reference du produit. |
| `description` | TextField | - | Oui | - | Description detaillee du produit. |
| `price` | DecimalField | 12 chiffres, 2 decimales | Oui | - | Prix du produit. |
| `currency` | CharField | 3 | Oui | Choix limites | Devise du prix : `USD` ou `FC`. |
| `stock_quantity` | PositiveIntegerField | - | Oui | Defaut : `0` | Quantite disponible en stock. |
| `image` | ImageField | - | Non | Upload dans `media/products/` | Image du produit. |
| `image_2` | ImageField | - | Non | Upload dans `media/products/` | Deuxieme photo du produit. |
| `image_3` | ImageField | - | Non | Upload dans `media/products/` | Troisieme photo du produit. |
| `image_4` | ImageField | - | Non | Upload dans `media/products/` | Quatrieme photo du produit. |
| `image_5` | ImageField | - | Non | Upload dans `media/products/` | Cinquieme photo du produit. |
| `image_6` | ImageField | - | Non | Upload dans `media/products/` | Sixieme photo du produit. |
| `status` | CharField | 20 | Oui | Choix limites, defaut `approved` | Statut de publication du produit : en attente, valide ou rejete. |
| `submitted_by_name` | CharField | 160 | Non | Peut etre vide | Nom du client qui propose le produit. |
| `submitted_phone` | CharField | 40 | Non | Peut etre vide | Telephone du client qui propose le produit. |
| `submitted_message` | TextField | - | Non | Peut etre vide | Message de soumission du client. |
| `submitted_at` | DateTimeField | - | Oui | Automatique | Date de soumission du produit. |
| `is_available` | BooleanField | - | Oui | Defaut : `True` | Indique si le produit est visible et commandable. |
| `created_at` | DateTimeField | - | Oui | Automatique | Date d'ajout du produit. |

### Valeurs possibles pour `currency`

| Valeur | Libelle | Description |
| --- | --- | --- |
| `USD` | Dollar americain | Prix exprime en dollars. |
| `FC` | Franc congolais | Prix exprime en francs congolais. |

### Valeurs possibles pour `status`

| Valeur | Libelle | Description |
| --- | --- | --- |
| `pending` | En attente | Produit propose par un client et en attente de validation. |
| `approved` | Valide | Produit visible dans le catalogue public. |
| `rejected` | Rejete | Produit refuse par l'administration. |

## Table `market_productmessage`

| Champ | Type | Taille | Obligatoire | Contrainte | Description |
| --- | --- | ---: | --- | --- | --- |
| `id` | BigAutoField | - | Oui | Cle primaire | Identifiant unique du message. |
| `product_id` | ForeignKey | - | Oui | Vers `market_product.id`, suppression en cascade | Produit concerne par le message. |
| `sender` | CharField | 20 | Oui | Choix limites | Auteur du message : client, boutique ou administration. |
| `body` | TextField | - | Oui | - | Contenu du message. |
| `created_at` | DateTimeField | - | Oui | Automatique | Date d'envoi du message. |

### Valeurs possibles pour `sender`

| Valeur | Libelle | Description |
| --- | --- | --- |
| `client` | Client | Message envoye par le client. |
| `shop` | Boutique | Message envoye par la boutique. |
| `admin` | Administration | Message envoye par l'administration centrale. |

## Table `market_order`

| Champ | Type | Taille | Obligatoire | Contrainte | Description |
| --- | --- | ---: | --- | --- | --- |
| `id` | BigAutoField | - | Oui | Cle primaire | Identifiant unique de la commande. |
| `product_id` | ForeignKey | - | Oui | Vers `market_product.id`, suppression protegee | Produit commande. |
| `full_name` | CharField | 160 | Oui | - | Nom complet du client. |
| `phone` | CharField | 40 | Oui | - | Numero de telephone du client. |
| `address` | CharField | 255 | Oui | - | Adresse de livraison. |
| `quantity` | PositiveIntegerField | - | Oui | Defaut : `1` | Quantite commandee. |
| `payment_method` | CharField | 20 | Oui | Choix limites | Methode de paiement. |
| `status` | CharField | 20 | Oui | Choix limites | Etat de traitement de la commande. |
| `notes` | TextField | - | Non | Peut etre vide | Premier message ou precision du client. |
| `created_at` | DateTimeField | - | Oui | Automatique | Date de creation de la commande. |

### Valeurs possibles pour `payment_method`

| Valeur | Libelle | Description |
| --- | --- | --- |
| `cash` | Cash a la livraison | Paiement en especes a la livraison. |
| `airtel_money` | Airtel Money a la livraison | Paiement via Airtel Money a la livraison. |

### Valeurs possibles pour `status`

| Valeur | Libelle | Description |
| --- | --- | --- |
| `pending` | En attente | Commande recue, pas encore traitee. |
| `discussion` | En discussion | La boutique et le client echangent des messages. |
| `confirmed` | Confirmee | Commande acceptee par la boutique. |
| `delivered` | Livree | Produit remis au client. |
| `cancelled` | Annulee | Commande abandonnee ou refusee. |

## Table `market_ordermessage`

| Champ | Type | Taille | Obligatoire | Contrainte | Description |
| --- | --- | ---: | --- | --- | --- |
| `id` | BigAutoField | - | Oui | Cle primaire | Identifiant unique du message. |
| `order_id` | ForeignKey | - | Oui | Vers `market_order.id`, suppression en cascade | Commande concernee par le message. |
| `sender` | CharField | 20 | Oui | Choix limites | Auteur du message : client ou boutique. |
| `body` | TextField | - | Oui | - | Contenu du message. |
| `created_at` | DateTimeField | - | Oui | Automatique | Date d'envoi du message. |

### Valeurs possibles pour `sender`

| Valeur | Libelle | Description |
| --- | --- | --- |
| `client` | Client | Message envoye par le client. |
| `shop` | Boutique | Message envoye par la boutique. |

## Relations entre les tables

| Relation | Cardinalite | Description |
| --- | --- | --- |
| `auth_user` vers `market_shop` | 1 a N | Un proprietaire peut gerer plusieurs boutiques. |
| `market_shop` vers `market_product` | 1 a N | Une boutique publie plusieurs produits. |
| `market_category` vers `market_product` | 1 a N | Une categorie contient plusieurs produits. |
| `market_product` vers `market_order` | 1 a N | Un produit peut recevoir plusieurs commandes. |
| `market_product` vers `market_productmessage` | 1 a N | Un produit peut contenir plusieurs messages de discussion. |
| `market_order` vers `market_ordermessage` | 1 a N | Une commande peut contenir plusieurs messages. |

## Regles de gestion principales

- Une boutique appartient a un proprietaire.
- Un proprietaire cree et gere le stock de sa boutique depuis l'administration.
- Un produit peut etre vendu en `USD` ou en `FC`.
- Un produit public est affichable si `status = approved`, `is_available = True` et `stock_quantity > 0`.
- Lorsqu'une commande est validee, la quantite commandee est retiree du stock.
- Si le stock tombe a zero, le produit devient indisponible.
- Le champ `notes` de la commande devient le premier message client.
- Les messages permettent la discussion entre le client et la boutique apres la commande.
- Un client peut soumettre un produit avec jusqu'a 6 photos; ces produits restent en attente de validation avant publication.
- Les discussions autour d'un produit se font sur la fiche produit via `market_productmessage`.
- Les contacts de boutique (`phone`, `address`) sont reserves a l'administration centrale et ne doivent pas etre exposes au public.
- L'administration centrale est une interface metier distincte du Django admin.

## Donnees utilisees pour les filtres

| Filtre | Source | Description |
| --- | --- | --- |
| Recherche texte | `Product.name`, `Product.model`, `Product.description`, `Shop.name` | Recherche par produit, modele, description ou boutique. |
| Boutique | `Shop.slug` | Affiche les produits d'une boutique precise. |
| Categorie | `Category.slug` | Affiche les produits d'une categorie. |
| Modele | `Product.model` | Filtre par modele. |
| Devise | `Product.currency` | Filtre les prix en `USD` ou `FC`. |
| Prix minimum | `Product.price` | Prix superieur ou egal au montant saisi. |
| Prix maximum | `Product.price` | Prix inferieur ou egal au montant saisi. |

## Donnees sensibles

| Donnee | Niveau de sensibilite | Precaution recommandee |
| --- | --- | --- |
| `Shop.owner_id` | Interne | Limiter la modification aux administrateurs. |
| `Order.full_name` | Personnel | Ne pas exposer publiquement. |
| `Order.phone` | Personnel | Ne pas exposer publiquement. |
| `Order.address` | Personnel | Ne pas exposer publiquement. |
| `Order.notes` | Potentiellement personnel | Verifier avant export ou partage. |
| `OrderMessage.body` | Potentiellement personnel | Limiter l'acces au client, a la boutique et aux administrateurs. |
| `Shop.phone` | Confidentiel | Reserve a l'administration centrale. |
| `Shop.address` | Confidentiel | Reserve a l'administration centrale. |
| `Product.submitted_by_name` | Personnel | Reserve a l'administration centrale et au suivi interne. |
| `Product.submitted_phone` | Personnel | Reserve a l'administration centrale et au suivi interne. |
| `Product.submitted_message` | Personnel | Reserve a l'administration centrale et au suivi interne. |
