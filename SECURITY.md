# Security policy

Report a vulnerability privately:
**[Report a vulnerability](https://github.com/LINDECKER-Charles/skyrim-astromancer-loft-fix/security/advisories/new)**. Do not attach
files of the game or of other mods.

The patch is a plugin without scripts or executable code. In scope: the archive and the pipeline that builds it
(`.github/workflows/`), and the generator (`src/`, `tools/`). Only the latest release gets fixes.

## Verify a release

Download the archive and `SHA256SUMS.txt` into one folder, then run `sha256sum -c SHA256SUMS.txt`.
