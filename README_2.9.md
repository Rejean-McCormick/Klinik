> Engineering design description; previous observations are not validation of the current checkout.

# Klinik 2.9 — Inventaire et ponts massifs de corpus

Le module `scripts/bridge_medical_corpora.py` transforme les référentiels existants en candidats Kristal natifs **en une campagne automatique**. Il réutilise l'index et la projection 2.6 (lecture seule), ainsi que l'assemblage medi-connaissances existant (ARK-15), sans introduire une nouvelle autorité d'identité.

## Contrat de traitement

1. Inventorier les racines explicites, reçus et fichiers reconnus par nom ; contrôler les empreintes, regrouper les copies identiques, distinguer les éditions et afficher les familles documentées mais non disponibles ou sans profil d'import.
2. Vérifier l'index épinglé et la projection ; recalculer les occurrences à partir de chaque enregistrement source et contrôler la correspondance exacte.
3. Former cinq candidats indépendants, par famille et empreinte de l'index : CIM-11, DPD, HPO, Orphadata, RxNorm. Les identités KQ/KP/KA/KS provisoires appartiennent à leur namespace ; une même chaîne source dans deux contextes n'établit pas une équivalence.
4. Enregistrer six artefacts par workspace : registre d'identité, graphe, catalogue de dictionnaire, crosswalk externe, attributions sources et ensembles d'enregistrements. Les catalogues et crosswalks réels ne comportent aucune couche ou correspondance admise. Les libellés, attributs, relations non projetées et autres champs demeurent accessibles dans l'index exact, référencés par source, type, plage, nombre et empreinte.
5. Avec `--author`, exécuter automatiquement les outils épinglés : init, classify, add-source, register-artifact, enable-v11, check-v11, check, build-v9, qualify-v11. Reçus et journaux par source ; aucune publication, activation, qualification scientifique ou droit de redistribution. Les builds réussis sont recontrôlés au redémarrage ; les tentatives partielles restent isolées. Une erreur retourne un code non nul après la campagne des autres sources.
6. Dans Studio, voir les dispositions, les états des ponts et les attributions pour une identité source exacte. Les graphes de référence ne remplacent jamais le corpus de simulation et ne sont pas lus par les modèles de décision.

## Couverture de l'index observé

| Source | Lignes indexées | Occurrences projetées | Identités contextualisées |
|---|---:|---:|---:|
| CIM-11 | 74 248 | 73 935 | 42 939 |
| DPD | 354 638 | 354 638 | 120 922 |
| HPO | 307 133 | 311 087 | 33 362 |
| Orphadata | 8 714 | 233 328 | 13 115 |
| RxNorm | 6 226 991 | 553 970 | 82 773 |
| Total | 6 971 724 | 1 526 958 | 293 111 |

Les occurrences ne sont pas des preuves indépendantes et les identités ne forment pas un total dédoublonné intersources. Couverture des lignes : 1 297 797 lignes avec relations projetées, 906 termes sans relation, 247 388 lignes lexicales RxNorm, 2 040 972 relations RxNorm hors profil projeté, 3 384 661 attributs RxNorm. Chaque ligne est comptée une seule fois dans une disposition et reste référencée sans fabriquer d'assertion. Les signes NOT, aspects, statuts historiques et qualifiers sources sont conservés.

Les autres familles de la documentation restent dans l'inventaire. Un fichier trouvé mais sans profil d'import n'est pas intégré automatiquement ; des contrats/parseurs additionnels sont requis. Les versions nouvelles ne remplacent pas automatiquement l'index épinglé. Aucun téléchargement ni nouvelle collecte automatique.

## Commande

`python scripts/bridge_medical_corpora.py --index INDEX --projection PROJECTION --sha256 HASH --data-root CORPUS --output SORTIE --author --kit KIT --framework FRAMEWORK --pack PACK`

Plusieurs `--data-root` sont possibles ; `--inventory-only` fait le bilan sans préparer les graphes. Sans l'une ou l'autre option, la préparation seule est réalisée. Les outils doivent correspondre aux versions contrôlées dans le module. L'espace de sortie est séparé des entrées ; prévoir plusieurs gigaoctets libres et du temps de calcul. Un verrou conservé après arrêt brutal doit être retiré uniquement après vérification qu'aucun processus n'utilise la sortie.

Pour le Studio : ajouter `--corpus-bridge-root SORTIE` au lanceur `scripts/demo/run_local.py`. API v2 : GET /api/v2/studio/corpus-bridges et GET /api/v2/studio/corpus-bridges/attributions?code=CODE. Contrats métier v1 et dépendances inchangés.

## Qualification

Voir le registre `docs/ETAT_QUALIFICATION.md` et les preuves agrégées the retired engineering observations (new qualification required). Les fichiers réels des référentiels, artefacts natifs médicaux et index dérivés ne sont pas redistribués dans la livraison.

## Mise à jour visuelle Facet

[Interface Facet](docs/FACET_UI_2_9.md) : quatre surfaces harmonisées, logo fourni et thèmes clair/sombre. Réutilisation des ponts existants sans reconstruction.
