# Compteur de tournois de fléchettes

Application web locale pour enregistrer et suivre des tournois de fléchettes :
saisie des matchs manche par manche, classement du tournoi en cours, Hall of
 Fame historique et historique des tournois passés.

L'application tourne en local et s'affiche dans le navigateur à l'adresse
**http://127.0.0.1:5000**.

## Installation et lancement

Prérequis : Python 3.13+ (Flask est la seule dépendance externe).

```
pip install -r requirements.txt
python app.py
```

Puis ouvrir http://127.0.0.1:5000 dans un navigateur.

Les données sont stockées dans une base SQLite locale (`data/flechettes.db`,
ignorée par git) : rien n'est perdu au redémarrage.

## Fonctionnalités

### Tournois et matchs

- Création d'un tournoi : nom, mode de jeu, sous-mode, liste des joueurs
  (au moins 2).
- Un seul tournoi est **actif** à la fois ; quand un nouveau tournoi est créé,
  l'ancien est automatiquement **archivé** (il reste consultable dans
  l'historique).
- À la création, l'application génère automatiquement la liste des matchs en
  **round-robin** : chaque joueur affronte chacun des autres exactement une fois
  (ex. 5 joueurs → 10 matchs).

### Saisie d'un match

- Un match se joue en **10 manches**, chaque manche comprend **3 lancers** par
  joueur.
- Les lancers sont saisis **par zone** via un pavé virtuel : secteurs 1 à 20 en
  Simple / Double / Triple, 25, Bull (50), et Raté (X = 0 point).
- Les totaux intermédiaires (cumul depuis la manche 1) sont affichés en direct,
  ainsi que le reste à jouer en mode 501/301.
- Le détail de chaque manche (lancers, score, bust, clôture prématurée) reste
  consultable après la fin du match.

### Classement du tournoi

Pour chaque joueur du tournoi :

- **matchs joués**
- **points de match** : victoire = 3 points, match nul = 1 point, défaite = 0
- **points de fléchettes** : somme des points inscrits à chaque match
- **goal average** : somme des écarts de points à chaque match
  (ex. +188 puis −7 → +181)

### Hall of Fame

Six Hall of Fame indépendants, un par combinaison **mode × sous-mode**
(Toujours plus / 501 / 301, chacun en Normal et Sadique), chacun limité au
**top 5** :

- **Toujours plus** : plus gros scores de fléchettes d'une partie (joueur,
  points marqués, adversaire et son score, date), tri décroissant.
- **501 / 301** : parties remportées « tout pile » (score exactement atteint)
  en un **minimum de manches** (joueur, manches utilisées, adversaire, date),
  tri croissant sur les manches.

Les rangs 1 à 5 sont signalés par une médaille (or, argent, bronze) puis une
cible verte (rang 4) et une cible rouge (rang 5).

### Historique

Liste de tous les tournois (actif et archivés), avec accès à leurs matchs et à
leur classement final.

## Modes de jeu

| Mode | Principe |
|------|----------|
| **Toujours plus** | Chaque lancer **ajoute** des points au total du joueur. Après 10 manches, le plus grand total gagne. |
| **501** | Chaque joueur part de **501** et soustrait ses points. Le premier à **0 exactement** gagne immédiatement (pas d'obligation de double). |
| **301** | Idem avec **301** points de départ. |

Règles communes aux modes 501/301 :

- **Bust** : si un lancer fait passer le reste sous 0, ou laisse exactement 1,
  la manche entière est annulée (le joueur reprend au score du début de manche).
- **Fin des 10 manches sans victoire** : le joueur avec le **plus petit reste**
  remporte le match mais ne marque que **1 point de match** (0 pour l'autre ;
  égalité des restes = match nul, 1 point chacun).

## Sous-modes

| Sous-mode | Effet d'un lancer raté (X) |
|-----------|----------------------------|
| **Normal** | 0 point, la manche continue normalement. |
| **Sadique** | En « Toujours plus » : le raté **soustrait** le plus grand score des lancers précédents (depuis le début de la partie ou depuis le dernier raté). Ex. D13, 5, 18 puis 4, X, 12 → la manche vaut 4 − 26 + 12 = −10. En 501/301 : le raté **clôt la manche prématurément** (6, X → la manche vaut 6, les lancers suivants ne sont pas joués). |

## Stack technique

- **Backend** : Python + Flask (`app.py`), logique de jeu pure dans
  `logique.py`, persistance SQLite dans `db.py`.
- **Frontend** : templates Jinja2 (`templates/`), CSS + JavaScript vanilla
  (`static/`). Fond violet `#6F0081` en dégradé animé « shiny », titres en ambre
  `#FFD54F` (contraste 7.5:1, conforme WCAG 2.1).

```
app.py        serveur Flask et routes
logique.py    règles du jeu (zones, modes, sous-modes, bust, vainqueur)
db.py         schéma et accès SQLite
templates/    pages HTML (Jinja2)
static/       style.css + app.js (pavé de saisie)
data/         base SQLite (générée au lancement, ignorée par git)
```

## Conventions de développement

Voir `AGENTS.md` : commits selon **Conventional Commits**, `CHANGELOG.md` selon
**Keep a Changelog**, et releases par commit `chore(release): x.y.z` + tag
annoté `vX.Y.Z` (fonctionne en dépôt local comme distant), uniquement sur
demande explicite.
