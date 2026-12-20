> Engineering design description; previous observations are not validation of the current checkout.

# Observation Windows postérieure — 17 décembre 2026

Le rapport transmis par le propriétaire indique `native_builds_complete`, cinq ponts à l’état `native_build_verified` (CIM-11, DPD, HPO, Orphadata et RxNorm), 6 971 724 lignes sources et 1 526 958 occurrences. Les 11 fichiers bruts sont signalés vérifiés et aucune duplication de contenu n’est signalée. Voir la preuve agrégée communiquée (new qualification required). Il s’agit d’une observation déclarée du programme, sans exécution indépendante du contrôle MK45 final dans cet environnement. Pas de publication, d’activation ni d’admission clinique.

Le lot [de présentation Facet](FACET_UI_2_9.md) conserve les mêmes API et les mêmes états, sans reconstruire les corpus. Les validations statiques de ce lot sont séparées de la campagne applicative historique ci-dessous.

---

# Complément de qualification — logiciel 2.9.0

Préparation exhaustive sur l'index local observé : 6 971 724 lignes, 1 526 958 occurrences vérifiées contre l'index, cinq candidats natifs et 293 111 attributions contextualisées. Onze fichiers indexés ; quatre charges utiles brutes disponibles dans l'instantané de travail, les autres doivent être inventoriées sur l'installation propriétaire. Aucune admission clinique et aucun droit de redistribution affirmé. Les lignes non projetées restent référencées avec disposition explicite.

Le vrai Kit, le Framework et l'Integration Pack ont qualifié les cinq builds sur des fixtures bornées. La qualification intégrale des graphes réels est une campagne distincte et coûteuse : au moment de la preuve, le build v9 CIM-11 avait été produit, mais la qualification de tous les graphes massifs n'était pas observée. Le lanceur automatise cette campagne et conserve les reçus/échecs ; ne pas présenter un candidat préparé comme un build qualifié.

132 tests applicatifs réussis (1 avertissement), 6 requêtes HTTP conformes sur les données observées, dont l'état du pont et la recherche exacte d'attributions. Installation Windows et inspection visuelle du navigateur à effectuer. Pas de mutation des contrats métier v1, du lock ou de la projection originale.

Voir [README 2.9](../README_2.9.md) et the retired engineering observations (new qualification required).

---

# Complément de qualification — logiciel 2.8.0

Référence de conception 3.0 inchangée. Build d'exercice du vrai Kit avec
sept Logical Artifacts ; couverture directe huit sur huit en fr-CA et en-CA,
Framework draft.4 et Integration Pack vérifiés ; KristalDiag v9 State Reader
14 PASS. La campagne locale réelle (index et projection d'origine) a exercé
48 requêtes HTTP conformes aux résultats attendus, y compris refus attendus,
cycle de release local, handoff bloqué, épisode fictif corrigé et abstention.
Aucune redistribution, qualification clinique ni activation native.
La 2.7 précédente a été installée sous Windows par son propriétaire, avec
le même engagement du State Snapshot qu'en environnement d'ingénierie.
Les essais Windows et navigateur de la nouvelle version restent séparés.
Les tests applicatifs de cette version : 127 réussis, une dépréciation de dépendance. Les contrats v1 et le lock restent identiques. La couverture de preuve inclut deux builds natifs indépendants.

Voir [README 2.8](../README_2.8.md) et the retired engineering observations (new qualification required) pour les preuves exactes.

---

# Complément de qualification — logiciel 2.7.0

La référence finale 3.0 est inchangée en tant que conception. Ce lot avance le raccordement sans conclure à la réalisation complète du système.

- **120 tests applicatifs réussis**, incluant les 112 précédents ; aucune migration métier. Validation documentaire : 297 contrôles réussis, 0 échec.
- Workspace d'exercice neuf, enregistré par le vrai Kit, 5 Logical Artifacts et State Snapshot v9. Qualification locale Kit/Framework v11 draft.4 vraie, couverture de référence concordante ; lecture Integration Pack vérifiée fr-CA/en-CA.
- KristalDiag 1.0.0-alpha.4 : 14 niveaux PASS pour le build v9, profil V9-State-Reader. Ce n'est pas une qualification indépendante v11.
- 18 requêtes HTTP réussies sur le serveur avec projection réelle et état d'exercice : 17 HTTP 200, une création HTTP 201. Dossier de revue technique créé depuis 5 occurrences réelles, reçu durable accepté, aucune admission.
- La projection 2.6 et le référentiel sont réutilisés en lecture seule. Aucun nouveau registre d'identités réel ; aucune qualification clinique, publication de savoir réel ou activation native.

Voir [README 2.7](../README_2.7.md), tests (new qualification required), HTTP (new qualification required), KristalDiag (new qualification required) et la preuve de qualification Kit dans the retired engineering observations (new qualification required). La campagne Windows installée et les tests de navigateur restent distincts.

---

# État constaté et qualification — baseline Klinik 2.6

**Date : 17 décembre 2026.** Ce dossier s'oppose explicitement à toute interprétation de la documentation du système final comme un constat de réalisation. Le logiciel de référence reste 2.6.0, contrat métier v1 0.2.0 et Studio v2. La révision documentaire 3.0 ne change aucune route, aucun schéma généré, aucun code exécutable, contrat externe ou donnée.

## Preuves constatées

- Installation Windows confirmée par le journal fourni : SHA-256 du paquet et du référentiel vérifiés, serveur 8007 lancé, Studio et routes principales HTTP 200. Le cache local affiche 1 526 958 occurrences de relations et `clinical_admission: false`. Le référentiel de 2 397 794 304 octets reste inchangé.
- Campagne 2.6 du précédent paquet : 112 tests applicatifs passés (une dépréciation de dépendance), 249 contrôles documentaires passés, 13 requêtes HTTP réussies, contrôle d'intégrité du ZIP et de son contenu. Résultats liés au paquet de référence, pas aux fonctionnalités décrites pour le produit final. Voir pytest (new qualification required), HTTP (new qualification required), validation documentaire (new qualification required).
- Projection publique de cinq sources ; compteurs et empreinte (new qualification required). Les 1 526 958 occurrences incluent traductions et répétitions. RxNorm : CUI-CUI uniquement ; attributs et relations non projetés demeurent distincts. L'index n'est pas un canon médical ni une preuve indépendante.
- Export candidat natif v11 : check (new qualification required) et lecture (new qualification required) du véritable Integration Pack, Framework 11.0.0-draft.4. Il s'agit uniquement de la fixture synthétique ; identités provisoires, crosswalk et catalogue lexical sans entrées, sidecar médical non canonique. Aucune inscription dans le Kit ni qualification KristalDiag n'est prouvée.

## Écarts entre baseline et système final

| Fonction | État matériellement démontré | Preuve restante |
|---|---|---|
| Sources et projection | Référentiels HPO, Orpha, CIM-11, DPD, RxNorm locaux, exploration lecture seule | Versions/droits et couverture des connecteurs additionnels ; résolution revue des identités. |
| Assemblages Arketype | `medi-connaissances` et `dossier-medical` présents dans le snapshot 1.6.0 | Instance, conventions d'autorité et contrats logiques finalisés. Aucun nouvel archétype requis. |
| Graphe Kristal | Candidat synthétique conforme à la surface de lecture testée | Canon gouverné réel, registre attribué, couches lexicales revues, handoff et transaction de registration. |
| Revue et publication | Workflow local d'ingénierie Klinik testé sur fixtures | Revue scientifique réelle, publication Kristal indépendante, réception et admission locale ; aucune promotion automatique. |
| Inférence et protocoles | Noyau et parcours synthétiques, résultats d'exercice | Corpus de modèles et protocoles validés, couverture et qualification indépendante par population et usage. |
| Parcours et opérations | Recueil unifié et simulation testée ; aucun partenaire réel impliqué | Intégrations contractuelles, concurrence PostgreSQL, restauration et qualification des sites. |
| Exploitation | Lancement Windows loopback ; harnais de tests local | Campagnes d'exploitation, sécurité, confidentialité et performance en conditions prévues. |
| Usage clinique | Non admis | Autorités, droits, études et autorisations applicables ; aucun résultat technique ne suffit. |

## Frontière de décision

Aucune validation technique ne vaut autorisation clinique, permission de publication ou confirmation d'effet distant. Les partenaires et propriétaires compétents fixent les droits, niveaux d'usage, populations, modèles, stratégies et déploiements. Le développement technique avance sur données fictives. Les contrats exécutables v1 et l'API Studio existante restent les autorités sur les comportements déjà exposés. Les nouveaux objets de la documentation du système final décrivent une cible contractuelle ; ils ne sont pas des endpoints ou des formats homologués.

Voir [architecture finale](SYSTEME_FINAL.md), [frontière de qualification](FINAL_SYSTEM_ENGINEERING_BOUNDARY.md) et [historique du 27 novembre](ETAT_2026-11-27.md).
