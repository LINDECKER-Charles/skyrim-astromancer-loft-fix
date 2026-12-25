<p align="center"><img src="docs/images/banner.jpg" alt="Astronomer's Loft - JK's Skyrim Fix" width="100%"></p>

# Astronomer's Loft - JK's Skyrim Fix

[English](README.md) | **Français**

[![CI](https://github.com/LINDECKER-Charles/skyrim-astromancer-loft-fix/actions/workflows/ci.yml/badge.svg)](https://github.com/LINDECKER-Charles/skyrim-astromancer-loft-fix/actions/workflows/ci.yml)
[![Licence : GPL-3.0-or-later](https://img.shields.io/badge/licence-GPL--3.0--or--later-blue.svg)](LICENSE)

Un correctif de compatibilité pour Skyrim Special Edition entre deux mods :

- [Astronomer's Loft](https://www.nexusmods.com/skyrimspecialedition/mods/38059) d'aureoy, un petit logement au-dessus du
  Chaudron d'Arcadia à Blancherive, dont la porte se trouve dehors, derrière la boutique ;
- [JK's Skyrim](https://www.nexusmods.com/skyrimspecialedition/mods/6289) de jkrojmal, qui fait de cet endroit un jardin
  clos.

Avec les deux, il faut contourner la maison jusqu'au seul portillon, traverser tout le jardin et trouver une porte cachée
derrière les plantes. Ce patch ouvre **un portillon dans le mur, juste en face de la porte du loft**.

![Illustration : le mur devant le loft, avant et avec le correctif.](docs/images/street.jpg)
*Illustration : vu de la rue, avant et avec le correctif.*

## Ce qu'il fait

- Ajoute un portillon, ouvert par défaut, entre le pilier de pierre de JK's et un second pilier identique.
- Pose un chemin pavé de la rue à la porte, à la place d'un tas de pierres plates.
- Dégage le seuil : le blé, la belladone et la mousse suspendue ne prennent plus la place de la porte sous le viseur.
- Préserve le jardin de JK's Skyrim : quand Astronomer's Loft se charge en dernier, un tas de pierres et deux buissons
  reviennent au milieu. Ils restent retirés.
- Laisse passer les compagnons : le navmesh que le mur coupait est rouvert au niveau du portillon.

![Illustration : la porte du loft, avant et avec le correctif.](docs/images/door.jpg)
*Illustration : la porte du loft, avant et avec le correctif.*

Un seul plugin léger (drapeau ESL, aucun emplacement utilisé), uniquement des objets du jeu, aucun script, aucun nouvel
asset. Rien n'est supprimé.

## Prérequis

| Mod | Version |
|---|---|
| [JK's Skyrim](https://www.nexusmods.com/skyrimspecialedition/mods/6289), version complète (`JKs Skyrim.esp`) | 1.7 |
| [Astronomer's Loft](https://www.nexusmods.com/skyrimspecialedition/mods/38059), fichier principal (`loftattic.esp`) | 1.3 |

Non couverts : JK's Whiterun (la version séparée) et la version Open Cities du loft.

## Installation

1. Télécharger `AstronomersLoftGardenGate-<version>.zip` depuis les
   [releases](https://github.com/LINDECKER-Charles/skyrim-astromancer-loft-fix/releases) et l'installer avec son gestionnaire de mods.
2. Charger `AstronomersLoftGardenGate.esp` après `JKs Skyrim.esp` et `loftattic.esp`. LOOT et les gestionnaires de mods
   le font d'eux-mêmes.

MO2 et Vortex ouvrent un petit installeur avec la bannière du mod et une seule option *Thanks*, cochée et verrouillée :
rien à choisir, il suffit de valider.

Il n'a aucun script : il s'ajoute à une partie en cours et se retire de la même façon.

## Compatibilité

- Mods qui modifient le même coin de Blancherive : charger ce patch après eux.
- [Astronomer's Loft - JKs Skyrim Patch](https://www.nexusmods.com/skyrimspecialedition/mods/97835) de schlechtwettersusi
  règle le même problème à sa façon. Utiliser l'un ou l'autre, pas les deux.
- Les compagnons entrent dans le loft par un lien de navmesh qu'ajoute Astronomer's Loft. Un mod qui remplace ensuite le
  navmesh du quartier, comme Immersive Citizens - AI Overhaul, retire ce lien, ce qui peut empêcher les compagnons d'entrer
  d'eux-mêmes. Ce patch ne touche pas aux navmesh : il n'en est pas la cause et ne le corrige pas.

## Documentation

- [docs/TECHNICAL.md](docs/TECHNICAL.md) (en anglais) : chaque référence modifiée, et pourquoi.
- [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md) (en anglais) : générer le plugin et les images.
- [docs/images/CREDITS.md](docs/images/CREDITS.md) (en anglais) : ce que montrent les images. Ce sont des rendus, pas des
  captures en jeu.

Un problème ? [Ouvrir un ticket](https://github.com/LINDECKER-Charles/skyrim-astromancer-loft-fix/issues/new/choose).

## Crédits et licence

aureoy pour Astronomer's Loft, jkrojmal et Teabag86 pour JK's Skyrim. Ce dépôt ne contient aucun de leurs fichiers, ni du
jeu. Le code et le plugin sont sous licence [GPL-3.0-or-later](LICENSE).
