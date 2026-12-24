namespace SceneExport;

/// <summary>Data paths as the plugins and meshes write them, brought to "meshes/..." or "textures/...", lowercase.</summary>
internal static class DataPaths
{
    public static string? Mesh(string? path) => Under("meshes/", path);

    public static string? Texture(string? path) => Under("textures/", path);

    private static string? Under(string root, string? path)
    {
        if (string.IsNullOrWhiteSpace(path))
        {
            return null;
        }
        var clean = path.Trim().Replace('\\', '/').ToLowerInvariant();
        var at = clean.LastIndexOf(root, StringComparison.Ordinal);
        return at >= 0 ? clean[at..] : root + clean.TrimStart('/');
    }
}
