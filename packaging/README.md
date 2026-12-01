<div align="center">
  <img src="../src/nim_studio/assets/NIMlogo.png" alt="NIM Studio" width="220">
  <h1>Download & Installation</h1>
  <p><strong>Neuroinformatics Management Studio</strong><br>Standalone desktop application for research data management</p>
  <img src="https://img.shields.io/badge/license-GPL--3.0-blue" alt="GPL-3.0">
  <img src="https://img.shields.io/badge/status-Beta-orange" alt="Beta">
  <img src="https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey" alt="Platforms">
</div>

<p align="center">
  <a href="https://github.com/NIM-Studio/nim-studio/actions/workflows/build.yml">
    <img src="https://github.com/NIM-Studio/nim-studio/actions/workflows/build.yml/badge.svg" alt="Build NIM Studio executables">
  <a href="https://github.com/NIM-Studio/nim-studio/actions/workflows/release.yml">
    <img src="https://github.com/NIM-Studio/nim-studio/actions/workflows/release.yml/badge.svg" alt="Prepare NIM Studio release">
  </a>
</p>
---

## Choose your download

Visit the [NIM Studio releases page](https://github.com/NIM-Studio/nim-studio/releases) and select the file corresponding to your operating system and processor. The filenames below describe the planned v0.1.1-beta distributions; downloads become available when the release is published.

| Operating system | Architecture | Release asset |
| :--- | :--- | :--- |
| 🪟 Windows | 64-bit / x86_64 | `NIM-Studio-v0.1.1-beta-Windows.exe` |
| 🍎 macOS — Intel | x86_64 | `NIM-Studio-v0.1.1-beta-macOS-Intel-unsigned.dmg` |
| 🍎 macOS — Apple Silicon | arm64 | `NIM-Studio-v0.1.1-beta-macOS-AppleSilicon-unsigned.dmg` |
| 🐧 Linux | x86_64 | `NIM-Studio-v0.1.1-beta-Linux-x86_64.AppImage` |

The standalone distributions are designed to bundle Python, Qt, application resources and required Python dependencies. No separate Python, Git or development environment is intended to be necessary. Operating-system compatibility and system library requirements may vary; consult the release notes for validated configurations.

> **Important:** Select the executable asset for your platform, not the automatically generated **Source code (zip)** or **Source code (tar.gz)** archives.

---

## 🪟 Windows

**Download:** [Windows release assets](https://github.com/NIM-Studio/nim-studio/releases)

1. Download the Windows `.exe` file.
2. Save it in a folder of your choice.
3. Double-click the executable to launch NIM Studio. No installer is intended to be required.

Alternatively, launch it from PowerShell:

```powershell
Set-Location "$HOME\Downloads"
.\NIM-Studio-v0.1.1-beta-Windows.exe
```

If Windows SmartScreen displays a warning, verify that the file came from the official repository and check its published checksum before deciding whether to run it. Do not disable system-wide security protections. Institutional devices may require IT approval.

---

## 🍎 macOS — Intel & Apple Silicon

### Step 1 · Identify your Mac architecture

Open **Terminal** (Applications → Utilities → Terminal) and run:

```bash
uname -m
```

| Terminal output | Your architecture | Choose |
| :--- | :--- | :--- |
| `arm64` | Apple Silicon (M-series) | **AppleSilicon** `.dmg` |
| `x86_64` | Intel, or a terminal running under Rosetta | **Intel** `.dmg` if your Mac has an Intel processor |

If you are unsure, open **Apple menu → About This Mac**. An Apple M-series chip requires the Apple Silicon build; an Intel processor requires the Intel build. On an Apple Silicon Mac, a terminal running under Rosetta may report `x86_64` even though the hardware is ARM64.

### Step 2 · Download and install

1. Visit the [release assets](https://github.com/NIM-Studio/nim-studio/releases) and download the appropriate `.dmg`.
2. Double-click the disk image to open it.
3. Drag **NIM Studio.app** into your **Applications** folder.
4. Eject the disk image and launch NIM Studio from Applications.

You can also mount the downloaded disk image using Terminal:

**Apple Silicon:**

```bash
open ~/Downloads/NIM-Studio-v0.1.1-beta-macOS-AppleSilicon-unsigned.dmg
```

**Intel:**

```bash
open ~/Downloads/NIM-Studio-v0.1.1-beta-macOS-Intel-unsigned.dmg
```

After copying the application to Applications, launch it with:

```bash
open -a "NIM Studio"
```

### Step 3 · First launch and Gatekeeper

The initial macOS distributions are not Developer ID signed and notarized. macOS may therefore prevent the application from opening.

After verifying the origin and integrity of the download, attempt to open it, then visit **System Settings → Privacy & Security**. If an **Open Anyway** option is available for NIM Studio, you may use it to authorize this specific application. If macOS or your institution prohibits execution, contact your IT administrator. Do not disable Gatekeeper globally or override malware warnings.

---

## 🐧 Linux

**Download:** [Linux release assets](https://github.com/NIM-Studio/nim-studio/releases)

The Linux distribution is intended to be a portable x86_64 AppImage. Check your processor architecture:

```bash
uname -m
```

The current target is `x86_64`. ARM64 Linux is not currently a release target.

Download the `.AppImage`, open a terminal and run:

```bash
cd ~/Downloads
chmod +x NIM-Studio-v0.1.1-beta-Linux-x86_64.AppImage
./NIM-Studio-v0.1.1-beta-Linux-x86_64.AppImage
```

Alternatively, enable executable permissions in your file manager and double-click the AppImage, if your desktop environment supports it.

### FUSE compatibility

Some Linux installations do not provide the FUSE support needed by AppImage. If the application reports a FUSE-related error, try the extraction-based launch mode:

```bash
./NIM-Studio-v0.1.1-beta-Linux-x86_64.AppImage --appimage-extract-and-run
```

This mode may temporarily extract the bundled files. If it is unsupported by the distributed AppImage runtime, consult your distribution's AppImage/FUSE documentation. A compatible graphical desktop and system libraries are still required.

---

## Verify your download

When SHA-256 checksums are provided alongside a release, compare the checksum of your downloaded file with the published value.

| Platform | Command (replace `FILE` with your downloaded filename) |
| :--- | :--- |
| Windows PowerShell | `Get-FileHash -Algorithm SHA256 "FILE"` |
| macOS | `shasum -a 256 "FILE"` |
| Linux | `sha256sum "FILE"` |

If the values do not match, do not run the file. Download it again from the official repository.

## Updating NIM Studio

Download the appropriate asset from the newer release and replace the previous executable or application bundle. Back up your research data, configuration and project files before updating. Consult the [changelog](../CHANGELOG.md) for version-specific changes.

## Support & documentation

- **User documentation:** [nim-studio.readthedocs.io](https://nim-studio.readthedocs.io/)
- **Software issues:** [GitHub Issues](https://github.com/NIM-Studio/nim-studio/issues)
- **Project contact:** [info.nim.studio@gmail.com](mailto:info.nim.studio@gmail.com)
- **Security reporting:** [Security policy](../SECURITY.md)

When reporting an issue, include the software version, operating system, processor architecture and a description of the problem. Use synthetic data and sanitized logs; never upload confidential research data or credentials.

## Licence & citation

NIM Studio is distributed under the [GNU General Public License v3.0](../LICENSE), subject to the applicable release terms. Corresponding source code and build configuration are available in the [official repository](https://github.com/NIM-Studio/nim-studio). See the [rights notice](../RIGHTS.md), [third-party notices](../THIRD_PARTY_LICENSES.md) and [citation metadata](../CITATION.cff).

NIM Studio is beta research software. Validate proposed file operations and maintain backups of important data.

---

<div align="center">
  <strong>NIM Studio</strong><br>
  Developed and maintained by Sara Monteiro
</div>
