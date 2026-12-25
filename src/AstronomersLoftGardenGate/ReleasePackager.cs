using System.IO.Compression;
using System.Security.Cryptography;

namespace AstronomersLoftGardenGate;

/// <summary>
/// Release archive of the committed plugin, at the root of the zip, with the installer that thanks the player (see
/// <see cref="FomodInstaller"/>). Fixed timestamp: the same files give the same archive.
/// </summary>
internal static class ReleasePackager
{
    private static readonly DateTimeOffset EntryTimestamp = new(2026, 1, 1, 0, 0, 0, TimeSpan.Zero);

    /// <param name="bannerPath">JPEG shown by the installer.</param>
    public static string Package(string pluginPath, string bannerPath, string outputDirectory)
    {
        if (!File.Exists(bannerPath))
        {
            throw new PatchException($"{bannerPath} not found: banner of the installer.");
        }

        string pluginName = PatchInfo.Key.FileName;
        List<(string Path, byte[] Content)> entries =
        [
            (pluginName, File.ReadAllBytes(pluginPath)),
            .. FomodInstaller.Entries(PatchInfo.Version, [pluginName], File.ReadAllBytes(bannerPath)),
        ];
        Directory.CreateDirectory(outputDirectory);
        var archivePath = Path.Combine(outputDirectory, $"{PatchInfo.Key.Name}-{PatchInfo.Version}.zip");
        using (var zip = new ZipArchive(File.Create(archivePath), ZipArchiveMode.Create))
        {
            foreach (var (path, content) in entries)
            {
                var entry = zip.CreateEntry(path, CompressionLevel.SmallestSize);
                entry.LastWriteTime = EntryTimestamp;
                using var stream = entry.Open();
                stream.Write(content);
            }
        }

        // Format of sha256sum, so that `sha256sum -c` checks a download.
        var sha256 = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(archivePath)));
        File.WriteAllText(Path.Combine(outputDirectory, "SHA256SUMS.txt"), $"{sha256}  {Path.GetFileName(archivePath)}\n");
        return archivePath;
    }
}
