using AstronomersLoftGardenGate;
using Mutagen.Bethesda.Plugins;
using Mutagen.Bethesda.Skyrim;

const string Usage = """
    build      generates dist/AstronomersLoftGardenGate.esp, then runs verify
    verify     reads the plugin back and compares it with the mods it patches
    package    checks the committed plugin and writes artifacts/*.zip (needs neither the game nor the mods)
    version    prints the version

    build and verify read three environment variables:
      SKYRIM_DATA        Data folder of Skyrim Special Edition
      JKS_SKYRIM         path of "JKs Skyrim.esp"
      ASTRONOMERS_LOFT   path of "loftattic.esp"
    """;

var plugin = Path.Combine("dist", PatchInfo.Key.FileName);
try
{
    switch (args)
    {
        case ["build"]:
            using (var sources = OpenSources())
            {
                PatchBuilder.Write(PatchBuilder.Build(sources), plugin);
                return Verify(sources);
            }

        case ["verify"]:
            using (var sources = OpenSources())
            {
                return Verify(sources);
            }

        case ["package"]:
            if (Report(ReadPlugin(PatchVerifier.CheckContent)) is not 0 and var failure)
            {
                return failure;
            }

            Console.WriteLine(ReleasePackager.Package(plugin, Path.Combine("docs", "images", "banner.jpg"), "artifacts"));
            return 0;

        case ["version"]:
            Console.WriteLine(PatchInfo.Version);
            return 0;

        default:
            Console.WriteLine(Usage);
            return args is [] or ["--help"] ? 0 : 2;
    }
}
catch (Exception e) when (e is PatchException or IOException)
{
    Console.Error.WriteLine(e.Message);
    return 1;
}

int Verify(SourceMods sources) =>
    Report(ReadPlugin(p => [.. PatchVerifier.CheckContent(p), .. PatchVerifier.CheckAgainstSources(p, sources)]));

IReadOnlyList<string> ReadPlugin(Func<ISkyrimModGetter, IReadOnlyList<string>> check)
{
    if (!File.Exists(plugin))
    {
        throw new PatchException($"{plugin} not found: run build from the root of the repository.");
    }

    using var patch = SkyrimMod.CreateFromBinaryOverlay(new ModPath(plugin), SkyrimRelease.SkyrimSE);
    return check(patch);
}

int Report(IReadOnlyList<string> problems)
{
    foreach (var problem in problems)
    {
        Console.Error.WriteLine(problem);
    }

    Console.WriteLine(problems.Count == 0 ? $"{plugin}: no problem found" : $"{plugin}: {problems.Count} problem(s)");
    return problems.Count == 0 ? 0 : 1;
}

static SourceMods OpenSources() =>
    SourceMods.Open(Variable("SKYRIM_DATA"), Variable("JKS_SKYRIM"), Variable("ASTRONOMERS_LOFT"));

static string Variable(string name) =>
    Environment.GetEnvironmentVariable(name) is { Length: > 0 } value ? value : throw new PatchException($"Set the environment variable {name}.\n\n{Usage}");
