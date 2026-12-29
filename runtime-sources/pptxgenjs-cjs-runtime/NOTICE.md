# PptxGenJS CommonJS-only redistribution

This private runtime package provides the unmodified CommonJS distribution of PptxGenJS 4.0.1 for Studio's presentation renderer. The JavaScript file and accompanying license are copied byte-for-byte from the existing locally installed PptxGenJS 4.0.1 distribution. The original package metadata is retained as `UPSTREAM-PACKAGE.json`, and `PROVENANCE.json` records exact copied-file hashes.

Upstream project and source are maintained at [PptxGenJS](https://github.com/gitbrent/PptxGenJS), [release v4.0.1](https://github.com/gitbrent/PptxGenJS/releases/tag/v4.0.1). The original MIT license, copyright notice, and JavaScript comments are preserved.

The sole changed component is the local package metadata. The Studio runtime imports the CommonJS build and provisions its actual JSZip dependency at 3.10.1. The redistribution omits browser bundles, type declarations, and the unused `image-size` dependency declared by the original npm package. Node's `https` core module, where used, is provided by Node. This is a limited local runtime package, is not the complete npm tarball, and is not an upstream PptxGenJS release or a general dependency replacement. The package is marked private so that it is not accidentally published to npm.

The two security advisories that prompted the narrower dependency scope are [GHSA-w3rx-r6r6-pgpr](https://github.com/advisories/GHSA-w3rx-r6r6-pgpr) and [GHSA-5p2g-fcmc-qvqq](https://github.com/advisories/GHSA-5p2g-fcmc-qvqq). An independent local regression demonstrates Studio's observed presentation path without `image-size`. Other dependencies must be verified under the recipient's actual installation.
