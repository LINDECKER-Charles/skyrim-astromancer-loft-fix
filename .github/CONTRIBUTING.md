# Contributing

## Setup

You need the .NET 10 SDK. Generating the plugin also needs Skyrim Special Edition, JK's Skyrim 1.7 and Astronomer's
Loft 1.3; the tests do not.

```sh
export SKYRIM_DATA="<game>/Data"
export JKS_SKYRIM="<mods>/JK's Skyrim/JKs Skyrim.esp"
export ASTRONOMERS_LOFT="<mods>/Astronomer's Loft/loftattic.esp"

dotnet run --project src/AstronomersLoftGardenGate -- build   # writes and verifies dist/AstronomersLoftGardenGate.esp
dotnet test --solution AstronomersLoftGardenGate.slnx
```

## Rules

- Never edit the plugin by hand. `src/AstronomersLoftGardenGate/GardenLayout.cs` describes everything it changes; run
  `build` and commit `dist/` with the change.
- Never add a file of the game or of another mod, even converted.
- Switch references off, do not delete them. Leave navmeshes alone.
- FormIDs of released records never change.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org/), in French, with the scopes listed in
  `CLAUDE.md`. Branches are named `type/short-description` and merged into `main` by pull request.

## Release

1. Raise `PatchInfo.Version`, run `build`, commit `dist/`.
2. Date the section of the version in `.github/CHANGELOG.md`.
3. Merge into `main`: CI publishes the GitHub release with the archive and its checksum.
