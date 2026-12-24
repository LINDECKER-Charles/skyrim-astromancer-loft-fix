using Mutagen.Bethesda.Plugins;
using Noggog;

namespace AstronomersLoftGardenGate;

/// <summary>A reference the patch adds.</summary>
internal sealed record NewPiece(FormKey Key, FormKey Base, P3Float Position, float Heading, float Scale, bool OpenByDefault = false);

/// <summary>A box of JK's Skyrim that cuts the navmesh under the fence, <paramref name="Length"/> units along it.</summary>
internal sealed record NavmeshCut(FormKey Key, P3Float Position, float Length);

/// <summary>
/// What the patch changes in the garden behind Arcadia's Cauldron (cell WhiterunPlainsDistrict02), where the exterior
/// door of Astronomer's Loft stands. JK's Skyrim fences this garden: its only gate is at the far end, and an unbroken
/// stone wall topped by a fence runs in front of the loft.
/// </summary>
/// <remarks>
/// The wall keeps its line. Distances "along" it are in game units from the origin of JK's fence panel, positive towards
/// the existing stone pillar (north). The loft door faces this line around +15.
/// </remarks>
internal static class GardenLayout
{
    public static readonly FormKey Cell = Vanilla(0x01A277);
    public static readonly FormKey Worldspace = Vanilla(0x01A26F);

    /// <summary>Exterior door of the loft.</summary>
    public static readonly FormKey LoftDoor = new(SourceMods.AstronomersLoft, 0x0009D1);

    /// <summary>JK's fence panel in front of the loft door, WRFenceStr01: the gate takes its place.</summary>
    public static readonly FormKey FencePanel = Jks(0x0190E4);

    /// <summary>JK's stone wall under that panel, WRFenceBase64ShiftR01.</summary>
    public static readonly FormKey StoneWall = Jks(0x0190D8);

    /// <summary>JK's stone pillar at the north end of the panel, WRFenceBaseSupport01. Unchanged: the gate leans on it.</summary>
    public static readonly FormKey NorthPillar = Jks(0x0190D9);

    /// <summary>Plants of JK's Skyrim that grow on the doorstep of the loft and take the activation prompt of its door.</summary>
    public static readonly IReadOnlyList<FormKey> DoorstepPlants =
    [
        Jks(0x0190DA), // nightshade, on the path from the gate to the door
        Jks(0x0190DC), // wheat, against the door frame
        Jks(0x0190DD), // wheat, in front of the door
        Jks(0x0190DE), // hanging moss, over the door
    ];

    /// <summary>References that JK's Skyrim switches off and the patch switches off too.</summary>
    public static IEnumerable<FormKey> SwitchedOff => DoorstepPlants.Append(FencePanel).Append(StoneWall);

    /// <summary>
    /// Vanilla references that JK's Skyrim switches off to make room for its garden. Astronomer's Loft carries their
    /// vanilla version and loads after it, which puts them back in the middle of the garden.
    /// </summary>
    public static readonly IReadOnlyList<FormKey> RestoredFromJks =
    [
        Vanilla(0x021E6A),                       // rock pile
        Vanilla(0x04D733),                       // yellow shrub
        new FormKey(SourceMods.Update, 0x0011F5), // dead shrub
    ];

    private const double PanelX = 25642.57;
    private const double PanelY = -8739.637;
    private const float PanelHeading = 5.726378f;

    /// <summary>Same scale as the gate of the next garden in JK's Skyrim.</summary>
    public const float GateScale = 1.2f;

    /// <summary>Origin of the gate along the wall: its north post meets the existing pillar.</summary>
    public const double GateAlong = -42;

    /// <summary>Origin of the new pillar along the wall: from the south post of the gate to the next stone wall.</summary>
    public const double SouthPillarAlong = -147;

    /// <summary>
    /// The ground here is the mesh WRArcadiaBase01, from -3382 (north post) to -3386 (south post): the cell hides its
    /// landscape. The posts, 64 units under the origin, go a little into it.
    /// </summary>
    private const float GateHeight = -3324f;

    /// <summary>A little lower than the north pillar, like the ground.</summary>
    private const float PillarHeight = -3440f;
    private const float PillarHeading = 1.0331895f;
    private const float PillarScale = 1.1f;

    /// <summary>
    /// The gate, its leaf, and a second pillar, twin of JK's. The leaf has its hinge on the south post and opens towards
    /// the garden, away from the path to the loft door.
    /// </summary>
    public static readonly IReadOnlyList<NewPiece> NewPieces =
    [
        new(New(0x800), Vanilla(0x06EAAE), AlongWall(GateAlong, GateHeight), PanelHeading, GateScale),
        new(New(0x801), Vanilla(0x0A88DA), AlongWall(GateAlong, GateHeight), PanelHeading, GateScale, OpenByDefault: true),
        new(New(0x802), Vanilla(0x0A88CB), AlongWall(SouthPillarAlong, PillarHeight), PillarHeading, PillarScale),
    ];

    private const float CutHeight = -3372.9866f;

    /// <summary>JK's box covers the whole panel, gate included: it is shortened to the part north of the gate.</summary>
    public static readonly NavmeshCut NorthCut = new(Jks(0x01909C), AlongWall(70, CutHeight), 98);

    /// <summary>Copy of JK's box for the part south of the gate.</summary>
    public static readonly NavmeshCut SouthCut = new(New(0x803), AlongWall(-148, CutHeight), 106);

    public static P3Float AlongWall(double distance, float height) =>
        new((float)(PanelX + Math.Sin(PanelHeading) * distance), (float)(PanelY + Math.Cos(PanelHeading) * distance), height);

    private static FormKey Vanilla(uint id) => new(SourceMods.Skyrim, id);

    private static FormKey Jks(uint id) => new(SourceMods.JksSkyrim, id);

    private static FormKey New(uint id) => new(PatchInfo.Key, id);
}
