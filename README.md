# Téléprompteur

Écris ton texte, lis-le en regardant la caméra, et filme-toi. Sur ordinateur, tablette ou téléphone. Gratuit, sans compte, sans installation.

![Écran de lecture](docs/lire.png)

## Utiliser

1. Télécharge `index.html` et double-clique dessus. C'est tout l'outil, dans un seul fichier.
2. Colle ton texte, puis touche **Lire ce texte**.
3. Touche **Lecture** et regarde la ligne entre les deux flèches jaunes.

Place cette ligne le plus près possible de ta caméra (Réglages, « Hauteur de la ligne à lire ») : c'est ce qui évite le regard de côté.

Pour l'utiliser au téléphone avec la caméra, la page doit être ouverte par une adresse en `https` (voir « Mettre en ligne »).

## Ce qu'il fait

- **Trois façons de défiler** : vitesse fixe en mots par minute, durée exacte (le texte finit à 1:00 pile si tu le demandes), ou suivi de la voix (essai).
- **Durée visée** : l'outil dit combien de mots enlever ou ajouter.
- **Caméra intégrée** : le texte s'affiche par-dessus l'image, mais pas dans la vidéo enregistrée.
- **Miroir** gauche-droite et haut-bas pour les vitres de prompteur.
- **Plusieurs textes**, gardés automatiquement dans le navigateur.
- **Clavier et télécommandes** de présentation (Page haut, Page bas). La liste est dans **Aide**.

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
- Une très longue vidéo occupe beaucoup de mémoire : préfère des prises de quelques minutes.

## Mettre en ligne

Les fichiers se déposent tels quels sur n'importe quel hébergement statique en `https`. Avec GitHub Pages : Settings, Pages, branche `main`, dossier racine. Ouvert par une adresse en `https`, l'outil s'installe sur l'écran d'accueil et marche hors ligne.

## Développer

Aucune dépendance, aucune compilation : tout est dans `index.html`.

```
pip install playwright && playwright install chromium
python tests/test_teleprompteur.py
```

## Licence

MIT, voir [LICENSE](LICENSE).
