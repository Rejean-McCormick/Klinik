> Engineering design description; previous observations are not validation of the current checkout.

# Klinik 2.6.0 — projection sémantique, démonstration hors ligne

Cette livraison complète s'installe à côté de 2.5. Elle ne modifie pas les bases existantes.
Le corpus clinique est **toujours synthétique**. Les référentiels sont publics, locaux et
explorables uniquement ; aucune fréquence source ne devient une probabilité. Le serveur est
limité à loopback dans le lanceur. Aucun patient réel.

## Mise en place

Réutiliser l'interpréteur et les dépendances verrouillées de 2.5. Le nouveau lanceur utilise le
code source 2.6 via PYTHONPATH, ainsi qu'une base d'épisodes synthétiques indépendante.
Aucune migration de dossiers de simulation ni écriture dans le dépôt Windows d'origine.

```
python scripts/demo/build_reference_projection.py --index <index-source.sqlite3> --out .local/reference-projection.sqlite --sha256 <empreinte-source>
python tools/check_delivery_integrity.py
python scripts/demo/run_local.py --port 8007 --index <index-source.sqlite3> --projection .local/reference-projection.sqlite
```

Le build vérifie l'empreinte intégrale du fichier source, crée un SQLite distinct et vérifie
son intégrité. Pour un index remplacé ou modifié, construire un nouveau cache. La lecture
contrôle taille/date de modification et version, pas un nouveau hachage de 2,4 Go à chaque
requête. Le cache n'est pas une base clinique et ne doit pas être partagé comme un corpus
admis. Compter au moins 1 Go de place libre pour la construction (485 MiB sur l'index testé).

## Démonstration

- Studio : http://127.0.0.1:8007/studio. Dans Projection sémantique, explorer une identité
  telle que HP:0001250, ORPHA:58 ou DIN:00015229. Cliquer sur les extrémités pour suivre
  les relations. Afficher le fichier source, son SHA-256, l'identifiant de ligne et les attributs.
  Pour RxNorm, rechercher un concept RxNorm et suivre l'identifiant RXCUI.
- La recherche des cinq référentiels conserve le classement code exact puis longueur.
- Les arêtes représentent des **occurrences** : les fichiers bilingues Orpha et CIM peuvent
  représenter le même fait deux fois. Aucune équivalence générée d'office.
- HPO : hiérarchie avec indication d'obsolescence et annotations natives (NOT, aspects,
  fréquence, référence, etc.). Orpha : associations avec identifiant, fréquence textuelle et
  critères source ; pas de conversion quantitative. CIM-11 : parents de la linéarisation MMS.
  DPD : lien DIN / drug_code, ingrédients et statuts historiques, sans posologie. RxNorm :
  seules les relations CUI-CUI, y compris marqueurs SUPPRESS ; ordre RXCUI1/RXCUI2
  conservé sans réinterpréter REL/RELA. Les relations AUI et attributs RXNSAT restent consultables
  dans la recherche source mais ne sont pas projetés. Les libellés natifs ne sont pas une
  terminologie unifiée ; les labels associés peuvent être manquants.
- Les données brutes et le cache ne sont pas inclus dans le ZIP. Les droits de redistribution
  doivent être vérifiés avant toute diffusion d'une projection réelle.
- Au Studio, exporter le candidat Kristal v11. Le profil local engineering JSON reste disponible.
  Aucun graphe de référence médical réel n'est automatiquement exporté.

## Kristal v11

Exporter le candidat synthétique incorporé :
```
python scripts/demo/export_native_candidate.py --out .local/candidate-v11
```
Le ZIP/vitrine contient quatre entrées candidates natives (graphe, registre, crosswalk,
catalogue), le sidecar médical et leurs empreintes. Les identités sont provisoires et confinées
au namespace d'exercice. Les libellés non revus restent dans le sidecar ; le catalogue n'usurpe
pas une couche curatée et le crosswalk ne fabrique pas d'identité Wikidata. Les modèles,
estimations, paramètres et protocoles ne sont pas projetés en graphe natif dans ce lot.
La fixture a été testée contre Framework 11.0.0-draft.4 et Integration Pack via
`tools/v11_integration.py check` et `view`. Ces outils ne remplacent pas l'enregistrement
canonique par le Kit, la qualification KristalDiag, la gouvernance clinique, ni un accord
d'utilisation. Le contrat v1 Kristal SES demeure indisponible.

## Frontières et preuves

Pas de nouveau paquet Python, pas de réseau, pas de modification des contrats/domaines v1,
pas de nouvelle migration métier. Le cache SQLite est régénérable et non autoritaire.
Voir the retired engineering observations (new qualification required) pour les campagnes de cette livraison. Les preuves 2.5 restent historiques.
