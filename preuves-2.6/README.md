# Preuves de la livraison 2.6
- Suite applicative : 112 PASS, un avertissement de dépréciation pytest/anyio. Première tentative non valable : chemin de SQLite par défaut hors de l'espace inscriptible ; relance avec chemin dédié.
- Contrats documentaires : 249 PASS / 0 FAIL.
- HTTP loopback : 13 réponses 200, avec index original et cache réel.
- Index source exact : SHA-256 présent dans projection-occurrences.json. Les occurrences comptent les traductions et répétitions, et ne représentent pas autant de faits indépendants.
- Interopération : Integration Pack a validé les quatre documents du candidat (Framework 11.0.0-draft.4), puis matérialisé une vue de lecture fr-CA ; les labels lexicaux sont volontairement absents de la couche revue.
- Limites : environnement Linux, pas de validation navigateur graphique Windows, pas de PostgreSQL/Docker, pas d'admission clinique, pas de registre canonique, pas de test du bloc PowerShell sur la machine de l'utilisateur. Le premier lancement Windows construit le cache lui-même.
