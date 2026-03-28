# VillagePOS

*Village **P**oint **o**f **S**ale (Point de vente)*

<p align="center">
  <img src="screenshots/checkout.jpg" alt="Interface caisse" width="300">
</p>

> **POC** — Ceci est une preuve de concept.

> **Pas de sécurité** — Pas d'authentification, pas de chiffrement au repos. Prévu pour une utilisation sur un réseau privé (WiFi) uniquement.

> [Read in English](README.md)

Système de gestion de commandes et de jetons pour les fêtes de village. Le personnel crée des commandes à la caisse, imprime des QR codes sur des tickets thermiques, et le bar les scanne pour servir les articles et suivre l'inventaire.

## Démarrage rapide

```bash
uv venv && uv pip install -r requirements.txt

# Mode demo (QR affiché à l'écran)
APP_MODE=demo .venv/bin/python app.py

# Mode imprimante (envoie les tickets vers l'imprimante PT-210 ou l'émulateur)
APP_MODE=printer .venv/bin/python app.py
```

Le serveur tourne sur `http://0.0.0.0:5000` — accessible depuis n'importe quel appareil sur le réseau local.

Pour activer HTTPS (nécessaire pour la caméra du bar sur mobile) :

```bash
SSL=1 APP_MODE=demo .venv/bin/python app.py
```

## Imprimante thermique

VillagePOS inclut un driver ESC/POS Python pour imprimantes thermiques PT-210 (package `thermal/`) et un **émulateur PT-210 en pygame** qui rend les tickets visuellement.

```bash
# Lancer l'émulateur (écoute sur TCP :9100)
.venv/bin/python -m thermal

# Puis lancer l'appli en mode imprimante
APP_MODE=printer .venv/bin/python app.py
```

Le titre du ticket (nom de la fête) est configurable depuis la page d'administration. Laisser vide pour imprimer sans titre.

En l'absence d'émulateur ou d'imprimante, les tickets sont affichés en console.

## Pages

| URL | Description |
|-----|-------------|
| `/checkout` | Caisse — sélectionner des produits, créer des commandes |
| `/bar` | Bar — scanner les QR codes, servir les articles un par un |
| `/admin` | Gérer les produits, les sessions, voir l'historique |
| `/dashboard` | Vue temps réel des commandes et du stock |
| `/display` | (mode demo) Écran QR code grand format |

## Flux de travail

1. Ouvrir une session depuis `/admin`
2. Créer des commandes à `/checkout` — chacune génère un QR code
3. Au `/bar`, scanner les QR codes et taper sur les articles pour les servir
4. Fermer la session depuis `/admin` pour voir le résumé (CA, coût, bénéfice)

## Langue

La langue par défaut est le français. Ajouter `?lang=en` à n'importe quelle URL pour passer en anglais.

## API

Tous les endpoints sous `/api/` :

**Produits :**
- `GET /api/products` — lister les produits
- `POST /api/products` — créer un produit
- `PUT /api/products/<id>` — modifier un produit
- `DELETE /api/products/<id>` — supprimer un produit

**Sessions :**
- `POST /api/sessions` — ouvrir une session
- `GET /api/sessions/current` — session en cours
- `PUT /api/sessions/<id>/close` — fermer la session
- `PUT /api/sessions/<id>/reopen` — rouvrir la session
- `GET /api/sessions` — lister toutes les sessions
- `GET /api/sessions/<id>/summary` — résumé de session

**Commandes :**
- `POST /api/orders` — créer une commande
- `GET /api/orders/<uuid>` — récupérer une commande
- `GET /api/orders` — lister les commandes récentes
- `PUT /api/orders/<uuid>/serve-item` — servir une unité
- `PUT /api/orders/<uuid>/unserve-item` — annuler un service

**Paramètres :**
- `GET /api/settings` — récupérer tous les paramètres
- `PUT /api/settings` — modifier les paramètres

**Autre :**
- `GET /api/stream` — flux d'événements SSE
- `POST /api/bar-log` — enregistrer une action bar
- `GET /api/sessions/<id>/bar-log` — journal d'audit du bar

## Tests

```bash
.venv/bin/pytest tests/ -v
```

## Licence

Ce projet est publié sous la [Unlicense](LICENSE) — domaine public.

## Crédits

Développé avec l'aide de l'IA (Claude Code / Anthropic).
