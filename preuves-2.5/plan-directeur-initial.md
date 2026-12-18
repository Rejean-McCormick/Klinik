# MediKristal — Plan directeur de réalisation du système final

**Date de référence : 17 décembre 2026**  
**Propriétaire/concepteur : Réjean McCormick**  
**Base de travail proposée : MediKristal 2.4.0, archive locale du 17 décembre 2026**  
**Statut : plan de réalisation proposé — aucun changement source effectué.**  
**Destinataire : développeur et collaborateurs futurs, y compris agents de programmation.**

## 0. Résumé décisionnel

MediKristal doit devenir un système autonome de connaissances médicales gouvernées et d'orchestration de parcours de soins, qui peut fonctionner sans kOA, puis s'intégrer à des systèmes de santé grâce à des contrats explicites. La technologie ne doit pas être confondue avec une IA généraliste : une IA éventuelle aide à l'extraction, la recherche et l'explication, mais n'est ni la source d'autorité médicale ni l'approbateur d'une décision.

La base 2.4 dispose déjà d'une tranche applicative réelle, de contrats, d'une persistance versionnée, d'un parcours d'épisode fictif, d'un atelier Web, d'un worker, d'un index de référentiels et de diagnostics. **Le travail restant consiste à rendre le socle reproductible, harmoniser les parcours, remplacer progressivement les objets synthétiques codés en dur par des artefacts documentés et gouvernés, puis qualifier le système.**

Le présent plan sépare volontairement trois livraisons :
- **Démonstration :** parcours autonome, données fictives, erreurs honnêtes, traçabilité visible.
- **Produit d'ingénierie :** fonctionnalités, sécurité, interopérabilité ciblée, gouvernance des données et exploitation prouvées sur une révision exacte.
- **Produit pour un usage clinique défini :** preuve scientifique, gouvernance, intégration de site et autorisation adéquates ; non déduites des tests logiciels.

Ne pas attendre un hôpital pour réaliser la démonstration ni le produit d'ingénierie. Ne pas prétendre utiliser le logiciel pour des soins réels tant que le contenu et son usage n'ont pas été qualifiés.

## 1. Sources, preuves et limites de l'analyse

### 1.1 Sources examinées

- Archive fournie : `znapshot_MediKristal_12170711.zip`, familles MediKristal, MediKristal-Livraison, MediKristal-Unifie, MediKristal-2.3, MediKristal-2.4, wiki, LevelUpDiag-MediKristal et MediKristal-Donnees.
- Archive fournie : `znapshot_kOA_Digital_Ecosystem_12170711.zip`.
- Référence principale : `MediKristal-2.4/AGENTS.md`, `README.md`, `CHANGELOG.md`, `docs/SYSTEME_FINAL.md`, `docs/BACKLOG_SYSTEME_FINAL.md`, `docs/01-vision.md`, chapitres 05–19 et 26–33, `docs/PROFIL_QUALIFICATION.md`, `docs/LIVRAISON_UNIFIEE.md`, `docs/FINAL_SYSTEM_ENGINEERING_BOUNDARY.md`.
- Contrats : `contracts/traceability.json`, `manifest.json`, `sbom.cdx.json`, `validation-report.json`, API v1, surfaces v2 et sources des tests.
- Frontières kOA : `docs/status/current.md`, `docs/2-Technical-Reference/10-system/authority-map.md`, `trust-boundaries.md`.

### 1.2 Observations directes

| Élément | Constat | Interprétation |
|---|---|---|
| Version application | 2.4.0 dans pyproject et FastAPI | API v1 conserve le contrat 0.2.0 ; v2 possède ses propres surfaces. Clarifier les versions en documentation. |
| Manifeste 2.4 | 188 fichiers déclarés ; 186 correspondances en taille/empreinte ; deux fichiers absents | Aucune différence de contenu sur les 186 déclarés et présents ; le manifeste lui-même n'est pas inclus dans sa propre liste. |
| Fichiers manquants | backend/requirements.lock, ZmartZnap.pyw | L'archive globale contient un ZmartZnap.pyw de SHA différent : ne pas le substituer. |
| Verrou | 142 octets reconstruits par les pins du SBOM ; SHA-256 7ea1e963a4241142506d9fd23b36f60129d20fa2a811d641d23c04746f74bc18, identique au manifeste | Récupération exacte réalisable, pas une mise à jour. |
| Syntaxe | 60 fichiers Python analysés par AST ; 4 scripts JS frontend vérifiés par node --check, zéro erreur | Preuve de syntaxe et non de comportement. |
| Tests 2.4 | 94 définitions de tests découvertes dans 16 fichiers test_*.py | Ce n'est pas un résultat d'exécution ni forcément le nombre de cas après paramétrage. |
| Rapport documentaire 2.4 | 215 PASS, 0 FAIL ; 107 définitions de schéma, 80 opérations, 12 exemples, 33 chapitres | Rapport inclus ; pas réexécuté. |
| Tests historiques du 9 novembre | 73/73, couverture globale 87,24 %, API 86,25 % ; seuil 90 % non atteint | Ne pas appliquer les chiffres historiques à la 2.4. |
| Traçabilité | Les 32 entrées de traceability.json portent toujours le statut specified | Besoin d'un registre d'observations de capacités et de preuves distinct du contrat. |
| Index public | SQLite d'environ 2,40 Go non compressé dans l'archive ; rapport du 27 novembre : 6 971 724 enregistrements | Nombre issu du rapport, non recompté ; enregistrements de terminologies et annotations, pas patients ni assertions cliniquement validées. |
| Environnement d'audit | Python 3.12.16, FastAPI/Pydantic présents mais pas les versions requises pour l'ensemble du socle ; pytest, SQLAlchemy, Alembic, Docker et PostgreSQL non constatés parmi les outils installés | Pas de nouvelle campagne applicative, Docker ou PostgreSQL dans cet audit. |

### 1.3 Écarts fonctionnels directement repérés dans le code

- `backend/medikristal/api.py:evaluate_case` appelle `synthetic.evaluate` et `synthetic.proposals_for`. `search_concepts`, `search_assertions` consultent des objets prédéfinis. Ne pas confondre ces routes avec un graphe médical complet.
- `episode_rules.py:intake_matches` relie le recueil à deux fiches d'exercice (ventre et toux) et `assessment` suit des branches synthétiques. Le recueil générique conserve les autres symptômes mais ne peut pas les traiter comme un diagnostic.
- `episode_catalog.py:public_lookup` effectue une recherche SQLite en lecture seule, par code ou texte ; `episodes.py:search_references` et `frontend/episodes.js:references` la rendent consultable. Cette tranche est déjà présente : la tester et enrichir, pas la réécrire.
- Les API v1 `ClinicalCase` et v2 `EpisodeIntake` ont des objets et services distincts. La démo unifiée v2 assure un identifiant d'épisode, mais il faut décider, expliciter et tester la frontière v1/v2 avant toute harmonisation. Ne pas fusionner les bases ou casser les contrats par commodité.
- `build_release` exige le périmètre engineering synthétique, référence modèles et protocoles connus et construit une release avec une liste de fichiers vide. Un constructeur de contenu immuable effectif et un lecteur de corpus admis sont à développer.
- `export_knowledge` crée volontairement une opération échouée avec capability_unavailable. C'est le comportement adéquat en l'absence de contrat partenaire. Export local de savoir synthétique vers un profil épinglé à réaliser.
- `confirm_booking` accepte l'état reconciling, mais sa branche d'expiration supprime le claim ; le worker exclut précisément reconciling de l'expiration. Corriger l'incohérence avec un test reproduisant l'ambiguïté, avant un adaptateur réseau. Auditer aussi confirm_requested et l'état du reçu.
- `episode_tasks.py` représente un faux Orgo, pas une intégration. `hospital_ops` renvoie une projection de procédure de simulation. Aucun contrat vivant avec Orgo, Kristal ou Daat n'est établi par cette archive.
- `statistics` calcule une agrégation de simulation et un score de Brier lorsque prévision figée et issue vérifiée sont disponibles. Ce n'est pas une mesure de performance clinique. Le consentement à la contribution et la séparation des projections doivent être testés.
- `get_capabilities` présente des fonctions d'ingénierie. Dissocier disponible/configuré d'implémentation qualifiée ; une politique ou un budget autorisés ne prouvent pas la disponibilité d'un fournisseur.
- Les tests et captures Playwright sont prévus par `scripts/demo/recueil.py` ; packaging et campagne réelle restent à rejouer sur le poste cible.

## 2. Principes d'architecture à préserver

1. Un monolithe modulaire FastAPI éprouvé, PostgreSQL/Alembic, worker et interface Web. Pas de nouvelle base de graphe, broker, microservice, moteur IA obligatoire sans besoin démontré et ADR.
2. Un propriétaire par état ; aucune écriture dans les tables des produits voisins. La source de vérité de l'épisode et de ses révisions appartient à MediKristal ; une projection n'est pas un deuxième dossier maître.
3. Les modes de réseau, habilitations, finalités d'usage, corpus installés et politiques d'exécution sont indépendants. Mode par défaut : offline_free, aucun WAN, engineering, proposal_only.
4. Les sorties inconnues, non couvertes, contradictoires, expirées, insuffisantes et ambiguës sont natives et explicites.
5. Pas de connaissance inventée : aucune valeur clinique (prévalence, seuil de triage, dose, sensibilité, spécificité, calendrier de surveillance) ajoutée sur intuition. Fixtures exclusivement synthétiques et clairement isolées.
6. Les coûts, capacités et préférences influencent la comparaison des stratégies admissibles, jamais l'estimation diagnostique ou l'urgence.
7. Les opérations externes nécessitent autorisation, clé d'idempotence, état durable, preuve, rapprochement des reçus et reprise. Une demande reçue n'est pas un acte réalisé.
8. Un dictionnaire, une source acquise, un mapping candidat, une assertion revue, un modèle qualifié, une release admise et une activation sont des états distincts.
9. Les données identifiantes, les corpus partageables, les projections analytiques et les journaux sont séparés. Pas de patient réel dans les fixtures, les commits, le wiki, la démo ou les données téléversées vers un fournisseur IA.
10. Les contrats existants restent autoritatifs. Les modifications de schéma/API passent par générateur, version, migration, documentation et test de compatibilité ; aucune licence définitive au code sans décision du propriétaire.

### 2.1 Flux cible (design, pas état intégré)

```mermaid
flowchart TB
  S[Sources externes autorisées] --> Q[Quarantaine + provenance]
  Q --> N[Normalisation + mapping candidat]
  N --> R[Revue des assertions / modèles / protocoles]
  R --> K[Release de savoir immuable admise]
  K --> X[Export local Kristal / lecteur]
  K --> E[Évaluation déterministe et expliquée]
  P[Patient : recueil] --> C[Dossier privé versionné]
  C --> E
  E --> H[Hospital Ops : procédure versionnée]
  H --> D[Propositions / stratégies]
  F[Capacités et coûts datés] --> D
  D --> A[Autorisation du rôle compétent]
  A --> O[Orgo / système partenaire via adaptateur]
  O --> L[Reçu, résultat, suivi]
  L --> C
  C --> T[Projection analytique autorisée]
  V[LevelUpDiag] -. preuves exactes .-> K
  V -. contrôle logiciel .-> C
  V -. contrôle des transitions .-> O
```

L'export de savoir ne reçoit ni dossier patient ni résultat individuel. La projection analytique ne devient ni le dossier maître ni la preuve d'un modèle. Hospital Ops décrit les procédures ; les ressources, personnes, créneaux et reçus appartiennent à leurs propriétaires opérationnels.

## 3. Stratégie de versions et jalons

Les numéros ci-dessous sont une proposition de pilotage ; ils n'annoncent pas une version déjà construite. Chaque jalon ferme des portes de sortie mesurées. Le travail d'un seul développeur avance séquentiellement par tranches ; pas de dates contractuelles avant la campagne de référence.

| Jalon | Livrable de sortie | Porte obligatoire |
|---|---|---|
| J0 / 2.5-alpha | Socle gelé et diagnostic frais | Identité exacte, dépendances rétablies ou écarts documentés, exécution répétable. |
| J1 / 2.5-démo | Démo autonome intégrale, accessible sur poste local | Parcours heureux et adverses, aucun WAN, révisions/reprise, preuve vidéo et rapport navigateur. |
| J2 / 2.6 | Noyau clinique d'ingénierie harmonisé | Services cohérents v1/v2, dossier, traçabilité, workflow configurable, reprise et droits. |
| J3 / 2.7 | Corpus gouverné et moteur configurable | Import réel autorisé, recherche sourcée, assertions synthétiques revues, release à contenu effectif, modèles épinglés. |
| J4 / 2.8 | Intégration locale de savoir et opérations | Profil Kristal sélectionné et testé, faux partenaire réconciliable, interfaces consolidées. |
| J5 / 2.9 | Produit d'ingénierie qualifié | PostgreSQL multi-processus, test de charge, installation propre, sauvegarde/restauration, manifeste, LevelUpDiag exact. |
| J6 / 3.x | Pilote recherche/institution ciblée | Accords et accès, intégration d'un site et d'un usage précis, données autorisées, gouvernance scientifique. |
| J7 / usage clinique autorisé | Usage concerné qualifié séparément | Dossier réglementaire/éthique/confidentialité applicable, preuves cliniques, décision des autorités compétentes et suivi. |

J0 et J1 sont prioritaires pour la présentation au DHDP ou à des partenaires. J2–J5 sont le produit d'ingénierie. J6–J7 exigent des partenaires, des profils réels et des décisions de gouvernance ; ils ne sont pas une promesse de mise sur le marché.

## 4. Backlog macro : 14 lots, 57 tickets

**Priorité P0** : blocker de preuve ou démonstration ; **P1** : produit autonome ; **P2** : extensions de produit ; **P3** : pilote et qualification externe.  
Les identifiants PD ci-dessous sont proposés en complément des MK-SF, L0–L13 et AT existants, sans remplacer ces derniers. Ne pas fermer un ancien ticket uniquement parce qu'il existe dans ce plan.

### A — Reproduire, inventorier et mesurer le socle (J0 ; P0 ; MK-SF-01)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-01 | Geler la 2.4 de référence et calculer une empreinte de l'archive ; créer copie/branche 2.5, sans toucher aux autres variantes | Identité du checkout reproductible, registre de provenance. |
| PD-02 | Restaurer requirements.lock par les pins SBOM qui concordent en SHA ; résoudre le ZmartZnap manquant depuis la source exacte ou documenter une nouvelle inclusion avec nouveau manifeste | Aucun fichier substitué sans preuve ; contrôle d'intégrité exact. |
| PD-03 | Reproduire le runtime Python 3.12, vérification des versions, wheels, actifs embarqués, migrations et installation Docker propre | Commandes copiables et journaux ; si Docker absent, statut BLOCKED. |
| PD-04 | Réexécuter tests, couverture, validation documentaire, parité API v1/v2, LevelUpDiag et analyser écarts | Baseline datée PASS/FAIL/BLOCKED, pas de réutilisation du 73/73 historique. |
| PD-05 | Mettre en place un registre de capacités et preuves versionnées ; clarifier version app, API v1/v2, corpus et profil | Aucun statut qualifié sans preuve ; matrice 32 exigences reliée aux campagnes. |

### B — Parcours de démonstration et expérience utilisateur (J1 ; P0 ; MK-SF-03)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-06 | Créer un mode démonstration explicitement engineering, données fictives de 2.4, scénario guidé, reset isolé, démarrage simple | Aucun accès au dossier réel ni activation dans un environnement non autorisé. |
| PD-07 | Finaliser accueil, sélection cumulative du corps, symptômes généraux, intensité, inconnu et correction ; expérience mobile et clavier | Reprise du même épisode, aucune donnée perdue, navigation et focus visibles. |
| PD-08 | Vue professionnel : chronologie, révision, contexte, questions, provenance, hypothèses fictives, décision à signer | Identifiant stable ; rôle et grant serveur vérifiés. |
| PD-09 | Vue examens et laboratoire fictif : comparaison, autorisation, demande en file, accusé, tâche, résultat, correction | Demande acceptée ≠ réalisée ; historique et décision périmée visibles. |
| PD-10 | Présenter référentiels, provenance, consultation hors ligne et absence d'index ; ajouter synthèse démonstration | Auth, index en lecture seule, sources et codes visibles, non couvert géré. |
| PD-11 | Automatiser Playwright desktop/mobile, démonstrations happy path et adverse ; générer rapport/captures ou vidéo | Exécution sur version 2.5 exacte, contrôles visibles et résultats enregistrés. |

### C — Dossier et cohérence API v1/v2 (J2 ; P1 ; MK-SF-03)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-12 | Cartographier ClinicalCase, EpisodeIntake, EpisodeLab, Evaluation et projections ; ADR sur autorité et adaptation v1/v2 | Pas de double stockage maître ni duplication silencieuse ; compatibilité ascendante. |
| PD-13 | Extraire/réutiliser services de domaine communs (révisions, observation, autorisation, résultat, stale) avant changements d'UI | Tests unitaires et API de chaque surface, aucune réimplémentation clinique divergente. |
| PD-14 | Distinguer déclaration, observation professionnelle, mesure, résultat, inférence ; gérer unités, temporalité, source, négations et contradictions | Corrections append-only, conservation du brut, frais/périmé explicite. |
| PD-15 | Formaliser rôle patient/professionnel/infirmier/laboratoire/chercheur/admin et grants cas, révision et destinataire | Rejeu UUID hors tenant, aucun accès ni fuite d'existence ; admin ressources non clinique. |

### D — Référentiels et ingestion (J2–J3 ; P1 ; MK-SF-06, L2)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-16 | Inventorier les sources présentes (DPD/BDPP, HPO, CIM-11, Orphadata, RxNorm prescriptible), version, origine, droits, empreintes et formats ; différencier téléchargé, indexé, intégré | Fiche par source, licences à confirmer ; aucune redistribution supposée. |
| PD-17 | Étendre lecteur local existant : recherche code/libellé, pagination stable si nécessaire, filtres source/locale/type, détails et provenance | FTS, entrée vide, index absent/corrompu, droits, aucun changement corpus. |
| PD-18 | Brancher import en deux phases sur une source avec fixture autorisée ; quarantaine/limites de fichier, parseur versionné, normalisation, rapport/diff | Changement de colonne, archive hostile, reprise idempotente, rejet sans altération de l'actif. |
| PD-19 | Pipeline de mappings typés : exact/plus large/plus étroit/lié/inconnu ; code/version natifs conservés | Mapping ambigu reste candidat ; pas d'assimilation automatique à équivalence. |

**Important :** 6,97 millions d'entrées de référentiels facilitent la recherche ; ne constituent ni un corpus de règles ni un modèle diagnostique calibré.

### E — Corpus de connaissances, gouvernance et langues (J3 ; P1 ; MK-SF-05/06, L8)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-20 | Concevoir types de concepts, relations/assertions, evidence, contexte, portée, source et conflits à partir des schémas existants ; essai petit corpus synthétique | Assertion consultable avec provenance/version ; contexte et contradictions conservés. |
| PD-21 | Remplacer progressivement les listes synthétiques figées de recherche v1 par lecteur de release effectif ; ne pas remplacer les données de test existantes hors compatibilité | Same release+query = résultats reproductibles ; aucune fuite entre tenants. |
| PD-22 | Construire véritable paquet de contenu : fichiers, identités, empreintes, droits, dépendances, signatures selon profil, politique et état d'admission | Paquet utilisable hors WAN ; altération ou droit manquant bloque. |
| PD-23 | Atelier scientifique : draft, submission, review, condition, acceptation/rejet, construction et activation séparées ; retrait avec graphe d'impact | Contribution acceptée ne modifie pas l'actif ; retrait invalide nouveaux usages, conserve traces. |
| PD-24 | Langues fr-CA/en-CA : identité commune, libellés par source, traduction/repli signalés, fidélité des valeurs/négations et limites | Manquant/repli visibles ; texte traduit n'obtient pas automatiquement une admission clinique. |
| PD-25 | Recherche IA facultative : citations, résultat structuré, refus de provenance absente, contrôle injection documentaire, outils sous droits | Aucune écriture/promesse clinique par LLM. Offline sans modèle ni clé. |

### F — Moteur de raisonnement configurable (J3 ; P1 ; MK-SF-03, L3)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-26 | Séparer génération d'hypothèses, lecture de corpus, construction des features et calcul. Port InferencePort avec fixture versionnée | Un score n'est jamais présenté comme probabilité ; le même cas et release sont rejouables. |
| PD-27 | Registre de modèles : type, version, population, horizon, couverture, features, gestion des manquants, tolérance et dépendances | Out-of-scope, insufficient_data, conflicting, model_failed observables ; aucun seuil clinique inventé. |
| PD-28 | Explication structurée : observations utilisées/exclues, dépendances, règles du protocole, sources, version, limitations | Pourquoi cette question/proposition ? Pourquoi manque-t-il une donnée ? Resultat déterministe en fixture. |
| PD-29 | Graphe d'invalidation quand résultat/observation corrigé, release retirée, modèle changé | Évaluation ancienne toujours lisible ; nouvelle évaluation idempotente, actions invalidées. |

### G — Hospital Ops et workflow configurable (J3–J4 ; P1 ; L4, MK-SF-03/04)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-30 | Définir/épingler profil Hospital Ops avec identité de procédure, versions, applicable/non applicable, rôles, états, conditions, escalades, sorties ; faire compiler une procédure fictive | Sans protocole admis, affichage non couvert ; pas de pseudo-règle d'urgence réelle. |
| PD-31 | Refactorer le moteur des 2 fiches 2.4 en lecteur déclaratif de procédure fictive versionnée ; composer plusieurs fiches sans double question | Cas actuel rejoué à l'identique ; règles déterministes, conditions et omissions expliquées. |
| PD-32 | Workflow persistant : entrée, collecte, attente réponse/revue/externe, pause, annulation, rapprochement, reprise, fin, incident | Reprise sans renvoyer ; garde de rôle, droit/délégation, révision, protocole et politique revérifiée avant action. |
| PD-33 | Tester scénarios hors couverture, données inconnues et contradictoires, plusieurs motifs, protocole retiré, issue non déterminée | Les réponses inconnues ne deviennent pas négatives ; aucune assurance de surveillance sans responsable/politique. |

### H — Ressources, coûts, planification et réservation (J2–J4 ; P0/P1 ; MK-SF-04/07, L6–L7)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-34 | Corriger le défaut reconciling/expiration avant intégration ; distinguer hold non transmis, effet possiblement émis et confirmé | Claim conservé après expiration si effet ambigu ; seule preuve de référence autorise libération/confirmation. |
| PD-35 | Référentiel site/capacité/examen/méthode/équipement/prélèvement et dates ; retrait avec impact, non effacement | Disponibilité datée et propriétaire ; composants/actes différents, pas de substitution non admise. |
| PD-36 | Stratégies finies, coûts par perspective/devise/date, délais/contraintes et inconnus ; comparer branches admissibles et afficher compromis | Coût nul distinct de manquant, priorité/inférence invariante aux prix ; statut non-optimal honnête. |
| PD-37 | Ordonnancement de plusieurs cas fictifs, deux acteurs pour dernier créneau, deux workers, expiration/annulation/réconciliation | Aucun surbooking ; preuve transactionnelle PostgreSQL réelle ; pas de solveur additionnel sans besoin mesuré. |

### I — Résultats, traitements et suivi (J3–J4 ; P1 ; L5, MK-SF-03)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-38 | Réception atomique résultat simple/panel, identité de demande, unité, valeur/finalité, date et source ; correction versions/digests | Doublon sans mutation ; même version/digest divergent rejeté ; cas correct, résultat tardif pris en charge. |
| PD-39 | Options thérapeutiques documentées et contrôles de couverture : indications, exclusions, allergies, interactions, unité, contexte ; fixtures seulement pour exécution | Donnée absente ou fournisseur en panne reste inconnue, pas de sécurité présumée ; aucune prescription implicite. |
| PD-40 | Plan de soins, attribution, échéance, tâches, résultat tardif, clôture et responsable | Clôture exige raison/preuve ; notification et résultat ne sont pas une tâche terminée ; incident si aucun responsable. |

### J — Intégration kOA et partenaires (J4 ; P1/P2 ; MK-SF-05/08, L11)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-41 | Choisir profil Kristal consommateur exact (Framework, version, namespaces, empreintes, fixtures, droits, rôle), sans présumer v6/v11 interchangeables | ADR et fixtures positives/négatives figées. |
| PD-42 | Export local déterministe du seul savoir partageable ; filtrer références imbriquées et infos de cas ; validation consommateur et reçu | Même entrée = même artefact ; ref de cas, profil incompatible ou release retirée bloquent. Export ≠ publication ≠ activation. |
| PD-43 | Double Orgo enrichi : demande, acceptation, effet, perte de réponse, recherche du reçu, tâche, résultat et réconciliation ; puis sélectionner contrat réel | Une opération ambiguë ne redevient pas succès sans preuve ; le fake est explicitement marqué. |
| PD-44 | Adapter Orgo/IK uniquement après adoption du profil exact chez les deux propriétaires ; contrat d'auth, idempotence, erreurs, reçus | Vérification bilatérale et reprise ; MediKristal ne modifie aucune table Orgo. |
| PD-45 | FHIR : sélectionner un profil et des ressources pour un parcours ciblé, mapper avec rapport de pertes et fixtures contractuelles ; pas de serveur FHIR universel à réécrire | Aller/retour sans perte critique silencieuse ; version/unité/date/identité préservées. |

### K — Sécurité, modes et confidentialité (J0–J5 ; transversal P0/P1 ; L10, MK-SF-08)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-46 | Modèle de menace : isolation tenant, identité, ségrégation des rôles, secrets, audit minimisé, tokens démo désactivés hors dev/test | Appels non autorisés tests ; refus de contournement UI et API ; révocation et revalidation. |
| PD-47 | Offline strict sans WAN ; LAN explicite, profil online_free sources autorisées et online_extended fournisseurs évalués | Observer connexions réseau ; si accidentellement bloqué, fonctions locales conservées, état explicite. |
| PD-48 | Budgets fournisseur/tenant, devis, réservation atomique, rapprochement facture, expiration politique et droits inchangés | Double tentative sur dernier budget, résultat inconnu et annulation ; aucun paiement implicite. |
| PD-49 | Gouvernance de confidentialité : consentements/finalités, minimisation, séparation dossier/corpus/analytique, logs sans PHI, politique de rétention à confirmer | Export savoir interdit toute donnée privée directe et indirecte ; retrait d'accès/contribution testé. |

### L — Qualification, exploitation et distribution (J0–J5 ; P0/P1 ; MK-SF-02/09, L12)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-50 | Qualification PostgreSQL : migrations upgrade/downgrade, concurrence, panne avant/après commit, 1 et 2 workers | États, compte claims, inbox/outbox, aucune perte committée ou duplication constatée dans la campagne. |
| PD-51 | Observabilité minimisée : âge file, incidents, réconciliation, p95/p99, taux d'erreur, capacités ; gestion de l'exploitation et accès responsable | Rapport de santé avec preuves, aucune donnée patient consignée. |
| PD-52 | Sauvegarde/restauration complète DB+blobs+corpus, migration et retour à version compatible, checksums ; charge selon profil existant | Environnement mesuré, temps de reprise et état final, critères passés/échoués. |
| PD-53 | Packaging et release engineering : manifestes, SBOM, source/wheel, Docker, configuration et documentation, LevelUpDiag indépendant | Version exacte, preuve de livraison, installation neuve ; pas de claim clinique. |

### M — Recherche et DHDP : conception du pilote (J6 ; P3)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-54 | Choisir un seul cas d'étude clinique/recherche, objectif mesurable, type de données autorisées, partenaire PME et fournisseur ; formaliser le partage des responsabilités | Périmètre choisi avec parties prenantes ; aucune donnée réelle avant autorisation. |
| PD-55 | Concevoir adaptation OHDSI/OMOP ou profil DHDP convenu, exécution au nœud, agrégats autorisés, évaluation multisite et audit de provenance | Simulation locale puis test sur nœud autorisé ; pas d'affirmation de compatibilité actuelle avec DHDP. |

### N — Qualification scientifique et cadre d'usage (J6–J7 ; P3 ; L13)

| Ticket | Travail concret | Preuve de sortie |
|---|---|---|
| PD-56 | Définir finalité, population, environnement, usages exclus, équipe de revue, règles de preuve, plan éthique/privacité/réglementaire et évaluation scientifique | Décisions documentées par responsables compétents ; preuves cliniques propres au contexte. |
| PD-57 | Si autorisé, étude contrôlée puis pilote limité, gestion des écarts, dérive, surveillance, incidents, retrait de release et changements | Décision d'autorisation applicable sur un périmètre précis ; aucun déploiement par seul PASS logiciel. |

## 5. Démonstration : scénario principal et scénario adverse

### 5.1 Présentation proposée en 10–12 minutes (données d'exercice uniquement)

| Temps indicatif | Écran / action | Ce que le public doit constater |
|---|---|---|
| 0–1 min | Accueil et capacités | MediKristal local, mode engineering et état du corpus, aucun besoin de compte IA externe. |
| 1–2 min | Nouveau recueil | Personne fictive ; sélection par zone et symptômes généraux ; intensité et réponses inconnues. |
| 2–3 min | Dossier | Même identifiant, provenance des déclarations, chronologie, rôles patient/professionnel visibles. |
| 3–4 min | Questionnaire Hospital Ops d'exercice | Questions communes et conditionnelles choisies, motif de chaque question, règle de simulation versionnée. |
| 4–5 min | Hypothèses / explication | Hypothèses explicitement fictives ; statut couverture et données manquantes ; aucune probabilité non justifiée. |
| 5–6 min | Référentiels et source | Recherche en lecture seule d'une entrée publique, code, libellé, source/version ; aucune règle de traitement déduite du libellé. |
| 6–7 min | Options d'investigation | Deux stratégies de la fixture, comparées selon délais, coût fictif et disponibilité ; décision humaine. |
| 7–8 min | Tâche et laboratoire simulés | Intention → acceptation → tâche terminée → résultat, chaque état distinct, corrélation. |
| 8–9 min | Réévaluation | Nouveau résultat, nouvelle version ; montrer pourquoi la proposition change. |
| 9–10 min | Décision signée / correction | Signature fictive, correction du résultat, décision à revoir, historique conservé. |
| 10–11 min | Savoir et preuves | Afficher version du modèle/procédure et rapport LevelUpDiag si rejoué ; partager seulement un artefact de savoir fictif si le raccord est qualifié. |
| 11–12 min | Conclusion | Limites actuelles et projet de recherche fédérée. Démonstration = ingénierie, non soin réel. |

Si l'export Kristal n'est pas prêt au jalon J1, le présenter comme une capacité non configurée ou un aperçu de contrat, jamais comme une fonctionnalité qui aurait réussi.

### 5.2 Scénario adverse indispensable

A. Introduire une réponse inconnue dans le questionnaire : le moteur affiche besoin d'information/revue.  
B. Demander un examen fictif, perdre la réponse partenaire (après effet simulé) : montrer reconciling, conserver la réservation, recharger la page, rechercher le reçu avec le même identifiant.  
C. Réimporter un résultat identique : une seule mutation ; soumettre version identique au digest divergent : rejet.  
D. Corriger un résultat après décision : ancienne décision consultable et marquée à revoir.  
E. Tenter le même cas avec un autre tenant : aucun contenu accessible.  
F. Désactiver l'index public ou réseau : consultation indisponible sans bloquer le parcours autonome.  
G. Retirer une release fictive : nouvel usage bloqué, trace historique accessible, analyse d'impact.  
H. Motif non couvert : le recueil reste utilisable, aucune invention de diagnostic ou de conduite clinique.

### 5.3 Kit de livraison démo

- Lanceur simple sur poste Windows (existant, à qualifier), commande Linux/Docker documentée.
- Fixtures et profil dédiés, reset confirmé sur la seule base démo, pas de secrets génériques en production.
- Jeu de cas de référence, assertions Playwright sur desktop+mobile, rapport HTML, captures et logs de simulation.
- Pages patient, professionnel, laboratoire, ressources, référentiel, preuve et chronologie, avec onglets et retour au dossier cohérents.
- Script narratif, fiche produit d'une page, courte vidéo de référence si le logiciel tourne, limites affichées.
- Plan B : rapport local et captures exactes de la version démontrée si la présentation en direct est indisponible. Ne jamais les présenter comme une exécution live.

## 6. Structure UX du produit final

| Surface | Parcours de travail | Critères d'acceptation |
|---|---|---|
| Patient | Accueil → identité/pseudonyme → recueil → résumé → partage autorisé → suivi | Correction, inconnu, multi-symptômes, aucune exposition d'autres dossiers. |
| Professionnel | Liste autorisée → dossier → provenance/évaluation → propositions → décision → résultat → suivi | Fraîcheur, version et pourquoi ; conflit ETag visible ; droits propres à chaque commande. |
| Infirmier/triage | Dossiers autorisés, recueil vérifié, tâches et escalade selon procédure applicable | Habilitation explicite ; aucun seuil d'urgence inventé ; responsable et limites visibles. |
| Laboratoire / partenaire | Ordres autorisés, accusés, prélèvement/statut, résultat et correction | Demande distincte de résultat ; réconciliation plutôt que double effet. |
| Administration ressources | Sites, types d'actes, machines, capacité, coûts, états et retrait | Fraîcheur, propriétaire, devise, portée du coût ; impact des retraits. |
| Scientifique | Sources, mapping candidat, assertions, preuve, contribution, diff, revue, release, retrait | Droits de revue/publication distincts ; IA sans autorité de promotion. |
| Exploitation | Jobs, incidents, preuves, reprises, sauvegarde, audit, capacités | Aucune donnée patient inutile ; actions de reprise bornées et enregistrées. |
| API / IA / lecteurs | Connaissances et explications par référence, commandes autorisées, suivi | Stable, versionné, compatible offline, refus clairs et provenance. |

Ne pas construire huit applications indépendantes : d'abord une navigation par rôle et surfaces cohérentes sur le même noyau. Les écrans arrivent avec leur tranche persistée et leur acceptation, jamais seulement des maquettes.

## 7. Modèle cible : six espaces d'autorité applicatifs

| Espace | Objets principaux (conceptuels, utiliser les contrats existants) | Règles |
|---|---|---|
| Dossier privé | EpisodeIntake/ClinicalCase, CaseAccess, Observation, ResultReceipt, revision, consent | Source individuelle, historique append-only, permissions, aucun export par voie de savoir. |
| Corpus | Source, blob, SourceSnapshot, Concept, Assertion, Evidence, Model, Protocol, KnowledgeRelease | Version, droits, provenance, identités, preuve et état d'admission. |
| Évaluation | Evaluation, feature snapshot, rationale, ActionProposal | Épingler case revision, modèle, release, politique ; stale et abstenir. |
| Opérations | WorkflowRun, Order, Booking, ReservationClaim, IntegrationOperation, outbox/inbox | État durable, corrélation, réserve, reçus, rapprochement. |
| Suivi/coordination | CarePlan, FollowUpTask, intervention receipt, décision versionnée | Échéance et responsable ; preuve de clôture ; pas d'ordonnance implicite. |
| Analyse / contribution | Projection autorisée minimisée, issue vérifiée, Agrégats, Contribution, Review | Accès/finalité propres, vérificateur distinct, pas d'apprentissage auto-promu, retrait traçable. |

Ces espaces sont des responsabilités dans le monolithe modulaire. Ils ne prescrivent pas de tables/services nouveaux ; réutiliser Entity et EntityRevision quand approprié, confirmer par ADR tout changement structurel nécessaire.

## 8. Connaissances, protocoles, calcul et IA : ne pas confondre les niveaux

1. **Code terminologique** : concept, vocabulaire/version, langue, relations terminologiques. La recherche d'un code ne signifie pas qu'une maladie est présente.
2. **Assertion** : relation contextualisée entre concepts, type, source, preuves, contradictions, portée et revue.
3. **Modèle** : méthode de calcul, population, paramètres, gestion des manquants, calibration et version ; aucun chiffre plausible synthétisé pour une maladie réelle.
4. **Protocole** : procédure applicable, questions, branches, autorisations, exclusions, conditions d'arrêt et raisons.
5. **Évaluation d'un cas** : référence à la révision privée, observations et versions admises, limitations.
6. **Stratégie** : compare les actions admissibles, coûts, délais et capacité, sous contraintes ; pas de changement du diagnostic dû au coût.
7. **Décision / exécution** : acteur compétent et droits, commande et reçu, historique et suivi.
8. **Assistance IA** : extraction/chercheur, recherche sémantique, explication ; ses suggestions restent candidates. Pas de sortie clinique autonome, pas de publication automatique, pas de données sensibles transmises sans autorisation.

Un graphe médical incomplet reste utile pour recherche et simulation. Sa valeur dépend de la qualité de la provenance et des contrôles de couverture, pas du nombre de nœuds.

## 9. kOA : raccords par priorité, propriétaires et limites

| Système | Rôle proposé dans MediKristal | Sens / frontière | Priorité |
|---|---|---|---|
| Kristal / Framework / Authoring Kit | Échange d'artefacts de connaissances gouvernés | Release locale → export validé selon profil épinglé ; owner du format garde ses règles | 1 après corpus minimal |
| LevelUpDiag-MediKristal | Examiner code, contrats, version, reproductibilité et livraison exacts | Lecture seule, preuves ; pas d'autorité médicale | Dès J0 |
| Orgo | Orchestration des tâches externes et suivi opérationnel | Commande/qualification bilatérale/reçus ; aucune écriture base Orgo | Double dès démo, raccord réel plus tard |
| Interaction Kernel | Enveloppes/contrats interopérables | Seulement profils explicitement adoptés ; aucun transfert d'autorité | Avec Orgo/satellite choisi |
| Daat | Interopérabilité externe éventuelle, mapping sous politique | C0 indique qu'aucune connexion Daat n'est active au 12 décembre ; pas de dépendance interne imposée | À décider si besoin |
| Skope / EncyK / Médiathèque | Acquisition et conservation de sources et provenance | Recherche et custody ≠ assertion validée ; contrats à adopter | Après stabilisation ingestion locale |
| SenTient / SemantiK Architect | Réconciliation sémantique candidate et rendu fidèle | Identité/validation séparées ; ambiguïtés et limites préservées | Extension facultative |
| Konstellation | Navigation et consultation du savoir selon profil compatible | Lecture/projection ; pas d'écriture clinique | Après export/lecteur |
| kOA-Linux / Koali Spaces | Admission, hébergement, composition de l'interface | Présentation ≠ activation de corpus ; hébergement ≠ autorité clinique | Extension facultative |
| Konfid et mécanismes de confiance | Sécurité selon contrat vérifié | Ne remplace pas l'habilitation locale aux patients | Selon profil choisi |
| Konnaxion / UCKK / Ékole | Collaboration et diffusion de contenus partageables | Pas de dossier individuel ; revue scientifique et admission restent explicites | Après gouvernance et droits |

La qualification Konnaxion↔Orgo existante dans le snapshot kOA n'est pas une preuve MediKristal↔Orgo. Les interfaces, contrats et profils satellites sont à épingler au moment du ticket. Pas de changement C0 automatique, pas de déploiement global obligatoire.

## 10. Plan de qualification et définition du « terminé »

### 10.1 Campagnes

| Campagne | Mesure / tests attendus |
|---|---|
| C0 — Intégrité | Dépendances, fichiers/manifeste, actifs source/packagés, SBOM, version, signatures si prévues, provenance. |
| C1 — Contrats | Génération, JSON schema/OpenAPI, parité runtime, exemples, routes v1 et surfaces v2 distinctes, erreurs. |
| C2 — Métier | Cas, observations, corrections, évaluations, publications, workflows, coûts, options, refus et état inconnu. |
| C3 — Sécurité | Cloisonnement, grants, ETag, idempotence, interdiction profile réel/test, minimisation, accès directs. Audit des risques supply chain et injection d'entrées. |
| C4 — PostgreSQL/concurrence | Deux sessions/processus et workers ; course sur dernier claim, reprise inbox/outbox, panne après commit, réponses ambiguës, restauration. |
| C5 — Réseau/interop | Offline WAN réellement bloqué/observé ; perte de réponse simulée ; exact profil consommateur Kristal, Orgo ou FHIR testé séparément. |
| C6 — Interface | Parcours desktop/mobile, clavier, navigation profonde, reprise après rechargement, états d'erreur et permissions. |
| C7 — Exploitation | Charge, temps de démarrage, sauvegarde/restauration, incidents, rollback, installation neuve du paquet. |
| C8 — Diagnostic indépendant | LevelUpDiag cible révision exacte ; statuts PASS/WARN/FAIL/BLOCKED/SKIP/PARTIAL non confondus. |
| C9 — Scientifique/clinique (externe) | Étude et validation par finalité, population, données et cadre d'usage ; non incluse dans C0–C8. |

Le profil de qualification déjà écrit propose une machine 4 vCPU/8 Gio, PostgreSQL 16, 1 000 cas/20 000 observations/10 000 objets synthétiques, 10 utilisateurs simulés, p95 lecture 500 ms et mutation 1 s, évaluation 2 s, restauration ≤ 30 min, et cible de couverture ≥ 90 %. Ce sont des critères d'ingénierie **proposés**, à mesurer sur l'environnement retenu, pas des garanties. Conserver le résultat brut même en cas d'échec et ne modifier un seuil que par décision motivée. Ne pas chercher à gonfler la couverture par tests sans valeur.

### 10.2 Définition de done d'un ticket

- Exigences MK et AT rattachées ; périmètre et critère sortant explicites.
- Code, contrat propriétaire et migration (si nécessaire) alignés, contraintes et permission serveur vérifiées.
- Tests de comportement, erreur, révision/reprise pour toute mutation ; traces minimisées et versions.
- Preuves sur une révision exacte, commande, environnement, entrée, attendu, observé, verdict et limites.
- API et UI reflètent les mêmes états ; absence de connecteur ou preuve reste visible.
- Manifestes et documentation à jour, aucune régression non déclarée, branche examinable et retour arrière possible.
- Qualification logicielle ne modifie aucun niveau d'usage clinique. Les éléments non exécutés restent NOT_RUN/BLOCKED.

## 11. Correspondance avec les 32 exigences MK

Cette matrice donne le chantier principal et la preuve de sortie à obtenir ; elle ne déclare aucune exigence qualifiée à ce jour.

| Exigence | Lot PD | Gate essentielle |
|---|---|---|
| MK-001 Autonomie | A, B, K | AT-001 : parcours hors WAN et sans kOA. |
| MK-002 Modes | K | AT-002 : changement de mode borné et sans fournisseur implicite. |
| MK-003 Utilisateurs | B, C | AT-003 : droits par rôle/cas et surfaces adaptées. |
| MK-004 Sources | D, E | AT-004 : version source ancienne retrouvable. |
| MK-005 Sémantique | D, E | AT-005 : mapping partiel distinct de l'équivalence. |
| MK-006 Probabilités | F | AT-006 : score ≠ %, oracle synthétique. |
| MK-007 Réévaluation | C, F, I | AT-007 : correction, invalidation et historique. |
| MK-008 Information | G, H | AT-008 : actions admissibles et comparaison. |
| MK-009 Coûts | H | AT-009 : inconnu ≠ zéro, perspectives distinctes. |
| MK-010 Ressources | H, J, L | AT-010 : dernier créneau, reçu après timeout. |
| MK-011 Traitements | I | AT-011 : contrôle incomplet et aucune prescription implicite. |
| MK-012 Contributions | E | AT-012 : contribution ne change pas actif. |
| MK-013 Interop | J | AT-013 : profil partenaire, aller-retour et pertes. |
| MK-014 Kristal | E, J | AT-014 : export exact de savoir sans dossier. |
| MK-015 Confidentialité | C, K | AT-015 : isolation, aucune fuite par identifiant. |
| MK-016 Reproductibilité | A, F, L | AT-016 : entrées et versions figées, digest. |
| MK-017 Paiement | K | AT-017 : budget atomique et réconciliation. |
| MK-018 Pas de faux succès | B, F, G, J | AT-018 : non couvert et insufficient_data. |
| MK-019 Qualification par niveau | A, L, N | AT-019 : PASS software ne modifie jamais usage clinique. |
| MK-020 Remplaçabilité | A, J | AT-020 : substitution par port et fixture. |
| MK-021 Catalogue | D, H | AT-021 : acte/composants distincts, pas de cycles. |
| MK-022 Équité | H | AT-022 : prix sans effet sur priorité/inférence. |
| MK-023 Droits indépendants | C, K | AT-023 : paiement ne confère aucun droit clinique. |
| MK-024 Révocation | E, F | AT-024 : retrait bloque nouveaux usages, traces restent. |
| MK-025 API | C, E, J | AT-025 : consommateur sans UI, droits par surface. |
| MK-026 Optimisation | H | AT-026 : branches finies, inconnus et timeout. |
| MK-027 Automatisation | G, H, J, L | AT-027 : reprise outbox, révocation avant envoi. |
| MK-028 Suivi | I | AT-028 : résultat tardif, responsabilité et preuve. |
| MK-029 Catalogues admin | H | AT-029 : retrait et impact sur réservations. |
| MK-030 Imports | D | AT-030 : format altéré en quarantaine, actif intact. |
| MK-031 UI état réel | B, C, H | AT-031 : rechargement retrouve reconciling sans renvoi. |
| MK-032 Traçabilité | A, L | AT-032 : matrice/contrat incohérents déclenchent échec. |

## 12. Organisation du travail pour un développeur seul avec IA

### 12.1 Ordonnancement recommandé

- **File active :** un seul ticket de développement principal à la fois ; le reste est backlog. Les tâches de vérification peuvent s'exécuter séparément sur copie isolée.
- **Avant chaque lot :** sélectionner un écart réellement observé, lire AGENTS et chapitres propriétaires, conserver les contrats, décider version/test/rollback.
- **Cycle :** baseline → test de régression qui reproduit le défaut → implémentation minimale → validation métier → UI → preuve → documentation → commit/paquet après autorisation.
- **Fin de chaque jalon :** démo rejouable et état des capacités ; pas de saut vers 20 systèmes satellites.
- **Tri quotidien :** P0 preuve/sécurité/démo, P1 complet, P2 facultatif, P3 partenaire.
- **Temps :** dimensionner après une première exécution fraîche. Les tickets packaging et environnement peuvent demander plus de temps que le code ; les validations externes ne se planifient pas comme une fonction Python. Pas d'estimation ferme en jours sans capacité et environnement confirmés.

### 12.2 Prochaines dix sessions concrètes (ordre, pas durée)

1. Copier exclusivement 2.4, enregistrer l'empreinte, identifier le vrai repo de départ et le commit si disponible. Restaurer le verrou exact. Récupérer ZmartZnap correct ou isoler le blocage.
2. Examiner CI et Makefile, réinstaller en environnement isolé conforme aux versions, exécuter baseline/validation/LevelUpDiag. Produire registre PD-04 des échecs et limitations.
3. Premier bug métier : reproduction reconciling + expiration ; corriger et tester état/claim/reçu. Revalider les scénarios liés.
4. Lancer le profil local 2.4, vérifier accueil, motif inconnu, parcours fictif, et navigation ; trier erreurs applicatives de l'intégration indisponible.
5. Rejouer Playwright existant (desktop/mobile), corriger résultats réels, conserver captures et journaux.
6. Améliorer la fiche d'épisode et navigation : état durable, explication, chronologie, correction, visibilité et accessibilité. Ne pas changer les contrats sans nécessité.
7. Tester le lecteur de référentiels local avec petite fixture, puis index réel en lecture seule si montage autorisé. Montrer provenance et limites.
8. Ajouter scénario adverse : perte de réponse, révision, refus de rôle, résultat tardif et absence d'index, avec preuves. Ne pas remplacer partenaire simulé par un stub de succès.
9. Campagne de démo 2.5 en environnement propre : aucune sortie WAN, temps de présentation, rapport de capacités, dossier de preuve.
10. Stabiliser les notes de release 2.5 et décider ADR du corpus déclaratif (premier jeu de données synthétique, export Kristal retenu et convergence v1/v2). Passer au chantier C/D/E/F.

Si l'environnement d'exécution bloque, le premier résultat doit être un rapport BLOCKED précis et les adaptations du projet doivent rester sur une copie à part. Reprendre les preuves sur le poste du propriétaire.

## 13. Risques et décisions à documenter

| Risque | Gravité technique | Réponse |
|---|---|---|
| Confondre version du produit et API/profil | Élevée | Matrice versions, compatibilité, snapshots et notes de release. |
| Socle archive incomplet | Élevée | Restaurer lock exact, récupérer le bon ZmartZnap, aucune reconstruction non prouvée. |
| Évaluation/graphes v1 et ateliers v2 divergents | Élevée | Cartographie et ADR, services communs sans migration destructrice. |
| Droit source / réutilisation non vérifié | Élevée | Registre licences, données sous contrôle, aucun contenu auto-publié. |
| Vaste référentiel pris pour une base de décision validée | Critique pour usage | Étiqueter niveaux terminologie/assertion/modèle/protocole et preuve. |
| Libération de claim ambigu et double effet | Élevée | Test de non-régression, reçus corrélés, worker et PostgreSQL réels. |
| Surconfiance de l'IA | Élevée | Optionnel, lecture et candidats, gardes/politique et reviewer compétent. |
| Patient dans une projection partageable | Critique | Séparation et allowlist, tests références imbriquées, journalisation minimale. |
| Confusion démo / usage clinique | Critique | Profil engineering, avertissement visuel, test de refus, limites dans pitch. |
| Effondrement de périmètre solo | Élevée | Une tranche verticale, modules derrière ports, pas de réécriture kOA entière. |
| Performance de l'index volumineux | À mesurer | Reader read-only, pagination/bornes, benchmark avant nouveau moteur. |
| Dépendance à partenaires/financement | Externe | Autonomie démontrable ; dossiers, essais et partenaires ensuite. |

**Décisions proposées à valider au moment opportun** : 2.4 propriétaire exact ; convention branche 2.5 ; premier profil Kristal consommateur ; stratégie v1/v2 ; corpus minimal synthétique admis ; format de package de procédure Hospital Ops ; profil de test PostgreSQL ; droits de distribution des sources ; premier cas d'étude réel et partenaire. Ne pas choisir silencieusement une licence, un profil clinique, un seuil médical ni un usage réglementaire.

## 14. Dossier de présentation à des partenaires

Livrer, après la démo réellement rejouée :
- Une fiche d'une page : problème, proposition de valeur, architecture propriétaire, réalisation exacte, limites et besoin de collaboration.
- Une courte vidéo du parcours fictif et un rapport présentant la version exacte et les étapes exécutées.
- Une matrice des compétences nécessaires (développement, recherche, clinique, ingénierie de données, sécurité, gouvernance).
- Une proposition de recherche ciblée : vérifier l'explicabilité et la reproductibilité d'une procédure par données autorisées en environnement fédéré. Les références médicales publiques sont un atout terminologique, pas une cohorte de patients.
- Un plan d'intégration DHDP proposé et à vérifier techniquement : données harmonisées sous profil adopté, calcul au nœud, résultats agrégés autorisés, audit, partenariat. Aucun accès ou déploiement DHDP n'est prouvé.
- Le dossier de financement/partenariat est distinct de la licence et de la propriété du code. Ne pas conclure automatiquement que l'auteur indépendant peut obtenir une subvention directement ; faire confirmer l'admissibilité et les modalités de consortium par le programme.

## 15. Première porte de sortie : checklist MediKristal 2.5-démo

- [ ] Révision/source exacte, manifeste et lock vérifiés ou écarts documentés.
- [ ] Installation locale répétable en profil engineering, sans WAN ni compte extérieur.
- [ ] Suite applicative et Playwright exécutés ou blocages enregistrés ; rapport LevelUpDiag exact.
- [ ] Parcours foyer fictif : recueil → questionnaire → hypothèses limitées → options → autorisation → tâche → résultats → décision → correction → suivi.
- [ ] Parcours adverses : inconnu/non couvert, refus d'accès, ambiguïté/reprise, correction, doublon, absence index.
- [ ] Recherche de référentiels sourcée, droits et limites documentés, aucune détermination clinique réelle.
- [ ] Navigation mobile/desktop, visibilité de l'état durable, erreurs honnêtes, même dossier de bout en bout.
- [ ] Captures/vidéo et dossier de présentation provenant d'une exécution réelle sur version identifiée.
- [ ] Fonctionnalités partenaires non configurées clairement annoncées ; aucune promesse clinique.
- [ ] Feuille de route vers J2/J3 mise à jour selon les résultats et non un pourcentage subjectif de finition.

---

**Conclusion.** Une démo réussie n'exige pas la médecine universelle, la finition de kOA ou un hôpital connecté. Elle exige une boucle autonome vérifiable et une architecture capable de montrer ce qui fonctionne, ce qui manque et pourquoi. Le produit d'ingénierie final se construit ensuite par fermeture mesurée des 32 exigences et de leurs portes de sortie. La qualification clinique reste une étape séparée, à périmètre et environnement déterminés.
