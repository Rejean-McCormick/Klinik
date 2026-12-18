# Klinik 2.9.1rc1 — correction de qualification

## Périmètre

Mise à jour du candidat consolidé 2.9.0rc1, dont le manifeste source est
`b36082eb4bc7c6b52e8aea98687c4f3cf861f9e4736029fb8854e1c38ae90aec`.
Le dossier candidat voisin réutilise en lecture seule ReferenceData, les cinq
ponts natifs, Pathos et les outils Kristal existants. Aucun réimport, nouveau canon,
admission clinique, changement de schéma, migration ni publication.
Le numéro du paquet d'ingénierie devient 2.9.1rc1; les routes et la version
du contrat API historique (0.2.0) sont inchangées.

## Observation précédente — campagne Windows du 17 décembre 2026 (heure locale)

LevelUpDiag 1.4.0, run 20261218T013137Z-303c8d11: 15 PASS, 5 WARN, 3 FAIL.
180 tests applicatifs exécutés sans échec; couverture brute globale 88,1526 %,
API 86,5025 %. Seuil exigé global: 90 %, inchangé. Les cinq ponts et les 56
sources étaient réconciliés, les 4 693 fichiers d'archives historiques vérifiés.
Ces constats ne qualifient pas la génération 2.9.1rc1.

## Correctifs

- L0 / MK-001, MK-014, MK-023 : encodage UTF-8 et LF explicites, ordonnancement
  des fichiers par chemin relatif POSIX, génération documentaire stable,
  manifeste et SBOM synchronisés. Le validateur ne modifie pas les fichiers
  d'une livraison pendant une qualification indépendante.
- L0 / L12 : construction du paquet installable dans une zone de travail, avec
  le backend setuptools/wheel épinglé; inclusion de episode_pathway.json et
  vérification indépendante des sources Python et assets JSON de la roue.
- L2 / MK-004, MK-005, MK-012 : vérification des archives historiques disponibles
  sur le poste propriétaire. Les deux descripteurs sans nombre d'entrées ne
  sont résolus que par les ZIP originaux conformes aux tailles et SHA-256
  enregistrés; le nombre calculé est conservé dans le rapport indépendant.
  Si les originaux sont absents, MK50 reste FAIL; aucune attestation inventée.
- L12 / tests : disposition explicite du moteur SQLite de test, fermeture des
  connexions SQLite de fixtures après commit/rollback, comme requis sous Windows.
- L1–L8 / MK-003, MK-006, MK-007, MK-009, MK-010, MK-012, MK-017, MK-027 :
  25 nouveaux tests négatifs et positifs de frontières d'ingénierie, recueil
  fictif, connaissances, sécurité, import, intégrité, budget et réconciliation.
  Inventaire attendu 205 tests Python (180 + 25) et six JS. La couverture n'est
  pas présumée; le diagnostic réexécute pytest-cov et conserve la liste des
  lignes non couvertes par module. Pas de baisse du seuil ni d'exclusion ajoutée.
- Hospital Ops : recherche locale non destructive des emplacements candidats.
  La présence d'un dossier ne prouve pas sa propriété ni la migration des
  références. L'archivage définitif reste une décision du propriétaire.

## Qualification restante

Sur le poste de préparation, exécuter la génération et l'intégrité, les tests
autonomes et la suite du diagnostic, puis sur Windows exécuter les 205 tests,
six tests JS, campagne complète, vérification des ZIP sources, build de roue
avec les outils verrouillés et mesure de couverture. Les preuves précédentes
restent datées. Voir aussi [frontière de qualification](FINAL_SYSTEM_ENGINEERING_BOUNDARY.md)
et [consolidation](CONSOLIDATION.md). Aucun système patient n'est autorisé,
ni aucune suppression de MediKristal.
