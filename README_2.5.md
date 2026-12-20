> Engineering design description; previous observations are not validation of the current checkout.

# Klinik 2.5.0 — distribution d'ingénierie

**Concepteur : Réjean McCormick.** Reprise du socle 2.4 fourni, sans modification des archives d'origine.

## Démarrer et démontrer

Sous Windows, lancer `Lancer-Demo-2.5.cmd` (Python 3.12 et installation initiale des dépendances requise). Alternative indépendante de Docker :

```bash
python -m venv .local/venv25
# Linux/macOS : source .local/venv25/bin/activate
# Windows : .local\venv25\Scripts\activate
python -m pip install -r backend/requirements.lock
python scripts/demo/run_local.py
```

Ouvrir **http://127.0.0.1:8006/studio**. La console indique l'URL. Le serveur et le worker utilisent un SQLite dédié, dans `.local/demo-25`, sur loopback uniquement ; arrêter par Ctrl+C. Pour un atelier neuf, utiliser `--data chemin-vers-un-nouveau-dossier`. Ne pas pointer vers une base existante. Le démarrage initial nécessite l'obtention des dépendances ; l'atelier lui-même ne contacte aucun service externe.

L'index public original est volumineux et ses droits de redistribution sont à confirmer. Il **n'est pas livré** dans ce ZIP. Pour le monter à partir du snapshot propriétaire, extraire le fichier `medical-sources/index-public/…sqlite3` et passer `--index chemin-vers-le-fichier.sqlite3` au lanceur. L'index est ouvert en lecture seule ; sa recherche n'alimente aucune inférence.

### Présentation (10 minutes)

1. Studio : corpus, empreinte SHA-256, relations, provenance, modèles, changement de langue.
2. Recueil : choisir des motifs fictifs (ventre, toux, tête, dos), organiser et préparer le résumé. Les motifs non couverts n'obtiennent pas de règle inventée.
3. Questionnaire : compléter les questions actives, montrer qu'une question conditionnelle peut être omise.
4. Atelier : comparer les examens et délais fictifs, autoriser un examen, attendre le traitement de la file, distinguer tâche terminée et résultat transmis.
5. Signer la décision d'exercice, corriger un résultat, constater la réouverture et la décision à revoir.
6. Revenir au Studio : rechercher un code du référentiel monté, exporter un JSON de savoir synthétique, voir les compteurs d'exploitation (sous une permission séparée).
7. Pour le cas adverse, utiliser fatigue seule, réponse inconnue, ou absence d'index. Aucun diagnostic ni résultat n'est inventé.

La console v1 est disponible à `/console` (jeton authentifié requis). Le Studio et l'atelier acceptent un jeton dans un contexte authentifié ; le lanceur local utilise un contexte d'exercice limité. API v1 : `/openapi.json` (contrat 0.2.0, inchangé). API épisodes : `/api/v2/openapi.json`; Studio : `/api/v2/studio/openapi.json` (2.5.0).

## Nouveautés

- Corpus versionné synthétique bilingue, validé par schéma et contrôles de références, lu par les routes et le moteur plutôt que listes en dur.
- Releases de connaissances avec fichier logique content-addressed, contenu figé en base, vérifié à la lecture/publication/activation. Un modèle absent de la release est refusé, ainsi qu'une dépendance manquante.
- Paquet d'échange local en JSON déterministe, sans données de cas. Ce n'est ni le contrat Kristal SES, ni un Bundle FHIR, ni une signature cryptographique. Les exports vers les connecteurs non configurés restent explicitement bloqués. Les anciennes releases vides restent historiques ; les reconstruire pour les réutiliser.
- Quatre fiches d'exercice et leurs dépendances de questions lues depuis le corpus ; le moteur d'atelier demeure borné à la simulation.
- Studio Web responsive, recherche de références avec filtres, pagination bornée, compteurs d'exploitation agrégés et accès séparés. Les références non traduites ne sont pas traduites automatiquement.
- Une réservation ambiguë ne relance pas une action fournisseur ou ne libère pas la capacité sur expiration ; elle nécessite un reçu corrélé. Les capacités locales restent simulées.
- Les limites de modèle, de politique, de droits et de disponibilité restent explicites.

## Validation / limites

Voir `RAPPORT_VALIDATION_2.5.md` et the retired engineering observations (new qualification required). Les anciens documents et chiffres 2.4 sont historiques, non des résultats de la nouvelle livraison. Aucun patient réel, aucune prescription, aucune qualification clinique, réglementaire ou commerciale. Les profils réels Kristal, Orgo, FHIR et DHDP nécessitent des accords et preuves distinctes. Les tests SQLite ne remplacent pas les campagnes PostgreSQL/Docker, concurrence, restauration ou charge.

Les sources médicales publiques restent distinctes du corpus fictif. Ne pas saisir de renseignements personnels dans la démo. Pas de redistribution automatique des sources indexées.
