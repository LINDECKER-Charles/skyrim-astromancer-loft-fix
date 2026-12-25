using System.IO.Compression;
using Mutagen.Bethesda;
using Mutagen.Bethesda.Plugins;
using Mutagen.Bethesda.Skyrim;
using Noggog;

namespace AstronomersLoftGardenGate.Tests;

/// <summary>The plugin of dist/ is the one that ships: it must match the layout in the source code.</summary>
public sealed class CommittedPluginTests
{
    private static readonly string PluginPath = Path.Combine(AppContext.BaseDirectory, "dist", PatchInfo.Key.FileName);

    [Fact]
    public void Matches_the_layout()
    {
        using var patch = SkyrimMod.CreateFromBinaryOverlay(new ModPath(PluginPath), SkyrimRelease.SkyrimSE);

        Assert.Empty(PatchVerifier.CheckContent(patch));
    }

    [Fact]
    public void Deletes_nothing_and_leaves_navmeshes_alone()
    {
        using var patch = SkyrimMod.CreateFromBinaryOverlay(new ModPath(PluginPath), SkyrimRelease.SkyrimSE);

        Assert.DoesNotContain(patch.EnumerateMajorRecords(), r => r.IsDeleted);
        Assert.Empty(patch.EnumerateMajorRecords<INavigationMeshGetter>());
        Assert.Empty(patch.NavigationMeshInfoMaps);
    }

    [Fact]
    public void Verifier_reports_a_stale_plugin()
    {
        var patch = SkyrimMod.CreateFromBinary(new ModPath(PluginPath), SkyrimRelease.SkyrimSE);
        var gate = patch.EnumerateMajorRecords<IPlacedObject>().Single(r => r.FormKey == GardenLayout.NewPieces[0].Key);
        gate.Scale = 1;
        patch.ModHeader.Flags &= ~SkyrimModHeader.HeaderFlag.Small;

        var problems = PatchVerifier.CheckContent(patch);

        Assert.Equal(2, problems.Count);
        Assert.Contains(problems, p => p.StartsWith(gate.FormKey.ToString(), StringComparison.Ordinal));
    }

    [Fact]
    public void Verifier_reports_a_reference_that_its_enable_parent_keeps_visible()
    {
        var patch = SkyrimMod.CreateFromBinary(new ModPath(PluginPath), SkyrimRelease.SkyrimSE);
        var references = patch.EnumerateMajorRecords<IPlacedObject>().ToDictionary(r => r.FormKey);
        var rocks = references[GardenLayout.PathRocks];
        rocks.Placement!.Position = new P3Float(rocks.Placement.Position.X, rocks.Placement.Position.Y, -3384);
        var wall = references[GardenLayout.StoneWall];
        wall.EnableParent = rocks.EnableParent!.DeepCopy();

        var problems = PatchVerifier.CheckContent(patch);

        Assert.Equal(2, problems.Count);
        Assert.Contains($"{rocks.FormKey}: not buried.", problems);
        Assert.Contains(problems, p => p.StartsWith($"{wall.FormKey}: follows an enable parent", StringComparison.Ordinal));
    }

    [Fact]
    public void Archive_holds_the_plugin_at_its_root_and_the_installer()
    {
        var output = Directory.CreateTempSubdirectory("algg-");
        try
        {
            var banner = Path.Combine(output.FullName, "banner.jpg");
            Assert.Throws<PatchException>(() => ReleasePackager.Package(PluginPath, banner, output.FullName));
            File.WriteAllText(banner, "banner");

            var archive = ReleasePackager.Package(PluginPath, banner, output.FullName);

            using var zip = ZipFile.OpenRead(archive);
            Assert.Equal(
                [PatchInfo.Key.FileName.String, FomodInstaller.InfoPath, FomodInstaller.ModuleConfigPath, FomodInstaller.BannerPath],
                zip.Entries.Select(e => e.FullName));
            Assert.Equal(new FileInfo(PluginPath).Length, zip.Entries[0].Length);
            Assert.EndsWith($"  {Path.GetFileName(archive)}\n", File.ReadAllText(Path.Combine(output.FullName, "SHA256SUMS.txt")), StringComparison.Ordinal);
        }
        finally
        {
            output.Delete(recursive: true);
        }
    }
}
