# Northern NSW BoM 2016 spatial IFD reference data

Owner-supplied public-source downloads received on 2026-12-01 for
[ryan-tools #351](https://github.com/Chain-Frost/ryan-tools/pull/351).
Exact download timestamps and response headers were not embedded in the
files. Receipt date is not an authenticated provider retrieval timestamp.

## Sources and rights

- [BoM 2016 Design Rainfall Data System](https://www.bom.gov.au/water/designRainfalls/revised-ifd/),
  extent search, depth in millimetres; see [help](https://www.bom.gov.au/water/designRainfalls/revised-ifd/?content=help)
  and [conditions of use](https://www.bom.gov.au/copyright).
- [ARR Data Hub](https://data.arr-software.org/about), original JSON at
  latitude -29.573, longitude 152.648; version 2026v1. The
  `AllIFDDatasets / BoM IFD Depths` table uses the nominal historical
  1961–1990 baseline according to [source metadata](https://data.arr-software.org/ifd_general).
- BoM design rainfall depths are © Commonwealth of Australia 2016,
  Bureau of Meteorology; other ARR source data are © Commonwealth of
  Australia (Geoscience Australia). The [Data Hub attribution](https://data.arr-software.org/about)
  specifies [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  Retain attribution and [BoM disclaimer](https://www.bom.gov.au/disclaimer).
  No endorsement is claimed. These dated regression inputs do not replace
  current authoritative design rainfall data.

## Retained files

- `bom2016/`: 522 original individual ESRI ASCII depth grids and their
  original GDA94 projection definition. No ZIPs, conversion or resampling.
  Every extracted member matches the corresponding original byte-for-byte,
  including line endings and trailing spaces. Both supplied ZIP CRC checks
  passed; all members of the smaller archive were identical to the
  corresponding members of the complete archive.
- [results(2).json](results%282%29.json): unchanged original ARR response,
  including all returned layers. No proprietary project geometry or
  personal details in the response.
- [manifest.json](manifest.json): source archive hashes (archives not
  tracked), receipt, CRS, registration, event metadata and diagnostic.
- [bom2016-members.json](bom2016-members.json): original per-member
  byte counts, SHA-256 and Git blob identities.

The authoritative test inputs stay in original ASCII, not derived TIFF
or NetCDF. Generate such products independently in temporary test
directories when exercising output writers. No duplicate extracted grids,
generated cache, or converted rainfall rasters are committed.

## Registration

Requested extent: west 152.575, east 152.700, south -29.625, north -29.500.
Actual delivered edges: west 152.575, east 152.725, south -29.625,
north -29.475. All 522 headers specify 6 rows, 6 columns, 0.025-degree
spacing, lower-left corner registration and -9999 NoData sentinel. The
original projection file identifies GDA94, GRS80, decimal degrees
(EPSG:4283). The north-west centre is (latitude -29.4875, longitude
152.5875). All 18,792 depth tokens are positive and stored with three
significant figures; no NoData occurs in this extent.

The complete set covers 29 durations and 18 probabilities. For the
initial diagnostic, BoM probability codes 63212, 39347 and 18127
are matched explicitly to ARR's rounded column labels 63.2, 39.35
and 18.13 percent. Other common labels use the exact millipercent code.
No event interpolation is applied.

## Initial diagnostic

The ARR request is off-centre, within zero-based row 3, column 2 under
the untransformed-coordinate hypothesis. The corresponding centre is
(-29.5625, 152.6375). Decimal-token comparison of 25 durations by
13 probabilities gives 322 of 325 exact matches. The three positive
residuals are 0.04, 0.04 and 0.05 mm, all at five minutes. Bias and MAE
are 0.0004 mm, RMSE 0.004187894642712677 mm and maximum absolute
percentage difference 0.5025125628140703%. These discrepancies are
compatible with rounding to tenths of a millimetre; the ARR raw
rounding policy remains unconfirmed. This is not a grid-wide acceptance
result or evidence that the scalar request datum is resolved.

No new network requests or catchment acceptance were performed.
Do not manufacture native-centre ARR responses from these BoM values.
Additional authentic centre captures require distinct request provenance.

## Complete native-centre and catchment evidence

[Native-centre captures](arr-native-centres/README.md) retain all 36 genuine ARR JSON responses and provenance. [Authentic Geofabric catchment](catchment-26775986/README.md) retains both original service responses. The original archive and research workflow are not tracked in this data delivery. Full-grid diagnostic: 11,608/11,700 exact; 92 five-minute differences, maximum 0.05 mm. Scientific datum/precision confirmation remains outstanding.
