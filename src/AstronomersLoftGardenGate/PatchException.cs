namespace AstronomersLoftGardenGate;

/// <summary>A failure to report to the user as is, without a stack trace.</summary>
internal sealed class PatchException(string message) : Exception(message);
