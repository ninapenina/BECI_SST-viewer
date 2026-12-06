"""Daily Coral Reef Watch build (runs inside GitHub Actions, never in the browser).
Fetches the newest day from ERDDAP (PacIOOS first, NOAA CoastWatch as backup), crops and masks it to the
North Pacific polygon, and writes compact grids that the web page reads. Nothing here runs in the browser."""
import gzip, json, math, os, sys, tempfile, time, urllib.request, datetime as dt
import numpy as np
from netCDF4 import Dataset
from PIL import Image, ImageDraw

SERVERS = [("https://pae-paha.pacioos.hawaii.edu/erddap", "dhw_5km"),
           ("https://coastwatch.pfeg.noaa.gov/erddap", "NOAA_DHW")]
GEOJSON = os.environ.get("GEOJSON", "SSTviewer_Extent.geojson")
OUT = os.environ.get("OUT", "site/data")
SITE_URL = os.environ.get("SITE_URL", "")
STEP, SCALE, NODATA, MASK_BUFFER = 0.05, 100, -32768, 0   # MASK_BUFFER: extra cells kept around the polygon (0 = exact polygon)
LAT_MIN, LAT_MAX = 12, 70       # latitude range (degrees north) requested from ERDDAP; longitudes come from the polygon

LAYERS = [
    dict(id="sst",  var="CRW_SST", valid=(-3, 45),        title="Sea Surface Temperature (SST)", units="°C",       min=-2, max=34,
         stops=["#30123b", "#4662d7", "#36aaf9", "#1ae4b6", "#72fe5e", "#c7ef34", "#faba39", "#f66b19", "#ca2a04", "#7a0403"]),
    dict(id="dhw",  var="CRW_DHW", valid=(0, 100), clip_low=False,        title="Degree Heating Weeks (DHW)",    units="°C-weeks", min=0,  max=16,
         stops=["#ffffcc", "#fed976", "#fd8d3c", "#e31a1c", "#800026", "#4d0018"]),
    dict(id="hs",   var="CRW_HOTSPOT", valid=(-15, 15),    title="Coral Bleaching HotSpot",       units="°C",       min=0,  max=4,
         stops=["#ffffcc", "#fed976", "#fd8d3c", "#e31a1c", "#800026"]),
    dict(id="ssta", var="CRW_SSTANOMALY", valid=(-15, 15), title="SST Anomaly (SSTA)",            units="°C",       min=-5, max=5,
         stops=["#2166ac", "#67a9cf", "#f7f7f7", "#ef8a62", "#b2182b"]),
]


def http(url, timeout=240, tries=3):
    for i in range(1, tries + 1):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "sst-daily-build"}), timeout=timeout)
        except Exception as e:
            print(f"  attempt {i} failed: {e}")
            if i == tries:
                raise
            time.sleep(10 * i)


def newest_time(base, ds):
    j = json.load(http(f"{base}/griddap/{ds}.json?time%5B(last)%5D"))
    return j["table"]["rows"][0][0]


def polygons(path):
    g = json.load(open(path))
    for f in (g["features"] if g["type"] == "FeatureCollection" else [g]):
        geom = f["geometry"]
        yield from ([geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"])


def grid_bounds(path):
    lons, lats = [], []
    for poly in polygons(path):
        for ring in poly:
            for x, y in ring:
                lons.append(x % 360); lats.append(y)
    r = lambda v, f: round(f(v / STEP) * STEP, 3)
    return r(min(lons), math.floor), r(max(lons), math.ceil), r(min(lats), math.floor), r(max(lats), math.ceil)


def build_mask(path, lon0, lat1, cols, rows):
    img = Image.new("L", (cols, rows), 0)
    d = ImageDraw.Draw(img)
    px = lambda ring: [(((x % 360) - lon0) / STEP, (lat1 - y) / STEP) for x, y in ring]
    for poly in polygons(path):
        d.polygon(px(poly[0]), fill=255)
        for hole in poly[1:]:
            d.polygon(px(hole), fill=0)
    m = np.array(img) > 0
    for _ in range(MASK_BUFFER):           # optional growth of the mask by N cells
        p = np.pad(m, 1)
        m = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def get_field(base, ds, var, iso, lat0, lat1, lon0, lon1):
    """Return a (rows north->south, cols west->east in 0-360) float array, NaN where there is no data."""
    c0, c1 = lon0 + STEP / 2, lon1 - STEP / 2
    segs = []
    if c0 < 180: segs.append((c0, min(c1, 179.975)))
    if c1 > 180: segs.append((max(c0, 180.025) - 360, c1 - 360))
    parts = []
    for x0, x1 in segs:
        a, b = lat0 + STEP / 2, lat1 - STEP / 2
        for ya, yb in ((a, b), (b, a)):    # some ERDDAP axes want the range reversed
            url = (f"{base}/griddap/{ds}.nc?{var}%5B({iso})%5D%5B({ya:.3f}):({yb:.3f})%5D%5B({x0:.3f}):({x1:.3f})%5D")
            try:
                data = http(url).read()
                break
            except Exception as e:
                last = e
        else:
            raise last
        with tempfile.NamedTemporaryFile(suffix=".nc") as t:
            t.write(data); t.flush()
            with Dataset(t.name) as nc:
                lat = np.array(nc["latitude"][:]); arr = np.ma.filled(nc[var][:].astype("float64"), np.nan)[0]
        parts.append(arr[::-1] if lat[0] < lat[-1] else arr)   # -> north at the top
    return np.concatenate(parts, axis=1)


def deployed_date():
    try:
        return json.load(urllib.request.urlopen(SITE_URL + "/data/meta.json", timeout=30)).get("date")
    except Exception:
        return None


def set_output(changed):
    if os.environ.get("GITHUB_OUTPUT"):
        open(os.environ["GITHUB_OUTPUT"], "a").write(f"changed={'true' if changed else 'false'}\n")


def main():
    lon0, lon1, poly_lat0, poly_lat1 = grid_bounds(GEOJSON)
    lat0, lat1 = LAT_MIN, LAT_MAX
    cols, rows = round((lon1 - lon0) / STEP), round((lat1 - lat0) / STEP)
    mask = build_mask(GEOJSON, lon0, lat1, cols, rows)
    row_lat = lat1 - (np.arange(rows) + 0.5) * STEP
    mask[(row_lat < poly_lat0) | (row_lat > poly_lat1), :] = True    # rows beyond the polygon's latitude range are not clipped
    print(f"Grid {cols} x {rows}, lon {lon0}-{lon1} (0-360), lat {lat0}-{lat1}")

    fields, err = None, None
    for base, ds in SERVERS:
        try:
            iso = newest_time(base, ds)
            print(f"{base}: newest = {iso}")
            if os.environ.get("FORCE") != "1" and (deployed_date() or "") >= iso[:10]:
                print("Site already shows this date; nothing to do.")
                return set_output(False)
            fields = {L["id"]: get_field(base, ds, L["var"], iso, lat0, lat1, lon0, lon1) for L in LAYERS}
            for k, f in fields.items():
                if f.shape != (rows, cols): raise ValueError(f"{k}: got {f.shape}, expected {(rows, cols)}")
            source = base
            break
        except Exception as e:
            print(f"Server failed ({base}): {e}"); err = e; fields = None
    if fields is None:
        sys.exit(f"All servers failed: {err}")

    os.makedirs(OUT, exist_ok=True)
    for L in LAYERS:
        f = np.where(mask, fields[L["id"]], np.nan)
        valid = np.isfinite(f)
        if valid.sum() < 0.2 * mask.sum():
            sys.exit(f"{L['id']}: only {valid.sum()} valid cells - refusing to publish")
        lo, hi = L["valid"]
        if np.mean((f[valid] < lo) | (f[valid] > hi)) > 0.01:
            sys.exit(f"{L['id']}: values outside {lo}..{hi} - refusing to publish")
        print(f"{L['id']}: {valid.sum():,} valid cells, min {f[valid].min():.2f}, max {f[valid].max():.2f}, mean {f[valid].mean():.2f}")
        q = np.full(f.shape, NODATA, dtype="<i2")
        q[valid] = np.clip(np.round(f[valid] * SCALE), -30000, 30000)
        with open(os.path.join(OUT, L["id"] + ".bin.gz"), "wb") as fh:
            fh.write(gzip.compress(q.tobytes(), 9))
    meta = dict(date=iso[:10], time=iso, source=source, generated=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                lon0=lon0, lat_top=lat1, step=STEP, cols=cols, rows=rows, scale=SCALE, nodata=NODATA,
                layers=[dict({k: L[k] for k in ("id", "title", "units", "min", "max", "stops")}, clip_low=L.get("clip_low", True)) for L in LAYERS])
    json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=1)
    print("Wrote", OUT, "for", iso[:10])
    set_output(True)


if __name__ == "__main__":
    main()
