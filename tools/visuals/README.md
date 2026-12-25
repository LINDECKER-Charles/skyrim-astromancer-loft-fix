# Visuals

The images of `docs/images/` are renders of the garden behind Arcadia's Cauldron, assembled in Blender from the installed
game and mods, then captioned. Two commands:

    python -I tools/visuals/scenes.py       # export both load orders, assemble them, render the shots into work/scenes/frames/
    python -I tools/visuals/compose.py      # labels and titles, into docs/images/

The emblem on them is modelled apart, and its two renders are in the repository:

    blender -b --factory-startup --python-exit-code 3 --python tools/visuals/emblem.py -- docs/images

`scenes.py --draft` renders small and quick into `work/scenes/drafts/`; `--only street,door` limits the shots,
`--scene before` the load orders; `--skip-export` and `--skip-build` reuse what is in `work/`; `--threads N` and
`--device gpu` change the load on the machine.
Blender does not start while memory is short: a game left running may need it.

Needs:

- the .NET SDK of `global.json`, Python 3.13 with Pillow;
- Blender 5.1 (`BLENDER`: path of `blender.exe`) and [PyNifly](https://github.com/BadDogSkyrim/PyNifly) (`PYNIFLY`: folder that
  holds `io_scene_nifly`);
- `SKYRIM_DATA`, `JKS_SKYRIM` and `ASTRONOMERS_LOFT`, as for `build` (see the contributing guide). The two plugins must be in
  their mod folders: the meshes and textures are read next to them.

| Step | File | Role |
|---|---|---|
| 1 | `SceneExport/` | resolves the references and the landscape of an area over a load order, copies the meshes and textures they name into `work/` |
| 2 | `scene3d.py` | run by Blender: assembles the scene, opens the doors that are open by default, renders the shots |
| | `emblem.py` | run by Blender, only when the emblem changes: models it and renders `docs/images/emblem*.png` |
| 3 | `compose.py` | before / with the fix, titles, "not an in-game screenshot" notice |

`shots.json` holds the area, the sun and the cameras, in game units. A shot with `"scenes": ["after"]` is rendered with the
patch only.
