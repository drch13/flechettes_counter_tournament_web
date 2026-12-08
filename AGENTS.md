# AGENTS.md — Règles de travail pour ce dépôt

Ce fichier sert de base de travail pour toutes les sessions de développement
sur cette application de suivi de tournois de fléchettes.

## 1. Conventions de commits — Conventional Commits

Tous les commits doivent suivre le standard **Conventional Commits** :

```
<type>(<scope>): <description courte>

[corps optionnel]

[footer optionnel]
```

- `type` parmi : `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`,
  `build`, `ci`, `chore`, `revert`.
- `scope` optionnel (ex. `frontend`, `backend`, `db`, `classement`).
- Description à l'impératif, en minuscules, sans point final.
- Un commit = un changement logique. Ne pas mélanger plusieurs sujets.

Exemples :
- `feat(classement): calcul du goal average par joueur`
- `fix(frontend): correction du dégradé violet sur mobile`
- `chore(release): 1.0.0`

## 2. Changelog — Keep a Changelog

Le fichier `CHANGELOG.md` doit être mis à jour à chaque changement notable,
en suivant le standard **Keep a Changelog** :

- Format : `## [Unreleased]` en haut, puis `## [x.y.z] - AAAA-MM-JJ`.
- Catégories : `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`.
- Versionnage **SemVer** (`MAJOR.MINOR.PATCH`) : MAJOR = changement
  incompatible, MINOR = nouvelle fonctionnalité rétrocompatible,
  PATCH = correction rétrocompatible.

## 3. Releases et tags (dépôt local)

Une version n'est publiée **que quand l'utilisateur le demande explicitement**.

Oui, les tags fonctionnent sur un dépôt purement local : `git tag` crée le tag
dans `.git/` comme sur un dépôt distant. La seule différence est qu'avec un
distant il faut en plus pousser les tags (`git push origin --tags`).

Procédure de release :

1. Déplacer le contenu de `[Unreleased]` vers `## [x.y.z] - AAAA-MM-JJ`
   dans `CHANGELOG.md` et vider `[Unreleased]`.
2. Commit de release dédié : `git commit -m "chore(release): x.y.z"`.
3. Tag annoté sur ce commit : `git tag -a vX.Y.Z -m "vX.Y.Z"`.
4. Vérification : `git tag` et `git show vX.Y.Z`.

## 4. Stack technique

- **Backend** : Python (stdlib privilégiée ; dépendance externe uniquement si
  l'utilisateur l'accepte explicitement).
- **Frontend** : trio HTML / CSS / JavaScript, servi par le backend.
- L'application tourne en local et est affichée dans le navigateur à une
  adresse `127.0.0.x`.
- Fond violet autour de `#6F0081` avec effet dégradé / "shiny".

## 5. Persistance

Les données (joueurs, matchs, manches, lancers, tournois) sont persistées via
SQLite (inclus dans la bibliothèque standard Python), dans un fichier `.db`
à la racine du projet.
