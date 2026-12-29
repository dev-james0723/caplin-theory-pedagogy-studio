# Upstream provenance, licensing and security

Product: James Presentation, a personal skill using a shared slide master to build Guizang-based HTML and native PowerPoint, alongside separately installed music-theory skills. The bounded shared renderer is a new local wrapper; the upstream source remains untouched.

Upstream project: https://github.com/op7418/guizang-ppt-skill
Original project author/maintainer: 歸藏 / op7418
License: GNU Affero General Public License version 3 (AGPL-3.0)
Exact frozen source revision: c91369c449d34755d320a8b81d0734000d99d1ab
Vendored scope: all 41 tracked upstream files archived without modification, at vendor/guizang-ppt-skill.
Source license preserved verbatim at vendor/guizang-ppt-skill/LICENSE.
Audit date: 2026-10-27.
VENDOR_SHA256SUMS.txt contains file-by-file SHA-256 for deterministic integrity checks.

The wrapper was originally developed for James's personal use. James authorized its public source distribution in Studio v1.1.0 under AGPL-3.0-compatible terms. The original Guizang license, notices, corresponding source, and other applicable obligations remain in force. Do not strip the author's credits from source or runtime; project sponsorship text is provenance information, not content required on generated slides.

Security notes:
- Inspected tracked tree and manifest prior to checkout/installation: 41 files; no symlinks or submodules; vendor source ~5.8 MiB.
- Upstream includes HTML JavaScript, a low-power mode and presenter mode. HTML templates refer to Google Fonts, unpkg Lucide and jsDelivr Motion; these network fetches may occur when a created deck is opened. Do not claim full offline self-containment just because a deck is one HTML file.
- Upstream presenter uses browser localStorage and browser-to-browser messaging. Avoid storing secret material in speaker notes. Validate projection/physical connections in person.
- Audited scripts as read/validation utilities in the observed revision; this does not certify they are vulnerability-free.
- No automatic npm/npx installation, node dependency install, background updates or remote script execution is part of this custom skill installation.
- Future updates must be pinned to a new reviewed Git commit and compared for scripts, licenses, runtime dependencies, privacy changes and new capabilities. Existing pinned copy must not silently self-update.
- The native pptx and theory-pedagogy-assistant skills are outside this vendored repository. They remain individually licensed and separately maintained. The default existing PptxGenJS dependency has open transitive advisories; the optional Artifact Tool runtime is restricted to internal evaluation/testing. See research-receipt.md.
