using System.Globalization;

namespace SceneExport;

internal sealed class UsageException(string message) : Exception(message);

/// <summary>A disc of a worldspace, in game units.</summary>
internal readonly record struct Disc(double X, double Y, double Radius)
{
    public bool Reaches(double x, double y, double margin = 0) =>
        Math.Sqrt((x - X) * (x - X) + (y - Y) * (y - Y)) <= Radius + margin;
}

internal sealed record Options(string Data, IReadOnlyList<string> Plugins, IReadOnlyList<string> Assets, string Worldspace, Disc Disc, string Out)
{
    private static readonly string[] Known = ["--data", "--plugins", "--assets", "--worldspace", "--centre", "--radius", "--out"];

    public static Options Parse(IReadOnlyList<string> args)
    {
        var values = new Dictionary<string, string>(StringComparer.Ordinal);
        for (var i = 0; i < args.Count; i += 2)
        {
            if (!Known.Contains(args[i]) || i + 1 >= args.Count)
            {
                throw new UsageException($"unknown option or missing value: {args[i]}");
            }
            values[args[i]] = args[i + 1];
        }

        string Required(string name) => values.GetValueOrDefault(name) ?? throw new UsageException($"{name} is required");

        var centre = Required("--centre").Split(',');
        if (centre.Length != 2)
        {
            throw new UsageException("--centre needs X,Y");
        }
        var data = Required("--data");
        var plugins = Split(Required("--plugins"));
        var assets = Split(values.GetValueOrDefault("--assets") ?? "");
        if (!Directory.Exists(data))
        {
            throw new UsageException($"folder not found: {data}");
        }
        if (plugins.FirstOrDefault(p => !File.Exists(p)) is { } plugin)
        {
            throw new UsageException($"plugin not found: {plugin}");
        }
        if (assets.FirstOrDefault(a => !Directory.Exists(a)) is { } folder)
        {
            throw new UsageException($"folder not found: {folder}");
        }
        return new Options(data, plugins, assets, Required("--worldspace"),
            new Disc(Number(centre[0]), Number(centre[1]), Number(Required("--radius"))), Required("--out"));
    }

    private static string[] Split(string list) =>
        list.Split(';', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);

    private static double Number(string text) =>
        double.TryParse(text, NumberStyles.Float, CultureInfo.InvariantCulture, out var value)
            ? value
            : throw new UsageException($"not a number: {text}");
}
