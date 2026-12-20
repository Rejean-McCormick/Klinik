> Engineering design description; previous observations are not validation of the current checkout.

# Klinik 2.9 — Interface Facet

La définition visuelle de référence est kOA Facet 0.8.0, avec les tokens générés 0.9.4. L'instantané de définition fourni et les trois fichiers d'origine (tokens, primitives partagées, logo) sont épinglés dans the retired engineering observations (new qualification required). Les tokens et primitives sont repris sans modification ; les adaptations de présentation sont isolées dans le CSS hôte et les CSS existants. Le logo fourni est conservé à l'octet près. Aucune palette parallèle, police distante ou bibliothèque JavaScript distante.

## Surfaces

- Studio : navigation latérale par espace, inventaire et ponts en tête, états textuels calculés à partir de l'API existante, relations et provenance consultables. Les compteurs de référence restent distincts du corpus de simulation.
- Recueil : même identité, contrôles et panneaux, choix des motifs et schéma de symptômes conservés, accès à l'aide urgente.
- Atelier : espace de simulation, états, actions et épisodes existants.
- Console API : session, parcours, formulaires et sorties d'ingénierie existants.

Le thème clair ou sombre suit initialement la préférence du système. Le bouton conserve seulement une préférence d'apparence locale. Les éléments interactifs gardent leurs identifiants et actions ; les styles prévoient focus visible, réduction du mouvement et adaptation aux écrans étroits. Le texte, et non la couleur seule, décrit l'état des ponts. Un build natif vérifié ne signifie pas validation scientifique ni activation.

## Livraison

Lot de présentation sur 2.9.0, sans montée de version des API ni changement des contrats, dépendances, corpus, projection, workspace natif, données de simulation ou autorisations. Le dossier `.local` n'est pas livré ni remplacé. La copie installable du frontend inclut les nouveaux assets ; le serveur existant les sert localement.

Validation en lecture seule : `python tools/check_facet_ui.py` et `python tools/check_delivery_integrity.py`. La première contrôle le miroir empaqueté, les identifiants d'origine, les ressources locales et les références aux tokens ; la seconde vérifie le manifeste et le SBOM. Les contrôles statiques ne constituent ni un essai de navigateur ni une certification d'accessibilité. Les essais applicatifs historiques de la 2.9 restent distincts de cette refonte. Le navigateur Chromium n'était pas disponible dans l'environnement de construction du lot ; contrôle visuel et interaction dans le navigateur Windows restent à effectuer.
