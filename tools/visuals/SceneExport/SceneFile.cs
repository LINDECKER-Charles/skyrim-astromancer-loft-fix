using System.Text.Encodings.Web;
using System.Text.Json;

namespace SceneExport;

/// <summary>The content of scene.json, as scene3d.py reads it.</summary>
internal sealed record SceneData(string Place, IReadOnlyList<ObjectOut> Objects, IReadOnlyList<LandOut> Land)
{
    /// <summary>Always empty: actors are not exported.</summary>
    public IReadOnlyList<object> Actors { get; } = [];
}

internal sealed record ObjectOut(string FormKey, string? EditorId, string Winner, string Type, string? Model, double[] Position,
    double[] Rotation, double Scale, bool OpenByDefault, IReadOnlyList<TextureSwap>? Textures, LightOut? Light);

internal sealed record TextureSwap(string Shape, IReadOnlyList<string?> Maps);

internal sealed record LightOut(double Radius, double Fade, int[] Color, bool Spot, string Flags);

/// <param name="Hidden">Quadrants the cell hides: meshes stand in for the ground there.</param>
internal sealed record LandOut(int X, int Y, float[][] Heights, IReadOnlyList<LayerOut> Layers, IReadOnlyList<string> Hidden);

internal sealed record LayerOut(string Quadrant, int Number, IReadOnlyList<string?> Maps, float[]? Opacity);

internal static class SceneFile
{
    private static readonly JsonSerializerOptions Json = new()
    {
        WriteIndented = true,
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
    };

    public static void Write(string path, SceneData scene)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
        File.WriteAllText(path, JsonSerializer.Serialize(scene, Json) + "\n");
    }
}
