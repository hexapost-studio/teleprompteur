# Téléprompteur
- But : prompteur web pour lire un script en vidéo, utilisable par n'importe qui.
- Fiche projet : cerveau, `memoire/projets/teleprompteur.md`.
- Tout l'outil est dans `index.html` : aucune dépendance, doit marcher en double-cliquant sur le fichier.
- Ne jamais mettre de vrai script (client, église, orateur) dans ce dépôt : il est destiné à devenir public.
- Le texte de l'utilisateur ne passe jamais par `innerHTML`. Garder la politique CSP sans domaine externe.
- Après toute modification : `python tests/test_teleprompteur.py`, puis regarder les captures (argument : dossier).
- En cas de changement des fichiers en cache : augmenter `CACHE` dans `sw.js`.
