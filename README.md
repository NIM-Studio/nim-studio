# NIM Studio

**Neuroinformatics Management Studio** — proposed version **0.1.1-beta**

NIM Studio is a local-first desktop application for research data organization, neuroinformatics, FAIR-oriented data stewardship and BIDS-oriented workflows.

## Features

- Project Setup
- Dataset Setup
- BIDS Transformer
- Metadata Builder
- Data Management dashboard
- Duplicate Audit

This beta reorganizes the original implementation into feature packages and a shared presentation layer. No functional change is intended. Validate inputs, proposed file operations and outputs, and maintain backups. NIM Studio is not a clinical diagnostic tool or a substitute for institutional governance or full BIDS validation.

## Development

Use a dedicated Python environment and install the project with `python -m pip install -e .`. Run `python -m nim_studio`. The historical environment inventory is a reference, not a portable lockfile.

## Licensing

The proposed release uses GNU GPL v3 only (GPL-3.0-only). See `LICENSE`, `RIGHTS.md`, and `THIRD_PARTY_LICENSES.md`.

For alternative licensing arrangements, including proprietary integration or distribution outside the permissions of the GPL, contact the Paris Brain Institute Intellectual Property / Business Development team (official contact to be confirmed). Any alternative licence is subject to agreement by the relevant rights holders. No separate permission is required for activities permitted by the GPL.

## Citation

Please cite the exact version used, using `CITATION.cff`. The historical documentation record for 0.1.0-beta is [Zenodo 10.5281/zenodo.21296291](https://doi.org/10.5281/zenodo.21296291); it is not a DOI for this source release.

## Documentation and feedback

User documentation: https://nim-studio.readthedocs.io/. Use synthetic data in issue reports; never upload credentials or confidential research data.

## Contact

For software enquiries, scientific collaborations and technical support: info.nim.studio@gmail.com.
