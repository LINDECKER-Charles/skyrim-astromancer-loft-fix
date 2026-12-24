# Technical notes

Everything happens in one exterior cell, `WhiterunPlainsDistrict02` (`01A277:Skyrim.esm`, worldspace `WhiterunWorld`),
behind Arcadia's Cauldron. `src/AstronomersLoftGardenGate/GardenLayout.cs` is the source of all the values below.

![Illustration: the garden from above, before and with the fix.](images/garden.jpg)

## Why the door is hard to reach

1. **A closed garden.** JK's Skyrim fences the back of the shop. Its only gate (`0190CD`) is at the south-west corner. In
   front of the loft door (`0009D1:loftattic.esp`), a stone wall (`0190D8`) carries a fence panel (`0190E4`).
2. **Plants on the doorstep.** Harvestable plants stand against the door and over it. They catch the
   crosshair in place of the door.
3. **Three objects that come back.** JK's Skyrim switches off a vanilla rock pile and two shrubs to plant its garden.
   Astronomer's Loft carries the vanilla version of the same references: when it loads after JK's Skyrim, they reappear.

## What the patch changes

IDs without a plugin name belong to `JKs Skyrim.esp`.

| Reference | Object | Change |
|---|---|---|
| `0190E4` | `WRFenceStr01`, fence panel | switched off |
| `0190D8` | `WRFenceBase64ShiftR01`, stone wall | switched off |
| `0190DA` | nightshade, on the path | switched off |
| `0190DC`, `0190DD` | wheat, at the door | switched off |
| `0190DE` | hanging moss, over the door | switched off |
| `01909C` | navmesh cut under the wall | shortened to the part north of the gate |
| `036C23:Skyrim.esm` | flat rocks, on the path | switched off and buried |
| `021E6A:Skyrim.esm` | rock pile | version of JK's Skyrim (off) |
| `04D733:Skyrim.esm` | yellow shrub | version of JK's Skyrim (off) |
| `0011F5:Update.esm` | dead shrub | version of JK's Skyrim (off) |
| new `000800` | `WRFenceStrGate01`, gate frame | added |
| new `000801` | `WRFenceStrGate01Door01`, gate | added, open by default |
| new `000802` | `WRFenceBaseSupport01`, stone pillar | added |
| new `000803` | navmesh cut | copy of `01909C`, for the part south of the gate |
| new `000804` | `RoadChunkL01`, paving through the gate | added |
| new `000805` | `RoadChunkL02`, paving up to the doorstep | added |

"Switched off" is the *Initially Disabled* flag: the references still exist, so mods and saves that point to them keep
working.

The flag is not enough for the flat rocks: they have an enable parent, the marker `0BBCF2:Skyrim.esm`, which is always on, and
a reference takes the state of its parent. They are also moved to -3500, under the ground, as JK's Skyrim does with `021E6A`
and `04D733`, which have the same kind of parent.

## Placement

- The gate stands on the line of the panel it replaces, at the scale of the gate of the next garden in JK's Skyrim (1.2).
  The opening is 91 units wide; a character needs about 50.
- Its north post meets the existing pillar `0190D9`. The new pillar hides the south post and the cut end of the next stone
  wall.
- The hinge is on the south post and the gate opens inwards, away from the path to the loft door.
- The ground is the mesh `WRArcadiaBase01`, between -3382 and -3386 there: the cell hides its landscape. The posts stop at
  -3388.
- The paved path is made of two slabs of the vanilla roads, at half their size. Their rim of dirt goes into the ground;
  the stones stand out of it by 5 units at most, too low to be a step. The ground climbs by an eighth from the street, then
  levels out in front of the door: each slab has the slope of its own half.
- The game turns a reference around Z first, then around the Y and X axes of the world. The slabs that the game lays on its
  own roads follow the ground with that order, and not with the reverse one.

## Load order

Masters: `Skyrim.esm`, `Update.esm`, `JKs Skyrim.esp`, `loftattic.esp`. No record refers to `loftattic.esp`: it is a master
because the patch must load after it for point 3. The two mods can be in either order.

The cell and worldspace records that carry the references keep the values of Hearthfire, the Unofficial Patch and
Astronomer's Loft.

## Navmesh

The patch contains no navmesh. JK's Skyrim blocks its walls with boxes on the collision layer `L_NAVCUT`, which cut the
navmesh for characters but do not stop the player. The two boxes around the gate leave the gateway free.

## Checks

`build` always starts from the official masters and the two mods, never from a player's load order. It then reads the plugin
back: header, masters, exact list of records, no switched-off reference that an enable parent keeps visible, and every
override compared field by field with the version it comes from. The tests run the same check on the committed plugin, plus
the clearances between the gate, the pillars and the navmesh cuts.
