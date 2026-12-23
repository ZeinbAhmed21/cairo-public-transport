# GeoNames live collection verification

The separate acquisition command fetched the official GeoNames Egypt ZIP on 23 December 2026 and profiled the unchanged `EG.txt` archive member. It recorded retrieval metadata in the new snapshot's manifest. The released pipeline continues to use the original frozen inputs.

| Check | Observed result |
| --- | --- |
| Retrieval UTC | `2026-12-23T20:04:58.632850+00:00` |
| Server Last-Modified | `Wed, 23 Dec 2026 02:52:15 GMT` |
| Extract name | `geonames_raw_20261223T200458Z.txt` |
| Extract SHA-256 | `7f9074c708ef1bfc0127755052d5722bf623c464c667666e093a5387e3eb708a` |
| Egypt records | 35,031 rows in the fresh extract, compared with 35,030 in the frozen extract |
| Retained records | 69 rows in both extracts |
| Shared Cairo CSV SHA-256 | `ceea494ac37e9bc8f0d726e4990f507e01683b55b25891c2e54b8e5b26c7cc43` for both outputs |

The shared Cairo CSVs were byte-identical. The fresh timestamp applies only to the fresh acquisition. The original manifest still records the historical retrieval time as unknown.

    python -m src.geonames.geonames_profiling --download --folder fresh_snapshot

[Official archive](https://download.geonames.org/export/dump/EG.zip) · [Original manifest](../../data/raw/MANIFEST.csv) · [Frozen Cairo handoff](../../data/interim/geonames/geonames_shared_view.csv)
