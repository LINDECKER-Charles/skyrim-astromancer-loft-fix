using System.IO.Compression;
using System.Security.Cryptography;

namespace AstronomersLoftGardenGate;

/// <summary>
/// Release archive of the committed plugin, at the root of the zip so that mod managers install it as is. Fixed
/// timestamp: the same plugin gives the same archive.
/// </summary>
internal static class ReleasePackager
{
    private static readonly DateTimeOffset EntryTimestamp = new(2026, 1, 1, 0, 0, 0, TimeSpan.Zero);

    public static string Package(string pluginPath, string outputDirectory)
    {
        Directory.CreateDirectory(outputDirectory);
        var archivePath = Path.Combine(outputDirectory, $"{PatchInfo.Key.Name}-{PatchInfo.Version}.zip");
        using (var zip = new ZipArchive(File.Create(archivePath), ZipArchiveMode.Create))
        {
            var entry = zip.CreateEntry(PatchInfo.Key.FileName, CompressionLevel.SmallestSize);
            entry.LastWriteTime = EntryTimestamp;
            using var content = entry.Open();
            content.Write(File.ReadAllBytes(pluginPath));
        }

        // Format of sha256sum, so that `sha256sum -c` checks a download.
        var sha256 = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(archivePath)));
        File.WriteAllText(Path.Combine(outputDirectory, "SHA256SUMS.txt"), $"{sha256}  {Path.GetFileName(archivePath)}\n");
        return archivePath;
    }
}
