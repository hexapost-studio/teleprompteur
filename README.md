# Téléprompteur

Écris ton texte, lis-le en regardant la caméra, et filme-toi. Sur ordinateur, tablette ou téléphone. Gratuit, sans compte, sans installation.

![Écran de lecture](docs/lire.png)

**[Ouvrir le téléprompteur](https://hexapost-studio.github.io/teleprompteur/)**

## Utiliser

Ouvre le lien ci-dessus, ou garde l'outil chez toi :

1. Télécharge `index.html` et double-clique dessus. C'est tout l'outil, dans un seul fichier.
2. Colle ton texte, ouvre un fichier (.txt, .md, Word .docx) ou pars d'un modèle.
3. Touche **Lire**, ou **Me filmer** pour t'enregistrer en même temps.

Regarde la ligne entre les deux flèches jaunes, et place-la tout près de ton objectif (Réglages, Regard). Ligne proche de l'objectif et colonne étroite : tes yeux bougent moins.

Pour filmer au téléphone, utilise le lien en ligne : la caméra demande une adresse en `https`.

![Écran d'écriture](docs/ecrire.png)

## Ce qu'il fait

- **Trois façons de défiler** : vitesse fixe en mots par minute, durée exacte, ou suivi de la voix (essai).
- **Durée visée** : l'outil dit combien de mots enlever ou ajouter.
- **Taille selon la distance** : dis à quelle distance tu es de l'écran, le texte s'adapte.
- **Caméra intégrée** : le texte s'affiche par-dessus l'image, mais pas dans la vidéo. Format de la caméra ou vertical 9:16.
- **Niveau du micro** visible, avec une alerte si aucun son n'arrive.
- **Plusieurs prises** gardées côte à côte, à revoir avant de télécharger la bonne.
- **Minuteur** à afficher ou masquer (touche T).
- **Chercher et remplacer** dans le texte (Ctrl ou Cmd + F), sans se soucier des accents ni des majuscules.
- **Modifier pendant la lecture** : « Texte » ouvre l'éditeur sur le mot où tu t'es arrêté, puis tu peux reprendre au même endroit.
- **Anciennes versions** : les 30 dernières versions de chaque texte sont gardées, et tu peux revenir à l'une d'elles.
- **Miroir** gauche-droite et haut-bas pour les vitres de prompteur.
- **Clavier et télécommandes** de présentation (Page haut, Page bas). La liste est dans **Aide et raccourcis**.

## Mise en forme du texte

| Tu écris | Effet |
|---|---|
| `**mot**` | en jaune, à accentuer |
| `[regarder la caméra]` | note en petit, à ne pas lire, non comptée |
| `# Introduction` | début d'une partie, touches 1 à 9 pour y aller |

## Vie privée

- Les textes et les vidéos restent sur l'appareil. Il n'y a ni serveur, ni compte, ni mesure d'audience.
- Exception : le mode « Suivre ma voix » utilise la reconnaissance vocale du navigateur. Selon le navigateur, le son peut être envoyé à Google ou Apple. Ce mode est coupé par défaut.
- Vider les données du navigateur efface les textes. Télécharge ceux qui comptent.

## Limites connues

- Testé automatiquement dans Chromium avec caméra et micro simulés. Safari, Firefox et les vrais iPhone restent à essayer à la main.
- Le suivi de la voix n'est pas proposé par Firefox. Les chiffres (« 19 » dit « dix-neuf ») peuvent le retarder d'un ou deux mots.
- Les prises disparaissent quand la page est fermée : télécharge celles que tu gardes.
- Une très longue vidéo occupe beaucoup de mémoire : préfère des prises de quelques minutes.

## Mettre en ligne

Les fichiers se déposent tels quels sur n'importe quel hébergement statique en `https`. Avec GitHub Pages : Settings, Pages, branche `main`, dossier racine. Ouvert par une adresse en `https`, l'outil s'installe sur l'écran d'accueil et marche hors ligne.

## Revenir à une ancienne version de l'outil

Chaque version est gardée dans le dossier [versions](versions), un fichier `.html` par version, prêt à ouvrir. La liste des changements est dans [CHANGELOG.md](CHANGELOG.md). Télécharge d'abord tes textes si tu changes de version.

## Développer

Aucune dépendance, aucune compilation : tout est dans `index.html`.

```
pip install playwright && playwright install chromium
python tests/test_teleprompteur.py
```

## Licence

MIT, voir [LICENSE](LICENSE). Police et icônes incluses : voir [LICENCES-TIERS.md](LICENCES-TIERS.md).
