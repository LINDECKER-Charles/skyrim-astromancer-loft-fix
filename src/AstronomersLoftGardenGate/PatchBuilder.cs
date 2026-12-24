using Mutagen.Bethesda;
using Mutagen.Bethesda.Plugins;
using Mutagen.Bethesda.Plugins.Binary.Parameters;
using Mutagen.Bethesda.Plugins.Records;
using Mutagen.Bethesda.Skyrim;
using Noggog;

namespace AstronomersLoftGardenGate;

/// <summary>Builds the light plugin described by <see cref="GardenLayout"/>.</summary>
internal static class PatchBuilder
{
    /// <summary>
    /// Masters, in load order. No record needs Astronomer's Loft, but the plugin must load after it to win over the three
    /// references it puts back: as a master, the game and the mod managers guarantee it.
    /// </summary>
    public static readonly IReadOnlyList<ModKey> Masters =
        [SourceMods.Skyrim, SourceMods.Update, SourceMods.JksSkyrim, SourceMods.AstronomersLoft];

    private const int InitiallyDisabled = 0x800;

    public static SkyrimMod Build(SourceMods sources)
    {
        var patch = new SkyrimMod(PatchInfo.Key, SkyrimRelease.SkyrimSE, PatchInfo.HeaderVersion);
        patch.ModHeader.Flags |= SkyrimModHeader.HeaderFlag.Small;
        patch.ModHeader.Description = PatchInfo.Description;

        // First, so that the cell and worldspace the references need are the loft's copies: same values as Hearthfire and
        // the Unofficial Patch, while JK's Skyrim carries an older water height.
        var cell = sources.Cell(GardenLayout.Cell, SourceMods.AstronomersLoft).GetOrAddAsOverride(patch);

        foreach (var key in GardenLayout.SwitchedOff)
        {
            Override(key).MajorRecordFlagsRaw |= InitiallyDisabled;
        }

        foreach (var key in GardenLayout.RestoredFromJks)
        {
            Override(key);
        }

        Place(Override(GardenLayout.NorthCut.Key), GardenLayout.NorthCut);
        foreach (var piece in GardenLayout.NewPieces)
        {
            cell.Temporary.Add(Create(piece));
        }

        var southCut = sources.PlacedObject(GardenLayout.NorthCut.Key, SourceMods.JksSkyrim).Record.Duplicate(GardenLayout.SouthCut.Key);
        Place(southCut, GardenLayout.SouthCut);
        cell.Temporary.Add(southCut);

        patch.ModHeader.MasterReferences.SetTo(Masters.Select(m => new MasterReference { Master = m }));
        return patch;

        IPlacedObject Override(FormKey key) => sources.PlacedObject(key, SourceMods.JksSkyrim).GetOrAddAsOverride(patch);
    }

    public static void Write(SkyrimMod patch, string path)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
        patch.WriteToBinary(path, new BinaryWriteParameters
        {
            MastersListContent = MastersListContentOption.NoCheck,
            MastersListOrdering = MastersListOrderingOption.NoCheck,
            NextFormID = NextFormIDOption.Iterate,
        });
    }

    private static PlacedObject Create(NewPiece piece)
    {
        var reference = new PlacedObject(piece.Key, SkyrimRelease.SkyrimSE)
        {
            Placement = new Placement { Position = piece.Position, Rotation = new P3Float(0, 0, piece.Heading) },
            Scale = piece.Scale,
            IsOpenByDefault = piece.OpenByDefault,
        };
        reference.Base.SetTo(piece.Base);
        return reference;
    }

    private static void Place(IPlacedObject box, NavmeshCut cut)
    {
        box.Placement!.Position = cut.Position;
        box.Primitive!.Bounds = new P3Float(box.Primitive.Bounds.X, cut.Length, box.Primitive.Bounds.Z);
    }
}
