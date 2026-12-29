"""DCP1 pack writer and reader (version 1). Standard library only.

The format is specified in docs/tech/DCP1.md. This module follows that document; if
the two disagree, the document wins and this file is the bug.

Records are dicts with a "type" key:
  road:     id, highway, name, lanes, oneway, maxspeed, src, pts
  building: id, name, height_m, levels, src, pts
where pts is a list of (lon, lat) tuples in degrees. None means "missing" for a number
or string; strings are stored as "" when missing.
"""
import hashlib
import json
import struct
import zlib

MAGIC = b"DCP1"
VERSION = 1
SCHEMA_VERSION = 1
MISSING = -2147483648  # INT_MIN32 sentinel for a missing number
COORD_SCALE = 10_000_000  # 1e-7 degree units
ZLIB_LEVEL = 6

ROAD_FIELDS = ["id", "highway", "name", "lanes", "oneway", "maxspeed", "src", "pts_n", "lon_e7", "lat_e7"]
BUILDING_FIELDS = ["id", "name", "height_mm", "levels", "src", "pts_n", "lon_e7", "lat_e7"]


class _Strings:
    def __init__(self):
        self.items = [""]
        self.index = {"": 0}

    def idx(self, s):
        s = "" if s is None else str(s)
        if s not in self.index:
            self.index[s] = len(self.items)
            self.items.append(s)
        return self.index[s]


def _delta(values):
    out, prev = [], 0
    for v in values:
        out.append(v - prev)
        prev = v
    return out


def _undelta(values):
    out, acc = [], 0
    for v in values:
        acc += v
        out.append(acc)
    return out


def _int_or_missing(v):
    return MISSING if v is None else int(v)


def _columns(records, rtype, strings):
    """Return the columns (lists of ints) for one record type, in field order."""
    recs = [r for r in records if r["type"] == rtype]
    cols = {f: [] for f in (ROAD_FIELDS if rtype == "road" else BUILDING_FIELDS)}
    lon, lat = [], []
    for r in recs:
        if rtype == "road":
            cols["id"].append(int(r["id"]))
            cols["highway"].append(strings.idx(r.get("highway")))
            cols["name"].append(strings.idx(r.get("name")))
            cols["lanes"].append(_int_or_missing(r.get("lanes")))
            cols["oneway"].append(1 if r.get("oneway") else 0)
            cols["maxspeed"].append(_int_or_missing(r.get("maxspeed")))
            cols["src"].append(strings.idx(r.get("src")))
        else:
            h = r.get("height_m")
            cols["id"].append(int(r["id"]))
            cols["name"].append(strings.idx(r.get("name")))
            cols["height_mm"].append(MISSING if h is None else int(round(float(h) * 1000)))
            cols["levels"].append(_int_or_missing(r.get("levels")))
            cols["src"].append(strings.idx(r.get("src")))
        pts = r.get("pts") or []
        cols["pts_n"].append(len(pts))
        for x, y in pts:
            lon.append(int(round(x * COORD_SCALE)))
            lat.append(int(round(y * COORD_SCALE)))
    cols["lon_e7"] = lon
    cols["lat_e7"] = lat
    return len(recs), cols


def _encode_table(n, cols, field_order):
    out = bytearray(struct.pack("<I", n))
    for f in field_order:
        vals = _delta(cols[f])
        out += struct.pack("<%dq" % len(vals), *vals)
    return bytes(out)


def _body(records):
    strings = _Strings()
    n_road, road_cols = _columns(records, "road", strings)
    n_bld, bld_cols = _columns(records, "building", strings)
    tables = _encode_table(n_road, road_cols, ROAD_FIELDS) + _encode_table(n_bld, bld_cols, BUILDING_FIELDS)
    st = bytearray(struct.pack("<I", len(strings.items)))
    for s in strings.items:
        b = s.encode("utf-8")
        st += struct.pack("<I", len(b)) + b
    return bytes(st) + tables, {"road": n_road, "building": n_bld}


def _bounds_of(records):
    xs = [p[0] for r in records for p in (r.get("pts") or [])]
    ys = [p[1] for r in records for p in (r.get("pts") or [])]
    if not xs:
        return {"west": 0.0, "south": 0.0, "east": 0.0, "north": 0.0}
    return {"west": min(xs), "south": min(ys), "east": max(xs), "north": max(ys)}


def encode_pack(pack_id, records, bounds=None):
    """Return the complete DCP1 file as bytes. Same input gives the same bytes."""
    for r in records:
        if r.get("type") not in ("road", "building"):
            raise ValueError(f"unknown record type: {r.get('type')!r}")
    body, counts = _body(records)
    header = {
        "format": "DCP1",
        "version": VERSION,
        "schema_version": SCHEMA_VERSION,
        "pack_id": pack_id,
        "bounds_wgs84": bounds if bounds is not None else _bounds_of(records),
        "counts": counts,
        "compression": "zlib",
        "body_len": len(body),
        "body_sha256": hashlib.sha256(body).hexdigest(),
        "precision": "1e-7 deg",
    }
    hjson = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return (MAGIC + struct.pack("<H", VERSION) + struct.pack("<I", len(hjson)) + hjson
            + zlib.compress(body, ZLIB_LEVEL))


def write_pack(path, pack_id, records, bounds=None):
    """Write one DCP1 pack to path. Returns the number of bytes written."""
    data = encode_pack(pack_id, records, bounds)
    with open(path, "wb") as fh:
        fh.write(data)
    return len(data)


def _take(buf, pos, fmt):
    size = struct.calcsize(fmt)
    return struct.unpack_from(fmt, buf, pos)[0], pos + size


def _read_column(buf, pos, n):
    vals = struct.unpack_from("<%dq" % n, buf, pos)
    return _undelta(vals), pos + 8 * n


def _read_table(buf, pos, n, fields):
    """Read one record table. pts_n has n values; lon_e7 and lat_e7 are flattened over all points."""
    cols = {}
    total = None
    for f in fields:
        length = total if f in ("lon_e7", "lat_e7") else n
        cols[f], pos = _read_column(buf, pos, length)
        if f == "pts_n":
            total = sum(cols[f])
    return cols, pos


def read_pack(path):
    """Read a DCP1 file. Returns {"header": dict, "records": [dict, ...]}."""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:4] != MAGIC:
        raise ValueError(f"not a DCP1 file (magic {data[:4]!r})")
    version, pos = _take(data, 4, "<H")
    if version != VERSION:
        raise ValueError(f"unsupported DCP1 version {version}; this reader knows {VERSION}")
    hlen, pos = _take(data, pos, "<I")
    header = json.loads(data[pos:pos + hlen].decode("utf-8"))
    pos += hlen
    body = zlib.decompress(data[pos:])
    if len(body) != header["body_len"]:
        raise ValueError("body length does not match the header")
    if hashlib.sha256(body).hexdigest() != header["body_sha256"]:
        raise ValueError("body sha256 does not match the header")

    p = 0
    n_str, p = _take(body, p, "<I")
    strings = []
    for _ in range(n_str):
        ln, p = _take(body, p, "<I")
        strings.append(body[p:p + ln].decode("utf-8"))
        p += ln

    def s(i):
        return strings[i]

    records = []
    n_road, p = _take(body, p, "<I")
    cols, p = _read_table(body, p, n_road, ROAD_FIELDS)
    ptr = 0
    lon_all, lat_all = cols.pop("lon_e7"), cols.pop("lat_e7")
    for i in range(n_road):
        k = cols["pts_n"][i]
        pts = [(lon_all[j] / COORD_SCALE, lat_all[j] / COORD_SCALE) for j in range(ptr, ptr + k)]
        ptr += k
        records.append({
            "type": "road",
            "id": cols["id"][i],
            "highway": s(cols["highway"][i]),
            "name": s(cols["name"][i]),
            "lanes": None if cols["lanes"][i] == MISSING else cols["lanes"][i],
            "oneway": cols["oneway"][i],
            "maxspeed": None if cols["maxspeed"][i] == MISSING else cols["maxspeed"][i],
            "src": s(cols["src"][i]),
            "pts": pts,
        })

    n_bld, p = _take(body, p, "<I")
    cols, p = _read_table(body, p, n_bld, BUILDING_FIELDS)
    ptr = 0
    lon_all, lat_all = cols.pop("lon_e7"), cols.pop("lat_e7")
    for i in range(n_bld):
        k = cols["pts_n"][i]
        pts = [(lon_all[j] / COORD_SCALE, lat_all[j] / COORD_SCALE) for j in range(ptr, ptr + k)]
        ptr += k
        h = cols["height_mm"][i]
        records.append({
            "type": "building",
            "id": cols["id"][i],
            "name": s(cols["name"][i]),
            "height_m": None if h == MISSING else h / 1000,
            "levels": None if cols["levels"][i] == MISSING else cols["levels"][i],
            "src": s(cols["src"][i]),
            "pts": pts,
        })
    return {"header": header, "records": records}
