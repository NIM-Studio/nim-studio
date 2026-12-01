# NIM Studio — Dependencies

This directory contains version-specific dependency inventories
and reproducibility resources for NIM Studio.

## Dependency configuration

The canonical Python dependency declarations are maintained in
[pyproject.toml](../pyproject.toml).

## Release inventories

| Release | Python | Inventory |
| --- | --- | --- |
| v0.1.1-beta | 3.14.5 | [Platform inventories](inventories/v0.1.1-beta/) |

The inventories for v0.1.1-beta were reconstructed from the original
successful GitHub Actions build logs.

## Platforms

- [Windows x86_64](inventories/v0.1.1-beta/windows-x86_64.txt)
- [macOS Intel](inventories/v0.1.1-beta/macos-intel.txt)
- [macOS Apple Silicon](inventories/v0.1.1-beta/macos-arm64.txt)
- [Linux x86_64](inventories/v0.1.1-beta/linux-x86_64.txt)

## Build provenance

- Release: v0.1.1-beta
- Build date: 1 December 2026
- Python: 3.14.5
- PyInstaller: 6.21.0
- GitHub Actions build: 46655056168

[Original build workflow](https://github.com/NIM-Studio/nim-studio/actions/runs/46655056168)

## Inventory scope

Build-environment inventories describe Python packages installed
during executable generation. They do not necessarily represent
every preinstalled component or the exact contents of the
distributed executable.

Dependency lockfiles, binary component manifests and software
bills of materials serve distinct reproducibility purposes.

## Licensing

Third-party components retain their respective licences.

See the [third-party software notices](../legal/THIRD_PARTY_LICENSES.md)
and the [NIM Studio licence](../LICENSE).

## Related resources

- [Installation and packages](../packaging/README.md)
- [Software releases](https://github.com/NIM-Studio/nim-studio/releases)
- [Documentation](https://nim-studio.readthedocs.io/)

## Executable build constraints

The platform-specific files under `constraints/` define exact
versions for dependencies recovered from the successful
v0.1.1-beta executable builds.

The automated build workflow selects the applicable constraints
according to the target platform.

These constraints control recorded dependency versions but are
not complete hash-verified dependency lockfiles.

## Automated build provenance

Each executable build records:

- Python version
- Installed Python distributions
- Machine-readable dependency metadata
- Operating system and architecture
- Source-code commit
- GitHub Actions run identifier
- Available third-party licence metadata and notices

The resulting build-provenance artifacts are uploaded separately
from executable distribution assets.

Installed-distribution inventories must be distinguished from
verified inventories of components contained in the final binaries.
