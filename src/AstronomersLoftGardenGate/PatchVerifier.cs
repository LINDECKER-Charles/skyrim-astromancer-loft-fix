using Mutagen.Bethesda;
using Mutagen.Bethesda.Plugins;
using Mutagen.Bethesda.Plugins.Records;
using Mutagen.Bethesda.Skyrim;

namespace AstronomersLoftGardenGate;

/// <summary>Reads a built plugin back and checks it holds what <see cref="GardenLayout"/> declares, and nothing else.</summary>
internal static class PatchVerifier
{
    private const uint LightFormIdMin = 0x800;
    private const uint LightFormIdMax = 0xFFF;

    /// <summary>Checks that need no other plugin, so that CI runs them on the committed one.</summary>
    public static IReadOnlyList<string> CheckContent(ISkyrimModGetter patch)
    {
        var problems = new List<string>();
        if (!patch.ModHeader.Flags.HasFlag(SkyrimModHeader.HeaderFlag.Small))
        {
            problems.Add("The plugin is not flagged as light (ESL).");
        }

        if (Math.Abs(patch.ModHeader.Stats.Version - PatchInfo.HeaderVersion) > 0.001f)
        {
            problems.Add($"Header version {patch.ModHeader.Stats.Version} instead of {PatchInfo.HeaderVersion}.");
        }

        var masters = patch.ModHeader.MasterReferences.Select(m => m.Master).ToList();
        if (!masters.SequenceEqual(PatchBuilder.Masters))
        {
            problems.Add($"Masters {string.Join(", ", masters)} instead of {string.Join(", ", PatchBuilder.Masters)}.");
        }

        var records = patch.EnumerateMajorRecords().ToDictionary(r => r.FormKey);
        var expected = ExpectedRecords().ToHashSet();
        problems.AddRange(records.Keys.Where(k => !expected.Contains(k)).Select(k => $"{k}: unexpected record."));
        problems.AddRange(expected.Where(k => !records.ContainsKey(k)).Select(k => $"{k}: missing record."));
        problems.AddRange(records.Keys
            .Where(k => k.ModKey == patch.ModKey && k.ID is < LightFormIdMin or > LightFormIdMax && k.ModKey == patch.ModKey)
            .Select(k => $"{k}: outside the FormID range of light plugins."));

        foreach (var piece in GardenLayout.NewPieces.Where(p => records.ContainsKey(p.Key)))
        {
            var reference = (IPlacedObjectGetter)records[piece.Key];
            if (reference.Base.FormKey != piece.Base
                || reference.Placement?.Position != piece.Position
                || reference.Placement.Rotation != piece.Rotation
                || reference.Scale != piece.Scale
                || reference.IsOpenByDefault != piece.OpenByDefault)
            {
                problems.Add($"{piece.Key}: differs from the layout, the plugin is out of date.");
            }
        }

        foreach (var cut in new[] { GardenLayout.NorthCut, GardenLayout.SouthCut }.Where(c => records.ContainsKey(c.Key)))
        {
            var reference = (IPlacedObjectGetter)records[cut.Key];
            if (reference.Placement?.Position != cut.Position || reference.Primitive?.Bounds.Y != cut.Length)
            {
                problems.Add($"{cut.Key}: differs from the layout, the plugin is out of date.");
            }
        }

        problems.AddRange(GardenLayout.SwitchedOff.Concat(GardenLayout.RestoredFromJks)
            .Where(k => records.TryGetValue(k, out var r) && !((ISkyrimMajorRecordGetter)r).SkyrimMajorRecordFlags.HasFlag(SkyrimMajorRecord.SkyrimMajorRecordFlag.InitiallyDisabled))
            .Select(k => $"{k}: not switched off."));

        foreach (var key in GardenLayout.SwitchedOff.Where(records.ContainsKey))
        {
            var reference = (IPlacedObjectGetter)records[key];
            if (GardenLayout.Buried.TryGetValue(key, out var height))
            {
                if (reference.Placement?.Position.Z != height)
                {
                    problems.Add($"{key}: not buried.");
                }
            }
            else if (reference.EnableParent is not null)
            {
                problems.Add($"{key}: follows an enable parent, its flag does not hide it.");
            }
        }

        return problems;
    }

    /// <summary>Compares every override with the version it comes from: only the declared fields may differ.</summary>
    public static IReadOnlyList<string> CheckAgainstSources(ISkyrimModGetter patch, SourceMods sources)
    {
        var problems = new List<string>();
        var cut = new PlacedObject.TranslationMask(defaultOn: true) { Placement = false, Primitive = false };
        var switchedOff = new PlacedObject.TranslationMask(defaultOn: true) { MajorRecordFlagsRaw = false, SkyrimMajorRecordFlags = false };
        var buried = new PlacedObject.TranslationMask(defaultOn: true)
        {
            MajorRecordFlagsRaw = false, SkyrimMajorRecordFlags = false, Placement = false,
        };
        var same = new PlacedObject.TranslationMask(defaultOn: true);

        foreach (var reference in patch.EnumerateMajorRecords<IPlacedObjectGetter>())
        {
            if (!sources.Cache.TryResolve<IPlaceableObjectGetter>(reference.Base.FormKey, out _))
            {
                problems.Add($"{reference.FormKey}: unknown base object {reference.Base.FormKey}.");
            }

            if (reference.FormKey.ModKey == patch.ModKey)
            {
                continue;
            }

            var mask = reference.FormKey == GardenLayout.NorthCut.Key ? cut
                : GardenLayout.Buried.ContainsKey(reference.FormKey) ? buried
                : GardenLayout.SwitchedOff.Contains(reference.FormKey) ? switchedOff
                : same;
            var source = sources.PlacedObject(reference.FormKey, GardenLayout.VersionOf(reference.FormKey)).Record;
            if (!reference.Equals(source, mask)
                || (GardenLayout.Buried.ContainsKey(reference.FormKey) && !MovedOnlyInHeight(reference.Placement, source.Placement)))
            {
                problems.Add($"{reference.FormKey}: changes more than the layout declares.");
            }
        }

        var cellMask = new Cell.TranslationMask(defaultOn: true)
        {
            Persistent = false, Temporary = false, NavigationMeshes = false, Landscape = false,
            Timestamp = false, UnknownGroupData = false,
            PersistentTimestamp = false, PersistentUnknownGroupData = false,
            TemporaryTimestamp = false, TemporaryUnknownGroupData = false,
        };
        var cell = patch.EnumerateMajorRecords<ICellGetter>().Single();
        if (!cell.Equals(sources.Cell(cell.FormKey, SourceMods.AstronomersLoft).Record, cellMask))
        {
            problems.Add($"{cell.FormKey}: the cell's own fields changed.");
        }

        return problems;
    }

    private static bool MovedOnlyInHeight(IPlacementGetter? placement, IPlacementGetter? source) =>
        placement is not null && source is not null
        && placement.Rotation == source.Rotation
        && placement.Position.X == source.Position.X
        && placement.Position.Y == source.Position.Y;

    private static IEnumerable<FormKey> ExpectedRecords() =>
        GardenLayout.SwitchedOff
            .Concat(GardenLayout.RestoredFromJks)
            .Concat(GardenLayout.NewPieces.Select(p => p.Key))
            .Append(GardenLayout.NorthCut.Key)
            .Append(GardenLayout.SouthCut.Key)
            .Append(GardenLayout.Cell)
            .Append(GardenLayout.Worldspace);
}
