"""Verify and retain original source bytes from the accepted #351 population."""
import csv
import hashlib
import json
import math
from collections import Counter
from decimal import Decimal as D, ROUND_HALF_EVEN
from pathlib import Path
from zipfile import ZipFile

SOURCE = Path("parent-evidence/docs/work/evidence/spatial-ifd")
ROOT = Path("hydrology/spatial-ifd-nsw-2026-12-01")
DEST = ROOT / "arr-native-centres"
GEO = ROOT / "catchment-26775986"
ARCHIVE_HASH = "7a6818278db1f9fe28cd993afbd932f208524eefbb030f477656e71438f37002"
ALIASES = {D("63.2"): 63212, D("39.35"): 39347, D("18.13"): 18127}
CELLS = {(r,c) for r in range(6) for c in range(6)}
DURATIONS = (5,10,15,20,25,30,45,60,90,120,180,270,360,540,720,1080,1440,1800,2160,2880,4320,5760,7200,8640,10080)
AEPS = tuple(map(D,("63.2","50","39.35","20","18.13","10","5","2","1","0.5","0.2","0.1","0.05")))

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def csv_rows(path):
    with path.open(newline="",encoding="utf-8-sig") as s:
        return list(csv.DictReader(s))

def main():
    assert digest((SOURCE/"arr-native-2026v1.zip").read_bytes()) == ARCHIVE_HASH
    manifest = csv_rows(SOURCE/"arr-native-captures.csv")
    assert len(manifest)==36
    assert {(int(m["row_zero_based"]),int(m["column_zero_based"])) for m in manifest}==CELLS
    arr={}
    raw_members={}
    with ZipFile(SOURCE/"arr-native-2026v1.zip") as z:
        assert z.testzip() is None
        members={m["raw_response_filename"] for m in manifest}
        assert len(z.namelist())==36 and set(z.namelist())==members
        for m in manifest:
            r,c=int(m["row_zero_based"]),int(m["column_zero_based"])
            name=f"r{r:02d}_c{c:02d}.json"
            lat,lon=D("-29.4875")-D("0.025")*r,D("152.5875")+D("0.025")*c
            assert m["raw_response_filename"]==name
            assert D(m["native_latitude_gda94"])==lat and D(m["native_longitude_gda94"])==lon
            assert m["url"]==f"https://data.arr-software.org/?lat_coord={lat}&lon_coord={lon}&type=json&AllIFDDatasets=1"
            raw=z.read(name)
            assert digest(raw)==m["sha256"] and len(raw)==int(m["bytes"])
            doc=json.loads(raw,parse_float=D)
            assert doc["datahub_version"]==m["version"]=="2026v1"
            assert D(str(doc["input_data"]["Latitude"]))==lat and D(str(doc["input_data"]["Longitude"]))==lon
            table=doc["layers"]["AllIFDDatasets"]["BoM IFD Depths"]
            assert tuple(table["index"])==DURATIONS
            assert tuple(D(str(a)) for a in table["columns"])==AEPS
            arr[r,c]={(d,a):D(str(v)) for d,line in zip(DURATIONS,table["data"],strict=True)
                      for a,v in zip(AEPS,line,strict=True)}
            assert len(arr[r,c])==325 and all(v.is_finite() and v>0 for v in arr[r,c].values())
            raw_members[name]=raw
    old=csv_rows(SOURCE/"native-cell-residuals.csv")
    old_pairs={(int(m["duration_min"]),D(m["aep_percent"]),int(m["row"]),int(m["column"])):m for m in old}
    assert len(old)==len(old_pairs)==11700
    errors=[]
    relative=[]
    counts=Counter()
    even=0
    for d in DURATIONS:
        for a in AEPS:
            code=ALIASES.get(a,int(a*1000))
            path=ROOT/"bom2016"/f"catchment_depth_{d}min_{code:05d}aep.txt.asc"
            lines=path.read_text(encoding="ascii").splitlines()
            assert dict(line.lower().split() for line in lines[:6])=={"ncols":"6","nrows":"6","xllcorner":"152.575","yllcorner":"-29.625","cellsize":"0.025","nodata_value":"-9999"}
            ref=[[D(v) for v in line.split()] for line in lines[6:]]
            assert len(ref)==6 and all(len(line)==6 for line in ref)
            for r,c in sorted(CELLS):
                b=ref[r][c]
                v=arr[r,c][d,a]
                assert b.is_finite() and b>0
                e=v-b
                receipt=old_pairs[d,a,r,c]
                assert (D(receipt["arr_mm"]),D(receipt["bom_mm"]),D(receipt["arr_minus_bom_mm"]))==(v,b,e)
                errors.append(e)
                relative.append(abs(e/b)*100)
                if e: counts[(d,str(a))]+=1
                even+=v==b.quantize(D("0.1"),rounding=ROUND_HALF_EVEN)
    assert sum(e==0 for e in errors)==11608 and even==11700
    assert max(map(abs,errors))==D("0.05") and counts=={(5,"63.2"):34,(5,"50"):32,(5,"39.35"):26}
    geometry={}
    for name,expected,epsg in (
        ("ahgf-26775986.json","ad7dc6dbe153ac54fd84854aa568474abf21ca2b999bb3146d64c56700bf7c18",3857),
        ("ahgf-26775986-gda94.json","8c377b295735cdce5c5955b3f5df459d35d9f80a19da876d6fe5ceb726e65907",4283)):
        raw=(SOURCE/name).read_bytes()
        assert digest(raw)==expected
        doc=json.loads(raw)
        assert doc["spatialReference"]["latestWkid"]==epsg or doc["spatialReference"]["wkid"]==epsg
        assert len(doc["features"])==1 and doc["features"][0]["attributes"]["HydroID"]==26775986
        geometry[name]=raw
    DEST.mkdir()
    GEO.mkdir()
    for name,raw in raw_members.items(): (DEST/name).write_bytes(raw)
    (DEST/"arr-native-captures.csv").write_bytes((SOURCE/"arr-native-captures.csv").read_bytes())
    for name,raw in geometry.items(): (GEO/name).write_bytes(raw)
    summary={"source_commit":"e5cba1a79408ff042824e626ec7153a3070e088c",
        "original_archive_sha256":ARCHIVE_HASH,"centres":36,"events":325,"paired_values":len(errors),
        "exact":sum(e==0 for e in errors),"rounding_diagnostic_matches":even,
        "bias_mm":str(sum(errors)/len(errors)),"mae_mm":str(sum(map(abs,errors))/len(errors)),
        "rmse_mm":math.sqrt(float(sum(e*e for e in errors)/len(errors))),
        "max_abs_mm":str(max(map(abs,errors))),"max_abs_percent":str(max(relative)),
        "classification":"Independent exact-token replay; provider datum and raw rounding rule unconfirmed."}
    (DEST/"independent-intake.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2),flush=True)
    (DEST/"README.md").write_text("""# Native-centre ARR 2026v1 source captures

All 36 original JSON responses, unchanged, with capture manifest and independent
intake receipt. Source: [ryan-tools acceptance commit e5cba1a7](https://github.com/Chain-Frost/ryan-tools/commit/e5cba1a79408ff042824e626ec7153a3070e088c).
The original archive hash is recorded in the receipt; the archive is not tracked
here. Every member was independently checked against the source manifest and
all 11,700 exact decimal comparisons replayed against the retained BoM grids.
No new ARR requests or modified rainfall depths. The provisional request
coordinates are the native GDA94 centre numbers; the scalar datum and raw
quantization conventions remain unconfirmed. Do not interpret retrospective
rounding as a provider-certified tolerance.

BoM design rainfall depths © Commonwealth of Australia 2016, Bureau of
Meteorology. Other ARR source data © Commonwealth of Australia (Geoscience
Australia). [ARR source attribution](https://data.arr-software.org/about),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
[BoM disclaimer](https://www.bom.gov.au/disclaimer).
""",encoding="utf-8")
    (GEO/"README.md").write_text("""# Authentic Geofabric catchment HydroID 26775986

Original Digital Atlas Geofabric Surface Hydrology Network V3.3 layer 1
responses, OBJECTID 1981208, from 2026-12-01. Service CRS EPSG:3857 and
service-returned reference copy EPSG:4283. Both original Esri JSON bytes
match the SHA-256 values recorded in
[the parent acceptance record](https://github.com/Chain-Frost/ryan-tools/blob/e5cba1a79408ff042824e626ec7153a3070e088c/docs/work/2026-11-28-spatial-ifd-grids.md).
No clipping, geometry reconstruction or CRS relabeling.
[Source](https://www.arcgis.com/home/item.html?id=cffa074a84f042dfa910fa9049a786e0).
© Commonwealth of Australia (Bureau of Meteorology) 2022, CC BY 4.0.
""",encoding="utf-8")
    with Path(".gitattributes").open("a",encoding="utf-8",newline="\n") as s:
        s.write("\n# Preserve native-centre and authentic geometry source bytes.\n/"+str(DEST)+"/*.json -text\n/"+str(DEST)+"/arr-native-captures.csv -text\n/"+str(GEO)+"/*.json -text\n")
    with (ROOT/"README.md").open("a",encoding="utf-8",newline="\n") as s:
        s.write("\n## Complete native-centre and catchment evidence\n\n[Native-centre captures](arr-native-centres/README.md) retain all 36 genuine ARR JSON responses and provenance. [Authentic Geofabric catchment](catchment-26775986/README.md) retains both original service responses. The original archive and research workflow are not tracked in this data delivery. Full-grid diagnostic: 11,608/11,700 exact; 92 five-minute differences, maximum 0.05 mm. Scientific datum/precision confirmation remains outstanding.\n")
    with Path("DATASETS.md").open("a",encoding="utf-8",newline="\n") as s:
        s.write("\nThe [complete native-centre capture](hydrology/spatial-ifd-nsw-2026-12-01/arr-native-centres/README.md) and [authentic catchment](hydrology/spatial-ifd-nsw-2026-12-01/catchment-26775986/README.md) extend the original extent fixture with unchanged ARR and Geofabric JSON, provenance, attribution and independently replayed diagnostic results.\n")

if __name__=="__main__":
    main()
