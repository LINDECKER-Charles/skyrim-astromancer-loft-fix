using System.Text;
using System.Text.RegularExpressions;

namespace SceneExport;

/// <summary>Copies under the output folder the meshes of a scene and every texture they, their swaps and the landscape name.</summary>
internal sealed partial class AssetExporter(AssetSources sources, string output)
{
    // What the renderer paints on a landscape quadrant that names no texture.
    private const string DefaultLandTexture = "textures/landscape/dirt02.dds";

    [GeneratedRegex(@"[\x20-\x7e]{3,}?\.dds", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex TexturePath();

    /// <returns>The data paths no source has.</returns>
    public IReadOnlyList<string> Export(SceneData scene)
    {
        var textures = scene.Objects.SelectMany(o => o.Textures ?? []).SelectMany(t => t.Maps)
            .Concat(scene.Land.SelectMany(l => l.Layers).SelectMany(l => l.Maps))
            .OfType<string>()
            .Append(DefaultLandTexture)
            .ToHashSet(StringComparer.Ordinal);
        var missing = new List<string>();
        foreach (var mesh in scene.Objects.Select(o => o.Model).OfType<string>().Distinct().Order(StringComparer.Ordinal))
        {
            if (Copy(mesh) is not { } bytes)
            {
                missing.Add(mesh);
                continue;
            }
            textures.UnionWith(TexturePath().Matches(Encoding.Latin1.GetString(bytes))
                .Select(m => DataPaths.Texture(m.Value)).OfType<string>());
        }
        missing.AddRange(textures.Order(StringComparer.Ordinal).Where(t => Copy(t) is null));
        return missing;
    }

    private byte[]? Copy(string path)
    {
        var root = Path.GetFullPath(output) + Path.DirectorySeparatorChar;
        var target = Path.GetFullPath(Path.Combine(output, path));
        if (!target.StartsWith(root, StringComparison.OrdinalIgnoreCase))
        {
            throw new InvalidOperationException($"asset path escapes the output folder: {path}");
        }
        var bytes = sources.Read(path);
        if (bytes is not null)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(target)!);
            File.WriteAllBytes(target, bytes);
        }
        return bytes;
    }
}
