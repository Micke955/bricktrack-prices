# Flux commun BrickTrack — activation GitHub

Le code est prêt. L’activation publique exige un dépôt dédié `Micke955/bricktrack-prices`, un secret GitHub et la confirmation du droit de rediffuser les données de prix. Aucun secret ni fichier réel de prix n’est inclus dans ce dossier ou dans l’APK partageable.

## Déployer

1. Créer le dépôt public `bricktrack-prices` sur le compte `Micke955`.
2. Copier `.github/workflows/daily-quotes.yml`, `feed/publish.py`, `feed/index.html` et `www/data/catalog.json` dans le dépôt. Le catalogue peut ne contenir que les champs `s` : le script n’utilise aucun nom, photo ou achat.
3. Dans Settings → Secrets and variables → Actions, ajouter `BRICKOWL_API_KEY` avec une clé autorisée à lire les prix groupés et les correspondances. Ne jamais coller sa valeur dans le code ou les messages.
4. Confirmer auprès de BrickOwl les droits de publication du fichier de cotes. La documentation permet l’affichage de prix dans un outil et impose attribution/liens, quotas et User-Agent ; elle ne précise pas explicitement les conditions de republication d’une base de prix complète. Quand les droits sont confirmés, ajouter la variable Actions `BRICKOWL_DISTRIBUTION_APPROVED` avec la valeur `true`. Ce contrôle est explicite et ne s’active pas à la simple présence de la clé.
5. Dans Settings → Pages, choisir GitHub Actions comme source. Autoriser les déploiements de la branche principale dans l’environnement `github-pages` si demandé.
6. Lancer Actions → Daily BrickTrack quotes → Run workflow.
7. Vérifier la première exécution puis l’URL `https://micke955.github.io/bricktrack-prices/quotes.json`.

Le lancement est programmé à 05:37 UTC, tous les jours. GitHub peut retarder une tâche ; il peut également suspendre les programmations d’un dépôt public inactif pendant 60 jours. Vérifier le statut des exécutions. Une relance manuelle est prévue. Aucun jeton GitHub ni clé BrickOwl ne doit être ajouté à l’application pour lire le fichier public.

## Format et quotas

Deux appels BrickOwl par actualisation : `catalog/price_history_bulk?type=set`, puis `catalog/id_list?type=Set&id_type=set_number`. Un appel à Frankfurter fournit le taux GBP/EUR BCE. La limite documentée du fichier de prix est de six téléchargements par jour ; le script ne réessaie pas automatiquement les échecs.

Les prix proviennent des champs `6months_qty_average_new` et `6months_qty_average_used`. Le fichier contient les GBP et le taux EUR daté ; l’application effectue la conversion avec le même moteur de valorisation BrickOwl. Les groupes neuf et occasion sont distincts, mais neuf ne garantit pas une boîte scellée. Les prix ne sont pas un indicateur réservé aux ventes françaises.

La correspondance utilise les identifiants complets, sans supposer la variante -1. Une référence liée à plusieurs BOID est exclue. Zéro, vide ou absence de données signifie cote inconnue. Au test du 31 décembre 2026 : 18 458 références rapprochées, dont 5 722 avec une cote neuf et 3 997 avec une cote occasion ; 11 références ambiguës exclues. Ces nombres décrivent le test effectué et varieront avec les données.

L’horodatage du fichier est conservé sur le téléphone : une nouvelle consultation ne rend pas une vieille cote artificiellement fraîche. Après 24 heures, une estimation expirée cesse de valoriser le portefeuille ; les relevés historiques restent conservés. Une chute de couverture supérieure à 20 % refuse le nouveau déploiement, en conservant le précédent fichier publié. Les réponses et journaux ne doivent jamais contenir de secret.

## Application

Le flux public est préconfiguré dans `www/data/shared-feed.json`. Tant que le dépôt n’est pas déployé, l’application indique que le flux est indisponible : aucune cote commune fictive n’est ajoutée. Le catalogue, le portefeuille, la saisie manuelle et BrickVault restent utilisables. Le compte BrickOwl personnel reste une option, avec sa propre clé saisie sur l’appareil ; il est prioritaire pour les lectures directes.

L’édition `Partage` est construite sans `personal-connection.json` et sans la clé du propriétaire. La signature et les données de l’utilisateur sont conservées lors d’une mise à jour. Installer cette édition sur un téléphone déjà configuré ne supprime pas sa clé locale ; cette donnée d’installation n’est pas contenue dans le fichier APK distribué.

Le Worker Android télécharge le flux sans clé, ne transmet aucun set ni achat, archive uniquement les références de la collection, conserve les mêmes contraintes batterie/réseau et la même limite de planification système. Une PWA actualise quand elle est ouverte.

## Test local

```bash
python3 -m unittest discover -s feed/tests
npm test
```

Le test de génération réel a utilisé la clé existante uniquement contre BrickOwl, avec en-tête Authorization et sans affichage. Les fichiers sources privés de ce test ne sont pas distribués.
