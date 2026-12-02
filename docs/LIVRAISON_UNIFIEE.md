# MediKristal 2.4 · Recueil cumulatif et parcours unifié

Cette livraison réunit le code du checkout de référence, le catalogue de recueil compatible avec les motifs des packs d’accueil et la boucle synthétique. Le dossier est une installation autonome issue du socle public `bf6e47f`. Elle avance dans le même épisode depuis le nouvel accueil jusqu’à la réévaluation et la signature de la décision fictive.

## Démarrer sous Windows

Après extraction du ZIP, ouvrir Docker Desktop et lancer depuis le dossier extrait.

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\Start-MediKristal.ps1 -Port 8005 -ProjectName medikristal-24
```

Utiliser `http://127.0.0.1:8005/episodes`. Le nom de projet distinct donne un volume de test indépendant. Le lanceur conserve son projet et son port antérieurs lorsqu’il est appelé sans options. Le dossier frère de référentiels peut être utilisé par la commande existante. Les parcours assumant des données fictives sont identifiés dans l’interface.

## Parcours vérifiable

1. Sous **Nouveau recueil**, cliquer sur une zone puis sur un ou plusieurs symptômes. Ajouter au besoin des symptômes généraux dans la section inférieure. Le raccourci **Voir ma sélection** affiche le nombre d’entrées et mène à leur liste.
2. Recliquer sur une entrée déjà sélectionnée pour retrouver sa précision et son intensité. **Retirer** est une action distincte. L’échelle déclarée va de 1 (légère) à 4 (très forte). Une valeur inconnue est conservée comme non indiquée.
3. Préparer le résumé, puis **Continuer vers le questionnaire** depuis un recueil de démonstration couvert. Un recueil contenant douleur au ventre et toux active les deux fiches fictives sous le même identifiant. L’atelier pose une question commune, puis les questions de chaque fiche. Il saute une précision dont le signe préalable est absent.
4. Pour jouer la boucle de deux examens, répondre **Non**, **Oui**, **Non**, **Non**. Autoriser le test rapide. Attendre la prise en charge du simulateur, terminer la tâche et transmettre un résultat fictif positif. Répéter avec la confirmation. La fin de la tâche et le résultat sont deux événements distincts.
5. Signer, puis corriger le résultat de confirmation dans l’atelier. **Revoir la décision** mène au formulaire. **Revenir au dossier d’épisode privé** ouvre directement la chronologie.

La navigation par zone reprend le principe des options contextuelles de Konstellation. Les symptômes déclarés et leur intensité sont des observations privées. Les deux fiches d’exercice reconnaissent seulement « Mal de ventre » et « Toux ». Le questionnaire fictif conserve les autres symptômes au dossier et utilise ses propres réponses. L’intensité ressentie reste distincte de la certitude, de l’urgence et de l’estimation diagnostique. Les dossiers déjà activés gardent leur protocole historique.

## Démonstration Playwright

Sur Windows, avec Python et Docker Desktop, lancer `pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo\Lancer-Demo-Recueil.ps1 -OuvrirRapport`. La démonstration crée des recueils fictifs et enregistre des captures PNG et un rapport HTML dans `Downloads\MediKristal-Demo-Rapports`.

## Contrats et persistance

| Surface | Périmètre |
|---|---|
| `/api/v2/intake` | Catalogue 20 familles et 146 motifs, recueil et correction, revue humaine, activation du parcours fictif et projection privée. Le schéma généré est accessible à `/api/v2/intake/openapi.json`. |
| `/api/v2/episodes` | API historique de simulation étendue pour les épisodes unifiés. La commande `POST /api/v2/episodes/{id}/orders/{order_id}/task-completed` est propre à la simulation unifiée. La lecture exige l’accès au dossier. |
| Dossier « Épisode de soins » | La lecture via `/api/v2/intake/episodes/{id}/casefile` exige accès et droits `episode:read`, `episode:export`. Le paramètre `revision` permet une lecture historique. Le [profil JSON 2.0](../contracts/episode-de-soins-v2.schema.json) expose le parcours, les événements de la chronologie et le champ facultatif `reported_symptoms`. La lecture 1.0 reste disponible pour les révisions de recueil sans parcours. |
| Stockage | Les recueils restent des `EpisodeIntake` dans le référentiel d’entités. Leurs instantanés, demandes liées, accusés du simulateur et résultats profitent des révisions et garde-fous du socle. Aucune migration de schéma propre à ce lot. |

Le commit d’une demande enregistre l’intention dans l’outbox. Le worker utilise l’inbox existante et n’applique son effet local qu’après avoir obtenu l’identifiant inséré. La tâche, la réception et le résultat restent distincts. Un arrêt sur exception avant commit annule aussi l’écriture de l’inbox. Après redémarrage, l’intention peut être retraitée. La comparaison de capacité s’exécute uniquement sur une étape où un examen peut être choisi. Les possibilités sont revérifiées sous verrou lors d’une autorisation.

Cette livraison fournit un double Orgo local. Un connecteur externe devra épingler l’identité des acteurs, le schéma, les reçus et la gestion des retours ambigus sur un contrat confirmé. Le code de cette livraison ne configure aucun service Orgo. Les protocoles validés pour un usage clinique, les retours de laboratoires réels, la matérialisation native Kristal et la qualification des sites demeurent des travaux distincts.

## Périmètre d’installation

Les sources intègrent les fonctionnalités vérifiées de ce checkout. Les variantes privées du pack Windows 2.1 ne sont pas incluses. Le lancement isolé permet de comparer le comportement avant toute bascule. La reprise des dossiers depuis une autre installation doit passer par une procédure validée pour sa version exacte.
