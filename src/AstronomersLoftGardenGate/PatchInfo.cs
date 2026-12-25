using Mutagen.Bethesda.Plugins;

namespace AstronomersLoftGardenGate;

/// <summary>Identity of the released plugin.</summary>
internal static class PatchInfo
{
    /// <summary>Only source of the version: archive name, git tag and changelog section.</summary>
    public const string Version = "1.2.1";

    public const string Description =
        "Garden gate in front of Astronomer's Loft in JK's Skyrim. Load after JKs Skyrim.esp and loftattic.esp.";

    /// <summary>
    /// HEDR version. New records stay in 0x800-0xFFF, the light plugin range that every runtime reads, so the extended
    /// range of 1.71 (which 1.5.97 cannot load) is not needed.
    /// </summary>
    public const float HeaderVersion = 1.70f;

    public static readonly ModKey Key = new("AstronomersLoftGardenGate", ModType.Plugin);
}
