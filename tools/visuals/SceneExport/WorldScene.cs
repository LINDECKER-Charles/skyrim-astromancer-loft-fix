using System.Text.RegularExpressions;
using Mutagen.Bethesda.Plugins;
using Mutagen.Bethesda.Plugins.Records;
using Mutagen.Bethesda.Skyrim;

namespace SceneExport;

/// <summary>
/// The references and landscape of a disc of a worldspace. Every cell of every plugin is walked and the last version of a
/// reference wins before anything is filtered: an override that moves or disables it hides the earlier one.
/// </summary>
internal sealed partial class WorldScene(LoadOrder order, string worldspace, Disc disc)
{
    private const int CellUnits = 4096;
    private const int ParentDepth = 8;

    // Order of the bits of a cell's hidden-quadrant flags.
    private static readonly string[] Quadrants = ["BottomLeft", "BottomRight", "TopLeft", "TopRight"];

    // The player reference has no record; it is always enabled.
    private static readonly FormKey PlayerRef = FormKey.Factory("000014:Skyrim.esm");

    // Engine markers and helpers: never visible in game.
    [GeneratedRegex(@"(^|/)(marker|effects/fxcameraattach)|marker[^/]*\.nif$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex HelperMesh();

    [GeneratedRegex(@"^(xmarker|collisionmarker|planemarker|roommarker|portalmarker)", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex HelperBase();

    public SceneData Read()
    {
        var key = order.Mods.SelectMany(m => m.Worldspaces).FirstOrDefault(w => w.EditorID == worldspace)?.FormKey
            ?? throw new UsageException($"no worldspace {worldspace}");
        var refs = new Dictionary<FormKey, (IPlacedObjectGetter Placed, ModKey Winner)>();
        var land = new Dictionary<(int X, int Y), LandOut>();
        var hidden = new Dictionary<(int X, int Y), IReadOnlyList<string>>();
        foreach (var mod in order.Mods)
        {
            foreach (var world in mod.Worldspaces.Where(w => w.FormKey == key))
            {
                var cells = world.SubCells.SelectMany(b => b.Items).SelectMany(s => s.Items).ToList();
                foreach (var cell in world.TopCell is { } top ? cells.Prepend(top) : cells)
                {
                    foreach (var placed in cell.Persistent.Concat(cell.Temporary).OfType<IPlacedObjectGetter>())
                    {
                        refs[placed.FormKey] = (placed, mod.ModKey);
                    }
                }
                foreach (var cell in cells)
                {
                    if (cell.Grid is { } grid)
                    {
                        hidden[(grid.Point.X, grid.Point.Y)] = Hidden((uint)grid.Flags);
                    }
                    if (Land(cell) is { } quad)
                    {
                        land[(quad.X, quad.Y)] = quad;
                    }
                }
            }
        }
        var objects = refs.Values
            .Where(r => !r.Placed.IsDeleted && IsEnabled(r.Placed))
            .Select(r => Object(r.Placed, r.Winner))
            .OfType<ObjectOut>()
            .OrderBy(o => o.FormKey, StringComparer.Ordinal)
            .ToList();
        var quads = land.Values.Where(Touches).OrderBy(l => l.X).ThenBy(l => l.Y)
            .Select(l => l with { Hidden = hidden[(l.X, l.Y)] })
            .ToList();
        return new SceneData(worldspace, objects, quads);
    }

    private bool Touches(LandOut land) => disc.Reaches(
        Math.Clamp(disc.X, land.X * CellUnits, (land.X + 1) * CellUnits),
        Math.Clamp(disc.Y, land.Y * CellUnits, (land.Y + 1) * CellUnits));

    private static bool IsInitiallyDisabled(IPlacedGetter placed) =>
        (placed.MajorRecordFlagsRaw & (int)SkyrimMajorRecord.SkyrimMajorRecordFlag.InitiallyDisabled) != 0;

    /// <summary>A reference with an enable parent takes its state from it: its own flag only counts without one.</summary>
    private bool IsEnabled(IPlacedGetter placed, int depth = 0)
    {
        var parent = placed switch
        {
            IPlacedObjectGetter o => o.EnableParent,
            IPlacedNpcGetter n => n.EnableParent,
            _ => null,
        };
        if (parent is null || depth >= ParentDepth)
        {
            return !IsInitiallyDisabled(placed);
        }
        bool parentEnabled;
        if (parent.Reference.FormKey == PlayerRef)
        {
            parentEnabled = true;
        }
        else if (order.Cache.TryResolve<IPlacedGetter>(parent.Reference.FormKey, out var target))
        {
            parentEnabled = !target.IsDeleted && IsEnabled(target, depth + 1);
        }
        else
        {
            return !IsInitiallyDisabled(placed);
        }
        return parentEnabled != parent.Flags.HasFlag(EnableParent.Flag.SetEnableStateToOppositeOfParent);
    }

    private ObjectOut? Object(IPlacedObjectGetter placed, ModKey winner)
    {
        if (placed.Placement is not { } at || order.Resolve<ISkyrimMajorRecordGetter>(placed.Base.FormKey) is not { } form
            || (form.EditorID is { } id && HelperBase().IsMatch(id)))
        {
            return null;
        }
        var scale = placed.Scale ?? 1f;
        if (!disc.Reaches(at.Position.X, at.Position.Y, Reach(form) * scale))
        {
            return null;
        }
        var light = form is ILightGetter l ? Light(l, placed) : null;
        var model = (form as IModeledGetter)?.Model;
        var mesh = DataPaths.Mesh(model?.File.GivenPath);
        if (mesh is not null && HelperMesh().IsMatch(mesh))
        {
            mesh = null;
        }
        if (light is null && mesh is null)
        {
            return null;
        }
        return new ObjectOut(placed.FormKey.ToString(), form.EditorID, winner.FileName.String, TypeName(form), mesh,
            [Round(at.Position.X), Round(at.Position.Y), Round(at.Position.Z)],
            [Math.Round(at.Rotation.X, 5), Math.Round(at.Rotation.Y, 5), Math.Round(at.Rotation.Z, 5)],
            Round(scale), placed.IsOpenByDefault, Swaps(model), light);
    }

    // Horizontal reach of a base around its pivot: large walls and terrain pieces often start outside the disc.
    private static double Reach(ISkyrimMajorRecordGetter form)
    {
        if (form is not IObjectBoundedGetter { ObjectBounds: { } b })
        {
            return 0;
        }
        double x = Math.Max(Math.Abs((int)b.First.X), Math.Abs((int)b.Second.X));
        double y = Math.Max(Math.Abs((int)b.First.Y), Math.Abs((int)b.Second.Y));
        return Math.Sqrt(x * x + y * y);
    }

    private static string TypeName(IMajorRecordGetter record)
    {
        var name = record.GetType().Name;
        return name.EndsWith("BinaryOverlay", StringComparison.Ordinal) ? name[..^"BinaryOverlay".Length] : name;
    }

    private static double Round(float v) => Math.Round(v, 3);

    private List<TextureSwap>? Swaps(IModelGetter? model) =>
        model?.AlternateTextures is { Count: > 0 } swaps
            ? swaps.Select(s => new TextureSwap(s.Name, Maps(s.NewTexture.FormKey))).ToList()
            : null;

    private List<string?> Maps(FormKey textureSet) =>
        order.Resolve<ITextureSetGetter>(textureSet) is { } set
            ? [DataPaths.Texture(set.Diffuse?.GivenPath), DataPaths.Texture(set.NormalOrGloss?.GivenPath),
                DataPaths.Texture(set.GlowOrDetailMap?.GivenPath)]
            : [];

    private static LightOut Light(ILightGetter light, IPlacedObjectGetter placed) => new(
        placed.Radius is { } r and > 0 ? Round(r) + light.Radius : light.Radius,
        Round(light.FadeValue), [light.Color.R, light.Color.G, light.Color.B],
        light.Flags.HasFlag(Mutagen.Bethesda.Skyrim.Light.Flag.ShadowSpotlight), light.Flags.ToString());

    // ------------------------------------------------------------------ landscape
    private static List<string> Hidden(uint flags) => Quadrants.Where((_, i) => (flags & (1u << i)) != 0).ToList();

    private LandOut? Land(ICellGetter cell)
    {
        if (cell.Grid is not { } grid || cell.Landscape is not { VertexHeightMap: { } heights } land)
        {
            return null;
        }
        var map = Decode(heights);
        var rows = Enumerable.Range(0, 33).Select(y => Enumerable.Range(0, 33).Select(x => map[x, y]).ToArray()).ToArray();
        var layers = land.Layers.Select(l => new LayerOut(
            l.Header?.Quadrant.ToString() ?? "", l.Header?.LayerNumber ?? 0,
            order.Resolve<ILandscapeTextureGetter>(l.Header?.Texture.FormKey ?? FormKey.Null) is { } texture
                ? Maps(texture.TextureSet.FormKey) : [],
            (l as IAlphaLayerGetter)?.AlphaLayerData is { } alpha ? Alpha(alpha) : null)).ToList();
        return new LandOut(grid.Point.X, grid.Point.Y, rows, layers, []);
    }

    // VHGT: an offset, then 33x33 signed deltas; the first delta of a row continues the previous row's first height.
    // Heights are in units of 8 game units. Index [x, y], y = 0 on the south edge.
    private static float[,] Decode(ILandscapeVertexHeightMapGetter vhgt)
    {
        var map = vhgt.HeightMap;
        var result = new float[33, 33];
        var rowStart = vhgt.Offset;
        for (var y = 0; y < 33; y++)
        {
            rowStart += unchecked((sbyte)map[0, y]);
            var h = rowStart;
            result[0, y] = h * 8;
            for (var x = 1; x < 33; x++)
            {
                h += unchecked((sbyte)map[x, y]);
                result[x, y] = h * 8;
            }
        }
        return result;
    }

    // VTXT: opacity of the painted vertices of the quadrant's 17x17 grid; the others are transparent.
    private static float[] Alpha(IEnumerable<IAlphaLayerDataGetter> data)
    {
        var grid = new float[17 * 17];
        foreach (var vertex in data.Where(v => v.Position < 17 * 17))
        {
            grid[vertex.Position] = vertex.Opacity;
        }
        return grid;
    }
}
