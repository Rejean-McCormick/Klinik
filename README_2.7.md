> Engineering design description; previous observations are not validation of the current checkout.

# Klinik 2.7 — raccordement natif et revue des connaissances

Livraison technique d'ingénierie alignée sur la référence documentaire 3.0.
Le produit reste non admis cliniquement. Ce lot ne crée ni nouvel archétype,
ni nouveau registre d'identités canonique, ni publication ou activation de Kristal.
Le même noyau synthétique d'inférence, de recueil et d'opérations reste disponible.

## 1. Raccordement au véritable outillage Kristal

Les snapshots épinglés sont Framework 11.0.0-draft.4, Authoring Kit 4.0.0-draft.4,
Integration Pack 0.3.0-alpha.1, Arketype 1.6.0 (recette existante
`medi-connaissances` ARK-15/01/04/08). Le script d'authoring explicite
utilise un **nouveau** workspace d'exercice, jamais un workspace de production :
```
python scripts/demo/build_kristal_workspace.py --workspace <nouveau-workspace> --kit <checkout-kit> --framework <checkout-framework> --pack <checkout-pack>
```
Il utilise la CLI Kit existante : init, classify, register-artifact (quatre rôles
v11 et un corpus de domaine synthétique explicitement contractuel), enable-v11,
check-v11, check, build-v9, qualify-v11 ; il utilise ensuite Integration Pack
check et deux view. Le contenu médical exact (6 concepts, 2 assertions, 2 modèles, 1 protocole) est enregistré comme Logical Artifact de domaine à finalité ingénierie.
Le manifeste de candidat et le sidecar restent des preuves dérivées, pas des
mappings cliniques approuvés. Les identifiants sont provisoires, le namespace
est synthétique, les couches lexicales natives restent volontairement vides ;
le Studio montre les libellés de fixture avec ce statut.

Le build natif produit un State Snapshot v9 et ses engagements natifs. Le reçu
local `derived/klinik/receipt.json` lie le build, les preuves et les entrées
à leurs SHA-256. Ce reçu est une observation locale, non une signature de
publication. La qualification indépendante KristalDiag 1.0.0-alpha.4 testée sur
le build v9 (profil V9-State-Reader) est distincte du check v11 par Kit/Framework.
Les preuves figées sont consultables dans the retired engineering observations (new qualification required).
Aucun appel à publish-v9 ni activate-v9. Une interruption laisse le nouveau
workspace inspectable ; ne pas écraser ni réutiliser silencieusement un workspace
partiel. Le script ne remplace pas le workflow de récupération du Kit.

## 2. Consultation et revue locale

Réutiliser **le même index et la projection SQLite 2.6** avec le SHA-256 source
vérifié. Les nouveaux endpoints Studio :
- GET `/api/v2/studio/projection/identity` : occurrences par source et type,
  libellés source exacts, aucune identité native inventée.
- POST/GET `/api/v2/studio/reference-candidates` et GET par identifiant :
  sélectionner 1–40 occurrences distinctes. Chaque relation est comparée à la
  ligne d'origine avec fichier, SHA-256 et attributs source ; le dossier
  immuable utilise KnowledgeArtifact et le workflow Contribution existants.
- POST `/api/v2/studio/reference-candidates/{id}/reviews` : décision locale
  technique, permissions, révision, idempotence et preuve. La revue d'une
  contribution v1 conserve également un reçu durable (acteur, version, décision,
  justification, références et empreinte) sans changer le DTO existant. Une
  décision acceptée ne crée aucun mapping canonique ni publication. Aucun
  contenu réel n'est exporté implicitement ; les droits restent à décider.
- GET `/api/v2/studio/native-read` : lecture de l'état synthétique natif construit
  et de sa vue fr-CA/en-CA ; compare les octets aux empreintes du reçu configuré,
  vérifie que la fixture est exactement celle du logiciel, affiche la
  concordance ou différence de release sélectionnée. Jamais un corpus
  tiers ou une activation implicite.

Le Studio contient le volet État Kristal natif, les identités sources et les
candidats de revue. Le mode local d'exercice autorise la revue technique locale
seulement ; en mode authentifié les permissions knowledge:read et contributions
correspondantes sont appliquées. Sans workspace configuré, le noyau reste
fonctionnel et la lecture native est explicitement indisponible.

## 3. Démarrage hors ligne

```
python scripts/demo/build_reference_projection.py --check --index <index> --out <projection-2.6> --sha256 <hash-source>
python scripts/demo/run_local.py --port 8008 --index <index> --projection <projection-2.6> --kristal-workspace <workspace> --kristal-receipt-sha256 <hash-receipt>
```
Le workspace et le reçu sont facultatifs pour démarrer le noyau et obligatoires
ensemble pour activer sa lecture native. Le profil de démonstration ne requiert
aucun réseau ni fournisseur payant. Installation côte à côte, nouvelle base
synthétique ; pas de migration des cas de 2.6. Aucune nouvelle dépendance Python
ni changement de schéma SQL métier. Ne pas saisir de données personnelles.
La validation locale ne justifie pas d'autorisation clinique.

## 4. Scénario de démonstration

Dans Studio sur 8008, vérifier le State Snapshot et ses cinq Logical Artifacts.
Explorer ORPHA:58 ou HP:0001250, consulter les relations et sélectionner quelques
occurrences ; créer le dossier de revue, contrôler son empreinte, choisir
une décision technique et constater son reçu et l'absence d'enregistrement natif
du dossier réel. Changer la langue pour consulter la vue Integration Pack.
Puis ouvrir un recueil synthétique existant et poursuivre son fonctionnement
sans connecter les faits publics à un modèle clinique.

## 5. Frontière réellement atteinte

Les relations publiques réelles restent consultables et révisables
en ingénierie. Un mapping vers des identités canoniques réelles, des droits
de redistribution, une autorité de revue scientifique et un contrat de domaine
pour preuves/modèles/protocoles destinés à une vraie release doivent être
approuvés explicitement par leurs propriétaires. Le build d'exercice montre le
trajet natif exact ; ce n'est pas la publication ni l'admission d'un corpus
médical réel. Aucun FHIR partenaire, modèle clinique, enregistrement public,
prescription ou déploiement clinique n'est revendiqué.
