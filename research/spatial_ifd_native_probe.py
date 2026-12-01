"""One-shot public-source qualification probe for ryan-tools #351."""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

FIXTURE = Path('hydrology/spatial-ifd-nsw-2026-12-01/bom2016')
OUT = Path('evidence')
LAT = Decimal('-29.4875')
LON = Decimal('152.5875')
EXTENT = (152.575, -29.625, 152.725, -29.475)
ALIASES = {Decimal('63.2'): 63212, Decimal('39.35'): 39347, Decimal('18.13'): 18127}


def capture(url: str, path: Path, limit: int) -> tuple[bytes, dict[str, object]]:
    request = Request(url, headers={'User-Agent': 'ryan-tools scientific qualification/1.0'})
    with urlopen(request, timeout=60) as response:
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise ValueError('Response exceeds bounded size')
        receipt = {
            'request_url': url,
            'response_url': response.geturl(),
            'http_status': response.status,
            'retrieved_utc': datetime.now(timezone.utc).isoformat(),
            'content_type': response.headers.get('Content-Type'),
            'sha256': hashlib.sha256(raw).hexdigest(),
            'size_bytes': len(raw),
            'filename': path.name,
        }
    path.write_bytes(raw)
    return raw, receipt


def compare_point(raw: bytes, latitude: Decimal, longitude: Decimal) -> dict[str, object]:
    doc = json.loads(raw, parse_float=Decimal)
    if doc['datahub_version'] != '2026v1':
        raise ValueError('Unexpected ARR datahub version')
    inputs = doc['input_data']
    if (Decimal(str(inputs['Latitude'])), Decimal(str(inputs['Longitude']))) != (latitude, longitude):
        raise ValueError('ARR request coordinates differ')
    table = doc['layers']['AllIFDDatasets']['BoM IFD Depths']
    durations, aeps, values = table['index'], table['columns'], table['data']
    if len(durations) != 25 or len(aeps) != 13 or len(set(durations)) != 25 or len(set(aeps)) != 13:
        raise ValueError('Unexpected event axes')
    row = int((Decimal('-29.475') - latitude) / Decimal('0.025'))
    col = int((longitude - Decimal('152.575')) / Decimal('0.025'))
    if not (0 <= row < 6 and 0 <= col < 6):
        raise ValueError('Point is outside native extent')
    errors = []
    relative = []
    diffs = []
    for duration, event_row in zip(durations, values, strict=True):
        for aep, value in zip(aeps, event_row, strict=True):
            aep = Decimal(str(aep))
            code = ALIASES.get(aep, int(aep * 1000))
            path = FIXTURE / f'catchment_depth_{duration}min_{code:05d}aep.txt.asc'
            lines = path.read_text(encoding='ascii').splitlines()
            ref = Decimal(lines[6 + row].split()[col])
            value = Decimal(str(value))
            if not (ref.is_finite() and value.is_finite() and ref > 0 and value > 0):
                raise ValueError('Invalid depth')
            error = value - ref
            errors.append(error)
            relative.append(abs(error / ref) * 100)
            if error:
                diffs.append({'duration_min': duration, 'aep_percent': str(aep), 'bom_mm': str(ref),
                              'arr_mm': str(value), 'residual_mm': str(error)})
    n = len(errors)
    return {'version': doc['datahub_version'], 'row': row, 'col': col, 'events': n,
            'exact_matches': n - len(diffs), 'bias_mm': str(sum(errors) / n),
            'mae_mm': str(sum(map(abs, errors)) / n), 'rmse_mm': math.sqrt(float(sum(e*e for e in errors) / n)),
            'max_absolute_mm': str(max(map(abs, errors))), 'max_relative_percent': str(max(relative)),
            'differences': diffs, 'classification': 'single-point raw-token diagnostic; not a parity tolerance'}


def catchment_candidates(raw: bytes) -> dict[str, object]:
    doc = json.loads(raw)
    if 'error' in doc or doc.get('spatialReference', {}).get('wkid') != 4283:
        raise ValueError('Geofabric error or unexpected CRS')
    features = doc['features']
    if len(features) > 8:
        raise ValueError('Unexpected feature count')
    candidates = []
    for feature in features:
        vertices = [xy for ring in feature['geometry']['rings'] for xy in ring]
        west, south = min(x[0] for x in vertices), min(x[1] for x in vertices)
        east, north = max(x[0] for x in vertices), max(x[1] for x in vertices)
        if EXTENT[0] <= west and EXTENT[1] <= south and east <= EXTENT[2] and north <= EXTENT[3]:
            candidates.append({'attributes': feature['attributes'], 'bounds': [west, south, east, north],
                               'vertices': len(vertices)})
    return {'feature_count': len(features), 'fully_covered_candidates': candidates,
            'classification': 'candidate identification only; geometry validation remains required'}


def main() -> int:
    OUT.mkdir(exist_ok=True)
    report = {'request_limit': 'one documented ARR point GET and one bounded Geofabric query; no retries',
              'datum_hypothesis': 'untransformed GDA94 scalar coordinates; not provider confirmation'}
    arr_url = 'https://data.arr-software.org/?' + urlencode({'lat_coord': str(LAT), 'lon_coord': str(LON),
                                                         'type': 'json', 'AllIFDDatasets': '1'})
    geo_url = ('https://hosting.wsapi.cloud.bom.gov.au/arcgis/rest/services/ahgf/'
               'Geofabric_V3x_All_Products/MapServer/33/query?' + urlencode({
                   'where': 'albersarea >= 1000000 AND albersarea <= 40000000',
                   'geometry': ','.join(map(str, EXTENT)), 'geometryType': 'esriGeometryEnvelope',
                   'inSR': '4283', 'spatialRel': 'esriSpatialRelIntersects',
                   'outFields': 'hydroid,albersarea,streamname,objectid', 'returnGeometry': 'true',
                   'outSR': '4283', 'orderByFields': 'albersarea DESC,objectid ASC',
                   'resultRecordCount': '8', 'f': 'json'}))
    failures = 0
    for name, url, limit, validate in (
        ('arr', arr_url, 4 * 1024**2, lambda raw: compare_point(raw, LAT, LON)),
        ('geofabric', geo_url, 16 * 1024**2, catchment_candidates),
    ):
        try:
            raw, receipt = capture(url, OUT / f'{name}.json', limit)
            report[name] = {'receipt': receipt}
            report[name]['diagnostic'] = validate(raw)
        except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
            report.setdefault(name, {})['error'] = f'{type(exc).__name__}: {exc}'
            failures += 1
    text = json.dumps(report, indent=2)
    (OUT / 'receipt.json').write_text(text + '\n', encoding='utf-8')
    print(text)
    return int(failures > 0)


if __name__ == '__main__':
    raise SystemExit(main())
