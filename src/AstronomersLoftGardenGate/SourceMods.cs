using Mutagen.Bethesda;
using Mutagen.Bethesda.Plugins;
using Mutagen.Bethesda.Plugins.Cache;
using Mutagen.Bethesda.Skyrim;

namespace AstronomersLoftGardenGate;

/// <summary>
/// The smallest load order the patch depends on: the official masters, JK's Skyrim, then Astronomer's Loft. The patch is
/// always built from it, never from a player's load order, so that no other mod can leak into the records.
/// </summary>
internal sealed class SourceMods : IDisposable
{
    public static readonly ModKey Skyrim = ModKey.FromFileName("Skyrim.esm");
    public static readonly ModKey Update = ModKey.FromFileName("Update.esm");
    public static readonly ModKey JksSkyrim = ModKey.FromFileName("JKs Skyrim.esp");
    public static readonly ModKey AstronomersLoft = ModKey.FromFileName("loftattic.esp");

    private static readonly ModKey[] Official =
    [
        Skyrim, Update, ModKey.FromFileName("Dawnguard.esm"), ModKey.FromFileName("HearthFires.esm"), ModKey.FromFileName("Dragonborn.esm"),
    ];

    private readonly List<ISkyrimModDisposableGetter> _mods;

    private SourceMods(List<ISkyrimModDisposableGetter> mods)
    {
        _mods = mods;
        Cache = mods.ToImmutableLinkCache<ISkyrimMod, ISkyrimModGetter>();
    }

    public ILinkCache<ISkyrimMod, ISkyrimModGetter> Cache { get; }

    /// <param name="dataDirectory">Data folder of the game, for the official masters.</param>
    /// <param name="jksSkyrim">Path of <c>JKs Skyrim.esp</c>.</param>
    /// <param name="astronomersLoft">Path of <c>loftattic.esp</c>.</param>
    public static SourceMods Open(string dataDirectory, string jksSkyrim, string astronomersLoft)
    {
        var paths = Official.Select(k => Path.Combine(dataDirectory, k.FileName)).Append(jksSkyrim).Append(astronomersLoft).ToList();
        var missing = paths.Where(p => !File.Exists(p)).ToList();
        if (missing.Count > 0)
        {
            throw new PatchException($"Plugin not found: {string.Join(", ", missing)}");
        }

        var mods = new List<ISkyrimModDisposableGetter>();
        try
        {
            mods.AddRange(paths.Select(p => SkyrimMod.CreateFromBinaryOverlay(new ModPath(p), SkyrimRelease.SkyrimSE)));
            return new SourceMods(mods);
        }
        catch
        {
            mods.ForEach(m => m.Dispose());
            throw;
        }
    }

    public IModContext<ISkyrimMod, ISkyrimModGetter, IPlacedObject, IPlacedObjectGetter> PlacedObject(FormKey key, ModKey version) =>
        Cache.ResolveAllContexts<IPlacedObject, IPlacedObjectGetter>(key).FirstOrDefault(c => c.ModKey == version)
        ?? throw new PatchException($"{version.FileName} has no version of the reference {key}: unsupported version of the mod?");

    public IModContext<ISkyrimMod, ISkyrimModGetter, ICell, ICellGetter> Cell(FormKey key, ModKey version) =>
        Cache.ResolveAllContexts<ICell, ICellGetter>(key).FirstOrDefault(c => c.ModKey == version)
        ?? throw new PatchException($"{version.FileName} has no version of the cell {key}: unsupported version of the mod?");

    public void Dispose() => _mods.ForEach(m => m.Dispose());
}
