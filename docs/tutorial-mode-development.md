# Tutorial Mode – development pilot

**Branch:** develop/tutorial-mode, forked at a28d560. Only the bottom-left
sidebar gains a compact boxed ON/OFF control. No existing module views, styling, navigation
labels, branding, version number, or normal module operations are replaced.

## Local test before the GitHub dataset tag exists

From the repository root in an activated PowerShell virtual environment:

```powershell
python scripts/build_tutorial_fixture.py --output "$env:TEMP\nim-syn-lite-v0.1.0.zip"
$env:NIM_STUDIO_TUTORIAL_ARCHIVE = "$env:TEMP\nim-syn-lite-v0.1.0.zip"
python -m nim_studio.app
```

The archive is version-pinned by SHA-256. The generator is developer-only; it is
not shipped as part of the application. Enable Tutorial Mode, navigate the
existing modules, and uncheck it to return to the original normal workspace.
The first activation creates a verified archive cache and a separate
writable session. Each activation gets a fresh copy; old sessions remain on disk.
An inline loader reports actual cache, fetch, verification and extraction stages; clicking OFF during loading requests cancellation. No scans, conversions, or destructive operations are triggered automatically.
Closing the tutorial window returns to the normal window. Existing normal widget
state is retained while the original window is hidden.

The tutorial supplies dedicated paths; this is not an OS-level security
sandbox. Do not select real project folders or export destinations in tutorial
mode. Existing browse and edit controls remain deliberately available.
Use Project Setup, Dataset Setup or BIDS Transformer to create the destination
before attempting metadata scans. Review unresolved mappings manually.

## Distribution

The public download target is the NIM-Studio/tutorial repository,
tag `nim-syn-lite-v0.1.0`, file `datasets/nim-syn-lite-v0.1.0.zip`.
The small ZIP is a regular Git file, independent of the application package.
Publish the verified archive and the tag with ordinary Git; a GitHub Release
is not required. The app fetches the raw, version-tagged file and independently
verifies the pinned SHA-256. Do not overwrite or retag published versions.
Until the tag is actually pushed, the public download is unavailable.
After publication, remove the local archive override and test a fresh cache.
Do not upload the original NIM-SYN multimodal pilot prior to provenance and
release review.

This is an original procedural engineering fixture: 20 fictional clinical
records (10 HC/10 AD-like labels), four imaged subjects, 16 primary tiny NIfTI
images and one exact duplicate. Labels are not biological models and no human
MRI/templates are used. Missing metadata, separated gradients, filename
aliases and source inconsistencies are intentional. The archive's reference/
directory is not part of the source dataset.

## Checks

```powershell
python -m unittest discover -s tests -p test_tutorial_data.py -v
python -m compileall -q src/nim_studio
git diff --stat
```

Visually verify (on the existing application) the bottom-left toggle in dark
and light modes, successful cache loading, return to the untouched regular
workspace, module path setup, and safe cancellation. Run the existing full
test suite before publishing or merging.

### Windows rendering diagnosis

The normal window is hidden and its updates suspended before the tutorial
window is shown; the original window and its state are reused on exit.
This avoids simultaneous rendering, but does not establish that a previous
native Qt/GDI crash was fixed. If the Transformer still closes the process,
launch with:

```powershell
python -X faulthandler -m nim_studio.app 2>&1 | Tee-Object "$HOME\Desktop\nim-studio-crash.txt"
```

Compare opening the Transformer with Tutorial Mode OFF and then ON.
