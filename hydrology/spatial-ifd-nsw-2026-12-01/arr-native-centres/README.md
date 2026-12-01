# Native-centre ARR source probe

Research-only evidence for [ryan-tools #351](https://github.com/Chain-Frost/ryan-tools/pull/351), not yet adopted by its submodule. [One-shot hosted run](https://github.com/Chain-Frost/ryan-tools-test-data/actions/runs/46583815991) at `2ca5205efa57830b6fdd687b306d6ba60685343c` executed one ARR point request and one bounded BoM Geofabric query with no retries. Artifact 15455024728 (archive SHA-256 f62657011bb27eaa60098dd1b59f89c7cfde091715a46b97ee25bd6e94e4272a) passed independent CRC and hash checks. Only the extracted original data and receipt are retained here.

- `r00_c00.json`: unchanged ARR Data Hub 2026v1 response, retrieved 2026-12-01T05:33:35.466353+00:00, 159734 bytes; SHA-256 bf0e357cbdd4195a9cc65235f728c5f65a2c1990b7910d154e704055faaf1bc9; Git blob 66706cb513bce39c1489170b4789d91bc0522065.
- `r00_c00.receipt.json`: unchanged hosted comparison receipt and Geofabric HTTP 403 disposition.
- The native GDA94 NW cell centre (-29.4875, 152.5875) is sampled under the explicit untransformed-coordinate hypothesis. The source's scalar datum and raw precision remain unconfirmed.
- All 325 common events independently replayed from the downloaded raw JSON and original BoM depth tokens: 323 exact; two five-minute residuals -0.02 and -0.03 mm. Bias -0.000153846153846 mm, MAE 0.000153846153846 mm, RMSE 0.002 mm, maximum relative 0.332225913621%. No grid-wide equivalence or new tolerance asserted.
- Correct Geofabric V3.3 stream-level surface-catchment layer: [MapServer/33](https://hosting.wsapi.cloud.bom.gov.au/arcgis/rest/services/ahgf/Geofabric_V3x_All_Products/MapServer/33); layer 34 is drainage basin groups. No genuine catchment geometry returned. Do not retry or bypass the HTTP 403.
- Source [ARR Data Hub](https://data.arr-software.org/about) and [BoM 2016 IFD](https://www.bom.gov.au/water/designRainfalls/revised-ifd/) retain the source attribution and CC BY 4.0 terms documented in the parent fixture README. No proprietary inputs or personal details were submitted.

35 additional centre captures and authentic catchment acceptance remain outstanding. No workflow or research branch should be merged into data main merely to preserve this probe. Adopt only reviewed data/provenance in a subsequent data-only batch.
