# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initialisation du dépôt git.
- `AGENTS.md` : conventions de commits (Conventional Commits), gestion du
  `CHANGELOG.md` (Keep a Changelog) et procédure de release par tags.
- `CHANGELOG.md` initial.
- Application web Flask de suivi de tournois de fléchettes, servie sur
  `http://127.0.0.1:5000` (`python app.py`).
- Création de tournoi (un seul actif à la fois, les précédents archivés) avec
  génération automatique des matchs en round-robin (chacun contre chacun).
- Trois modes de jeu : « Toujours plus » (addition), « 501 » et « 301 »
  (décompte, victoire pile sur 0, bust annulant la manche), chacun avec un
  sous-mode Normal ou Sadique.
- Saisie des matchs manche par manche (10 manches de 3 lancers) via un pavé de
  zones (Simple/Double/Triple, secteurs 1-20, 25, Bull, Raté).
- Classement du tournoi : matchs joués, points de match (3/1/0), somme des
  points de fléchettes, goal average.
- Hall of Fame global par mode : top 5 des plus gros scores (Toujours plus) et
  top 5 des 501/301 réussis « tout pile » en un minimum de manches.
- Historique des tournois archivés.
- Frontend HTML/CSS/JS avec fond violet `#6F0081` en dégradé animé « shiny ».
- Persistance SQLite (`data/flechettes.db`, ignoré par git).
- Hall of Fame découpé en 6 sections (mode × sous-mode : Toujours plus / 501 /
  301, chacun en Normal et Sadique), titres raccourcis au format
  « Mode « X » - Y », et médailles de rang (or/argent/bronze, cibles verte et
  rouge pour les rangs 4 et 5).
- Titres (h1/h2) en ambre `#FFD54F` avec ombre portée : contraste 7.5:1 sur le
  fond violet `#6F0081`, conforme WCAG 2.1.
- `README.md` : fonctionnalités, modes, sous-modes, règles et lancement.
