using SceneExport;

// Exports a disc of a worldspace as the engine assembles it over the plugins given, last one wins. Read-only on every input.
//   --data DIR        the game's Data folder (vanilla archives)
//   --plugins LIST    ";"-separated plugin files, in load order
//   --assets LIST     ";"-separated mod folders, searched in this order (loose files, then their .bsa) before the vanilla ones
//   --worldspace ID   EditorID of the worldspace
//   --centre X,Y      centre of the disc, game units
//   --radius UNITS    radius of the disc
//   --out DIR         receives scene.json and, under data/, the meshes and textures it names
try
{
    var options = Options.Parse(args);
    using var order = LoadOrder.Open(options.Plugins);
    var scene = new WorldScene(order, options.Worldspace, options.Disc).Read();
    var assets = new AssetSources(options.Data, options.Assets);
    var missing = new AssetExporter(assets, Path.Combine(options.Out, "data")).Export(scene);
    SceneFile.Write(Path.Combine(options.Out, "scene.json"), scene);
    Console.WriteLine($"{options.Worldspace}: {scene.Objects.Count} objects ({scene.Objects.Count(o => o.Light is not null)} lights), "
        + $"{scene.Land.Count} landscapes, {missing.Count} missing -> {options.Out}");
    foreach (var path in missing)
    {
        Console.WriteLine($"  missing {path}");
    }
    return 0;
}
catch (UsageException e)
{
    Console.Error.WriteLine(e.Message);
    Console.Error.WriteLine("usage: SceneExport --data DIR --plugins \"A.esm;B.esp\" [--assets \"DIR;DIR\"] --worldspace EDITORID"
        + " --centre X,Y --radius UNITS --out DIR");
    return 2;
}
