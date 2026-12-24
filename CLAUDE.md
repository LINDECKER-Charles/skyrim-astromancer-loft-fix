# Astronomer's Loft - JK's Skyrim Fix — brief projet

Patch de compatibilité Skyrim SE entre **Astronomer's Loft** (aureoy, Nexus SE **38059**, `loftattic.esp` 1.3) et
**JK's Skyrim** (jkrojmal, Nexus SE **6289**, `JKs Skyrim.esp` 1.7) : un `AstronomersLoftGardenGate.esp` flaggé ESL, sans
asset ni script, qui ouvre un portillon dans le mur du jardin d'Arcadia, face à la porte extérieure du loft.

## Règles

- **Aucun fichier du jeu ni d'un autre mod** dans le dépôt, même converti : seulement notre plugin et des images rendues.
- **Lecture seule** hors de ce dépôt (jeu, instance MO2, mods). Seule écriture autorisée : un dossier de mod
  `Astronomer's Loft - JK's Skyrim Garden Gate` dans `mods/`, jamais activé d'office.
- `work/` (gitignoré) contient les copies locales des plugins, les scènes exportées et les rendus.
- Le plugin est **généré**, jamais édité à la main : `GardenLayout.cs` décrit tout ce qu'il change.
- Le patch se construit sur l'ordre minimal (masters officiels, JK's, Loft), jamais sur l'ordre d'un joueur.
- Rien n'est supprimé : « Initially Disabled » seulement, plus un enfouissement sous le sol pour une référence qui a un parent
  d'activation (elle suit son parent, pas son drapeau). Aucun override de navmesh (`NAVM`, `NAVI`).
- Nouveaux FormID entre `0x800` et `0xFFF`, stables d'une version à l'autre.
- Docs et sources publiques en anglais, `README.fr.md` en français.

## Commandes

```
dotnet run --project src/AstronomersLoftGardenGate -- build     # génère dist/ puis vérifie
dotnet run --project src/AstronomersLoftGardenGate -- verify    # compare dist/ aux mods d'origine
dotnet run --project src/AstronomersLoftGardenGate -- package   # archive de release, sans le jeu
dotnet test --solution AstronomersLoftGardenGate.slnx
python -I tools/visuals/scenes.py --draft                       # rendus avant / après
```

`build` et `verify` lisent `SKYRIM_DATA`, `JKS_SKYRIM` et `ASTRONOMERS_LOFT` (voir `README.md`).

## Release

Relever `PatchInfo.Version`, lancer `build`, recommiter `dist/`, dater la section de la version dans
`.github/CHANGELOG.md`, fusionner sur `main` : la CI publie la release GitHub `v<version>`. Nexus reste manuel
(`docs/nexus/README.md`).

## commit

Carte `chemin → scope` (Conventional Commits en français).

| Chemin | Scope |
|---|---|
| `src/`, `tests/` | `(patch)` |
| `dist/` | `build(dist)` |
| `tools/visuals/`, `docs/images/` | `docs(images)` |
| `docs/nexus/` | `docs(nexus)` |
| `README.md`, `README.fr.md` | `docs(readme)` |
| `docs/` | `docs` |
| `.github/workflows/`, `release/` | `ci` |
| `.github/` | `docs(github)` |
| fichiers de build racine, `CLAUDE.md`, `.gitignore`, `.gitattributes` | `build` / `chore` |
