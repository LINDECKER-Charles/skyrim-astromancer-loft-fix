using Mutagen.Bethesda;
using Mutagen.Bethesda.Plugins;
using Mutagen.Bethesda.Plugins.Cache;
using Mutagen.Bethesda.Skyrim;

namespace SceneExport;

/// <summary>Plugins opened read-only in the order given; the link cache resolves to the last one defining a record.</summary>
internal sealed class LoadOrder : IDisposable
{
    private readonly List<ISkyrimModGetter> _mods;

    private LoadOrder(List<ISkyrimModGetter> mods)
    {
        _mods = mods;
        Cache = mods.ToImmutableLinkCache<ISkyrimMod, ISkyrimModGetter>();
    }

    public IReadOnlyList<ISkyrimModGetter> Mods => _mods;

    public ILinkCache<ISkyrimMod, ISkyrimModGetter> Cache { get; }

    public static LoadOrder Open(IEnumerable<string> plugins) =>
        new(plugins.Select(path => (ISkyrimModGetter)SkyrimMod.CreateFromBinaryOverlay(new ModPath(path), SkyrimRelease.SkyrimSE)).ToList());

    public T? Resolve<T>(FormKey key) where T : class, ISkyrimMajorRecordGetter =>
        Cache.TryResolve<T>(key, out var record) ? record : null;

    public void Dispose()
    {
        foreach (var mod in _mods.OfType<IDisposable>())
        {
            mod.Dispose();
        }
    }
}
