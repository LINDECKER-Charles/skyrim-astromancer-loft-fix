# Image credits

The images of this folder are **renders, not in-game screenshots**. [`tools/visuals/`](../../tools/visuals/README.md) reads an
installed copy of **The Elder Scrolls V: Skyrim Special Edition**, of **JK's Skyrim** (jkrojmal and Teabag86) and of
**Astronomer's Loft** (aureoy), places the objects where the plugins put them and renders the scene with Blender. "Before" is
the load order `JKs Skyrim.esp`, `loftattic.esp`; "with the fix" adds `AstronomersLoftGardenGate.esp`. The cameras and the
light are the same.

| File | Size | Content |
|---|---|---|
| `street.jpg` | 1920x1080 | the wall in front of the loft from the street, before and with the fix |
| `door.jpg` | 1920x1080 | the loft door, before and with the fix |
| `garden.jpg` | 1920x1080 | the garden from above, before and with the fix |
| `gate.jpg` | 1920x1080 | the gate, the paved path and the loft door |
| `nexus-cover.jpg` | 1920x1080 | the same place, with the name of the mod |
| `banner.jpg` | 1280x400 | the same place, with the name of the mod |
| `nexus-header.jpg` | 1300x372 | the same place |
| `emblem.png` | 900x900 | the emblem of the fix, transparent background |
| `emblem-before.png` | 900x900 | the same in dull grey, for the "before" views |

Differences with the game: light, sky and weather are those of the renderer, there is no grass and there are no characters.

The emblem, an armillary sphere around a star, was modelled for this fix by [`emblem.py`](../../tools/visuals/emblem.py), without
any file of the game or of the mods. It is not a logo of Astronomer's Loft nor of JK's Skyrim.

No file of the game or of the mods is in this repository, not even in converted form: the tools copy what they need into the
gitignored `work/` folder. The meshes and textures shown belong to Bethesda Game Studios and to their authors. Skyrim is a
trademark of ZeniMax Media Inc. This project is not affiliated with any of them.
