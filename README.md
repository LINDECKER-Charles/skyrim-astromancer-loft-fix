<p align="center"><img src="docs/images/banner.jpg" alt="Astronomer's Loft - JK's Skyrim Fix" width="100%"></p>

# Astronomer's Loft - JK's Skyrim Fix

**English** | [Français](README.fr.md)

[![CI](https://github.com/LINDECKER-Charles/skyrim-astromancer-loft-fix/actions/workflows/ci.yml/badge.svg)](https://github.com/LINDECKER-Charles/skyrim-astromancer-loft-fix/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue.svg)](LICENSE)

A compatibility fix for Skyrim Special Edition between two mods:

- [Astronomer's Loft](https://www.nexusmods.com/skyrimspecialedition/mods/38059) by aureoy, a small player home above
  Arcadia's Cauldron in Whiterun, entered by an outside door behind the shop;
- [JK's Skyrim](https://www.nexusmods.com/skyrimspecialedition/mods/6289) by jkrojmal, which turns that spot into a
  walled garden.

With both, the way to your home goes around the house to the only gate, through the whole garden, to a door hidden behind
plants. This patch opens **a gate in the wall, right in front of the loft door**.

![Illustration: the wall in front of the loft, before and with the fix.](docs/images/street.jpg)
*Illustration: seen from the street, before and with the fix.*

## What it does

- Adds a garden gate, open by default, between JK's stone pillar and a matching second one.
- Lays a paved path from the street to the door, in place of a pile of flat rocks.
- Clears the doorstep: the wheat, the nightshade and the hanging moss no longer take the prompt of the door.
- Keeps the garden of JK's Skyrim: when Astronomer's Loft loads last, a rock pile and two shrubs come back in the middle
  of it. They stay out.
- Lets followers use the gate: the part of the navmesh that the wall cut is open again there.

![Illustration: the loft door, before and with the fix.](docs/images/door.jpg)
*Illustration: the loft door, before and with the fix.*

One light plugin (ESL flag, no load order slot), only vanilla objects, no script, no new asset. Nothing is deleted.

## Requirements

| Mod | Version |
|---|---|
| [JK's Skyrim](https://www.nexusmods.com/skyrimspecialedition/mods/6289), all in one (`JKs Skyrim.esp`) | 1.7 |
| [Astronomer's Loft](https://www.nexusmods.com/skyrimspecialedition/mods/38059), main file (`loftattic.esp`) | 1.3 |

Not covered: JK's Whiterun (the standalone version) and the Open Cities version of the loft.

## Installation

1. Download `AstronomersLoftGardenGate-<version>.zip` from the
   [releases](https://github.com/LINDECKER-Charles/skyrim-astromancer-loft-fix/releases) and install it with your mod manager.
2. Load `AstronomersLoftGardenGate.esp` after `JKs Skyrim.esp` and `loftattic.esp`. LOOT and the mod managers do it on
   their own.

MO2 and Vortex open a small installer with the banner of the mod and a single *Thanks* option, ticked and locked: there is
nothing to choose, just confirm.

It has no script: it can be added to a save in progress, and removed the same way.

## Compatibility

- Mods that change the same corner of Whiterun: load this patch after them.
- [Astronomer's Loft - JKs Skyrim Patch](https://www.nexusmods.com/skyrimspecialedition/mods/97835) by schlechtwettersusi
  solves the same problem in its own way. Use one or the other, not both.
- Followers enter the loft through a navmesh link that Astronomer's Loft adds. A mod that replaces the navmesh of the
  district after it, such as Immersive Citizens - AI Overhaul, removes that link, which can keep followers
  from walking in by themselves. This patch leaves navmeshes alone: it neither causes nor fixes it.

## Documentation

- [docs/TECHNICAL.md](docs/TECHNICAL.md): every reference the patch changes, and why.
- [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md): building the plugin and the pictures from source.
- [docs/images/CREDITS.md](docs/images/CREDITS.md): what the pictures show. They are renders, not in-game screenshots.

Found a problem? [Open an issue](https://github.com/LINDECKER-Charles/skyrim-astromancer-loft-fix/issues/new/choose).

## Credits and license

aureoy for Astronomer's Loft, jkrojmal and Teabag86 for JK's Skyrim. This repository contains no file of theirs nor of the
game. The code and the plugin are under [GPL-3.0-or-later](LICENSE).
