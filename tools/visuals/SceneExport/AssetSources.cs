using Mutagen.Bethesda;
using Mutagen.Bethesda.Archives;

namespace SceneExport;

/// <summary>
/// Files by data path: each mod folder in the order given (loose file, then its archives), else the vanilla archives
/// ("Skyrim - *.bsa", then the expansions; a later archive wins a path).
/// </summary>
internal sealed class AssetSources
{
    private static readonly string[] Expansions = ["Dawnguard.bsa", "HearthFires.bsa", "Dragonborn.bsa"];

    private readonly List<Func<string, byte[]?>> _sources = [];

    public AssetSources(string data, IEnumerable<string> folders)
    {
        foreach (var folder in folders)
        {
            _sources.Add(path => Path.Combine(folder, path) is var loose && File.Exists(loose) ? File.ReadAllBytes(loose) : null);
            Add(Directory.GetFiles(folder, "*.bsa").Order(StringComparer.OrdinalIgnoreCase));
        }
        var vanilla = Directory.GetFiles(data, "Skyrim - *.bsa").Order(StringComparer.OrdinalIgnoreCase).ToList();
        if (vanilla.Count == 0)
        {
            throw new UsageException($"no 'Skyrim - *.bsa' archive in {data}");
        }
        Add(vanilla.Concat(Expansions.Select(name => Path.Combine(data, name)).Where(File.Exists)));
    }

    /// <returns>The file's content, or null when no source has it.</returns>
    public byte[]? Read(string path) => _sources.Select(source => source(path)).FirstOrDefault(bytes => bytes is not null);

    private void Add(IEnumerable<string> archives)
    {
        var files = new Dictionary<string, IArchiveFile>(StringComparer.Ordinal);
        foreach (var archive in archives)
        {
            foreach (var file in Archive.CreateReader(GameRelease.SkyrimSE, archive).Files)
            {
                files[file.Path.Replace('\\', '/').ToLowerInvariant()] = file;
            }
        }
        if (files.Count > 0)
        {
            _sources.Add(path => files.GetValueOrDefault(path)?.GetBytes());
        }
    }
}
