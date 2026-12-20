> Engineering design description; previous observations are not validation of the current checkout.

# Klinik 2.8 — Démonstration gouvernée

Ce lot réutilise Klinik 2.7 et la référence documentaire 3.0, les
assemblages Arketype existants, le référentiel et la projection 2.6.
Le logiciel reste **non admis cliniquement**. Ni registre parallèle, ni
inférence clinique tirée de données de référence, ni redistribution de sources.

## Ce qui change

- Studio : liens de navigation, exploration guidée de références, voisinage
  direct navigable par identité, source, type et direction. Les groupes
  d'affichage conservent le nombre d'occurrences sur la page ; les occurrences
  originales et attributs restent sélectionnables. Les relations NOT, aspects
  HPO non-P, états historiques DPD, termes HPO obsolètes et suppressions RxNorm
  sont signalés sans changer leur sens. Aucun lien transitif ni équivalence
  n'est inféré. Les détails des assertions, références de preuve et limites
  des estimations synthétiques sont accessibles séparément.
- Dictionnaires natifs : deux Logical Artifacts de fixture fr-CA/en-CA,
  huit entrées par langue (six entités, deux propriétés). Les termes viennent
  du corpus d'exercice et de deux libellés de prédicat explicitement rédigés
  pour ce lot. Le motif de revue est une vérification de cohérence d'ingénierie
  par l'auteur du contenu fictif, pas une validation humaine spécialisée ou
  un alignement terminologique médical. Le véritable Kit enregistre et construit
  sept Logical Artifacts ; le Framework et Integration Pack vérifient le
  catalogue, les empreintes et la couverture 8/8 directe par langue.
  Le lecteur conserve la compatibilité avec le reçu 2.7. Le nouvel export
  optionnel `?lexical=true` reste un candidat synthétique non enregistré.
- Handoff : un diagnostic de préparation en lecture seule sur le même
  Contribution/KnowledgeArtifact, la révision et le reçu de revue existants.
  Vérifie à nouveau les occurrences contre le brut, et le digest de décision
  accepté ; montre les identités sources à résoudre sans inventer des KQ.
  Un dossier de référence accepté reste bloqué pour handoff natif tant que
  correspondances du propriétaire, droits et revue scientifique manquent.
  Le diagnostic a une empreinte déterministe, n'est pas une autorisation
  et n'est pas exporté comme un artefact du canon.
- Cycle des releases : le Studio appelle les **mêmes fonctions métier v1**
  de construction, publication locale, sélection active et révocation.
  Requiert une action explicite et une justification pour les décisions ;
  idempotence et permissions v1 préservées. Seul le corpus synthétique est
  construit par le bouton dédié. Même état transactionnel et mêmes reçus
  que l'API v1, pas de registre concurrent. Le profil local loopback reçoit
  le droit étroit de l'opération concernée ; les utilisateurs authentifiés
  gardent leurs propres permissions. La révocation bloque la réactivation
  et l'usage, même si le pointeur historique est encore visible.
  **Ce cycle local ne publie ni n'active le State Snapshot Kristal.**
  Le protocole embarqué de l'atelier d'épisode v2 reste indépendant du
  pointeur local des releases v1.
- Trois scénarios d'atelier : multimotifs, abstention, correction de résultat.
  Les liens proposent une sélection de motifs existants uniquement en profil
  local. Aucune donnée n'est enregistrée avant l'action explicite de sauvegarde.
  Les réponses, calculs, demandes, résultats et décisions réutilisent le moteur
  d'épisode existant. Aucun seuil médical ou nouveau diagnostic n'est ajouté.

## Démarrage

Installation isolée sur le port 8009, aucune migration ni modification du
workspace 2.7, de son index ou de sa projection. Réutiliser le Python et les
dépendances de l'installation 2.5. Construire un NOUVEAU workspace d'exercice
avec les mêmes checkouts Kit/Framework/Integration Pack vérifiés en 2.7.

```
python scripts/demo/build_reference_projection.py --check --index <index> --out <projection-2.6> --sha256 <hash-index>
python scripts/demo/build_kristal_workspace.py --workspace <nouveau-workspace> --kit <kit> --framework <framework> --pack <pack>
python scripts/demo/run_local.py --port 8009 --index <index> --projection <projection-2.6> --kristal-workspace <workspace> --kristal-receipt-sha256 <hash-receipt>
```

Le lecteur exige la correspondance exacte du reçu épinglé et de ses fichiers.
Aucune commande publish-v9 ou activate-v9 n'est utilisée.

## Scénario de démonstration

1. Explorer ORPHA:58, filtrer Orphadata, sélectionner 3–5 occurrences.
2. Créer puis accepter techniquement le dossier, ouvrir la préparation du
   handoff et vérifier les blocages réels d'identité, droits et revue.
3. Voir le build natif, les attributions du corpus fictif et les deux langues.
4. Construire une release synthétique, publier et activer localement avec
   justification ; révoquer puis constater le blocage.
5. Ouvrir le scénario multimotifs et préparer le résumé. Répondre aux questions
   fictives, comparer les examens, autoriser une demande simulée, terminer
   la tâche et transmettre le résultat. Clôturer et corriger un résultat :
   le même épisode exige une nouvelle revue. Le scénario abstention montre
   la réponse inconnue sans proposition d'examen.
6. Les panneaux sources, preuves, modèles et décisions restent distincts.

## Surface v2 ajoutée

- GET `/api/v2/studio/projection/neighbors` : filtres optionnels `source`,
  `predicate` ; pagination existante.
- GET `/api/v2/studio/reference-candidates/{id}/handoff` : diagnostic borné
  à 1–40 occurrences du candidat, sans mutation ; mêmes droits de lecture
  contributions et knowledge.
- GET `/api/v2/studio/release-lifecycle` : état par tenant, pointeur et
  permissions de commandes.
- POST `/api/v2/studio/release-lifecycle/build` : idempotency key ; corps
  de construction exact produit par le serveur, aucun contenu externe.
- POST `/api/v2/studio/release-lifecycle/{selector}/actions` : idempotency key,
  action publish/activate/revoke et justification bornée ; autorisation v1.
- GET `/api/v2/studio/native-candidate?lexical=true` : candidat avec
  dictionnaires fictifs ; l'ancien comportement sans paramètre est préservé.

L'OpenAPI Studio v2 généré décrit les paramètres de requête. Les 80 opérations
et 107 schémas v1 restent inchangés. Aucune nouvelle dépendance, migration SQL
ni compte fournisseur ajouté. Les preuves de ce lot sont dans the retired engineering observations (new qualification required).
La qualification indépendante KristalDiag porte sur le State Snapshot v9 ;
le profil v11 est vérifié par le véritable Kit/Framework/Integration Pack.

## Frontière

Restent l'autorité du namespace pour les identités réelles, les mappings
approuvés, les droits, la preuve scientifique réelle, la qualification des
modèles et protocoles et la publication/admission clinique. Les données
réelles de référence ne sont pas livrées dans ce ZIP. Les éventuels droits
de redistribution ne sont pas déduits de l'existence d'un index.
