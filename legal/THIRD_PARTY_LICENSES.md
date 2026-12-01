# NIM Studio Third-Party Software Notices

**Historical dependency inventory:** 0.1.0-beta (pending verification for 0.1.1-beta)  
**Notice version:** 1.0  
**Historical inventory date:** 13 July 2026

NIM Studio includes or relies on third-party software. Those components remain
the property of their respective copyright holders and are governed by their
own licence terms. Nothing in the NIM Studio GPL licence reduces or replaces rights granted under an applicable third-party licence.

The identifiers below summarize the licences associated with the dependency
versions used to produce NIM Studio 0.1.0-beta. The corresponding licence texts
control if a summary and a licence text differ.

## Components distributed with the application

| Component | Version | Licence |
| --- | ---: | --- |
| Python | 3.14.5 | Python Software Foundation License Version 2 |
| PySide6 | 6.11.1 | LGPL-3.0-only, GPL-2.0-only, GPL-3.0-only, or applicable commercial terms |
| PySide6 Essentials | 6.11.1 | LGPL-3.0-only, GPL-2.0-only, GPL-3.0-only, or applicable commercial terms |
| PySide6 Addons | 6.11.1 | Licence varies by included Qt module; LGPL/GPL or applicable commercial terms |
| Shiboken6 | 6.11.1 | LGPL-3.0-only, GPL-2.0-only, GPL-3.0-only, or applicable commercial terms |
| Qt Framework | 6.11.1 | Licence varies by included Qt module; LGPL/GPL or applicable commercial terms |
| BLAKE3 Python bindings | 1.0.8 | CC0-1.0 OR Apache-2.0 |
| NumPy | 2.4.5 | BSD-3-Clause |
| pandas | 3.0.3 | BSD-3-Clause |
| PyYAML | 6.0.3 | MIT |
| Requests | 2.34.2 | Apache-2.0 |
| certifi | 2026.4.22 | MPL-2.0 |
| charset-normalizer | 3.4.7 | MIT |
| idna | 3.15 | BSD-3-Clause |
| urllib3 | 2.7.0 | MIT |
| python-dateutil | 2.9.0.post0 | Apache-2.0 OR BSD-3-Clause |
| six | 1.17.0 | MIT |
| tzdata | 2026.2 | Apache-2.0 |
| Jinja2 | 3.1.6 | BSD-3-Clause |
| MarkupSafe | 3.0.3 | BSD-3-Clause |

A component listed above is distributed with a particular package only when it
is included in that package by the final PyInstaller analysis. Installed
development packages that are not copied into the distributable are not part of
that distributable.

## Qt, PySide6, and Shiboken6 notice

NIM Studio uses Qt through the official Qt for Python bindings, PySide6 and
Shiboken6. The Windows beta package dynamically distributes the Qt libraries
selected by the PyInstaller build.

For components distributed under the GNU Lesser General Public License version
3, recipients retain all rights granted by that licence, including applicable
rights to inspect, modify, replace, debug, and relink the LGPL-covered
components. These rights apply to the LGPL-covered components and do not place
NIM Studio's original source code under the LGPL; that code is separately licensed under GPL-3.0-only for the proposed release.

Before distribution, verify compliant delivery of exact corresponding source and any required replacement or relinking information for the included LGPL/GPL components. This draft does not certify source availability.

The final distributable must include the complete applicable LGPL and GPL
licence texts and the notices supplied with the relevant Qt for Python
distribution. Only Qt modules whose licensing terms are compatible with the
chosen distribution model may be included.

Official project information:

- Qt licensing: https://www.qt.io/licensing/
- Qt for Python documentation: https://doc.qt.io/qtforpython-6/
- Qt source code: https://code.qt.io/

## PyInstaller bootloader

NIM Studio is packaged with PyInstaller 6.21.0. The PyInstaller bootloader is
licensed under the GNU General Public License version 2 or later with a special
exception that permits its use to package and distribute applications without
requiring the packaged application itself to be licensed under the GPL.

- PyInstaller: https://pyinstaller.org/
- PyInstaller source and licence: https://github.com/pyinstaller/pyinstaller

The following packages were used during packaging but are not application
runtime dependencies unless separately imported and collected into the final
bundle:

| Build component | Version | Licence |
| --- | ---: | --- |
| PyInstaller hooks contrib | 2026.6 | GPL-2.0-or-later with applicable PyInstaller exception |
| altgraph | 0.17.5 | MIT |
| pefile | 2024.8.26 | MIT |
| pywin32-ctypes | 0.2.3 | BSD-3-Clause |
| Pillow | 12.3.0 | HPND |

## Documentation toolchain

Sphinx, the Read the Docs theme, MyST Parser, and their dependencies are used to
build the public documentation. They are not application runtime components
unless files from those projects are expressly included in the distributed
application. Copyright and attribution notices included in generated theme
assets must be preserved.

## Complete licence texts

The distributable package should provide the complete applicable licence texts
under:

```text
legal/third_party/
```

This directory should include, at minimum, the licence texts and notices for
Python, Qt, PySide6, Shiboken6, LGPL-3.0, GPL-2.0, GPL-3.0, the PyInstaller
bootloader, and each other component actually included in the distributable.

## NIM Studio licensing

NIM Studio's original software is intended to be distributed under GPL-3.0-only for the proposed release. Third-party components retain their own licences. The historical inventory above must be verified against each new build; it is not a new binary compliance certification.

This notice is provided for attribution and licence-compliance purposes and is
not a substitute for review by qualified open-source licensing counsel.

The project metadata also declares openpyxl, pydicom, nibabel and Windows-only pywin32. Their versions, licences and inclusion in future builds require verification. Alternative proprietary licensing does not waive independent third-party licence obligations.