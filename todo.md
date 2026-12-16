# Pipeline
- [ ] normaliser les colonnes de la table de pre-traitement
  - [ ] id original
  - [ ] nom + prenom dans une seule colonne (inclus libelle)
  - [ ] type fournisseur
  - [ ] date naissance
  - [ ] lieu de naissance
  - [ ] source (P, M et E)
  - [ ] genre
  - [ ] cin
  - [ ] nif
  - [ ] stat
  - [ ] telephone

## Pre-traitement
Pour chaque base:
- trim before insertion:
  - spaces, 
  - underscores, 
  - hyphens,
  - accents
- everything in uppercases
- date format uniform

## flux overral
Recuperer les donnees depuis les tables -> pré-traiter -> inserer dans la base postgres.

- [ ] mysql
  - [x] etablir connexion
  - [x] tester si la connexion marche
  - [ ] recuperer toutes les lignes
  - [ ] pour chaque ligne on fait le pre-traitement
  - [ ] ajouter chaque ligne pre-traiter avec une transaction