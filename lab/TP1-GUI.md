# TP1 — Test de charge du catalogue Atelier

Depuis WSL, garder les services Docker actifs et lancer `python3 lab/tp1_gui.py`. Java doit être disponible sous Windows via `java.exe`. Le lanceur réutilise JMeter 5.6.3 de l’image Docker, ouvre sa version graphique sous Windows et prépare un dossier distinct pour les captures. Le test attend un clic sur Start.

## Avant le lancement

Développer le groupe **Users**. Enregistrer les captures dans le dossier Windows ouvert par le lanceur. Utiliser Windows + Maj + S et enregistrer chaque image au format PNG dans ce dossier.

| Image | Élément sélectionné | Ce qui doit être lisible |
|---|---|---|
| 01-users.png | Users | 20 utilisateurs, montée de 10 s, 5 boucles, option Infinite désactivée |
| 02-defaults.png | HTTP Request Defaults | http, localhost, 8082 |
| 03-liste.png | Get Available Products | GET /api/v1/products/search, paramètre keyword présent avec une valeur vide |
| 04-fiche.png | Get Product by ID | GET /api/v1/products/1 |
| 05-ajout.png | Add New Product | POST /api/v1/products et onglet Body Data |
| 06-json.png | HTTP Header Manager | Content-Type et application/json |

La recherche avec un mot-clé vide inclut tous les produits actifs en stock. Le lanceur vérifie le résultat avant la campagne. Le nom unique généré par JMeter permet de distinguer les créations. Le scénario d’origine est transposé à l’API locale, accessible en HTTP. Aucune requête ne vise Petstore.

## Exécution et résultats

Cliquer une seule fois sur le triangle vert. Attendre la fin des threads. Une exécution complète produit 300 échantillons et peut ajouter 100 articles. Ne pas relancer pour refaire une capture. Conserver les erreurs éventuelles.

| Image | Élément sélectionné | Ce qui doit être lisible |
|---|---|---|
| 07-summary.png | Summary Report | Trois lignes et TOTAL avec le nombre, la moyenne, les erreurs et le débit |
| 08-tree.png | View Results Tree | Sélectionner Add New Product et afficher Sampler result avec le code HTTP |
| 09-response.png | View Results Tree | Response data de la même requête |

Fermer JMeter après les captures. Le lanceur prépare lab/results/tp1-gui-*.zip. Le rapport utilisera le JTL, les captures et les mesures disponibles pendant la fenêtre des requêtes. Une collecte de ressources vide sera signalée. Les valeurs du modèle ISTQB servent de repères pour le bilan. Le nombre d’utilisateurs réellement actifs se lit dans le JTL.
