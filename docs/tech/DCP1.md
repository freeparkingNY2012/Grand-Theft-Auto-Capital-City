# DCP1 Pack Format Specification

`DCP1` is the binary pack format for Grand Theft Auto: Capital City. Each `.dcp1` file holds one 1 km × 1 km cell of city data (roads and buildings) in a self-contained, deterministic, columnar layout readable from both Python and Godot (GDScript).

## File Layout

All multi-byte integers are **little-endian**.

| Offset | Size | Field | Description |
|---|---|---|---|
| 0 | 4 bytes | `magic` | ASCII `DCP1` (`0x44 0x43 0x50 0x31`) |
| 4 | 4 bytes | `version` | Format version (`uint32`, currently `1`) |
| 8 | 4 bytes | `header_len` | Byte length of the JSON header (`uint32`) |
| 12 | `header_len` | `header` | UTF-8 encoded JSON object |
| `12 + header_len` | to EOF | `body` | `zlib`-compressed columnar payload |

## JSON Header

The header is a UTF-8 JSON object with the following required keys:

- `pack_id` (string): Cell identifier, e.g. `"P_0_0"`.
- `bounds` (object): Cell bounds in WGS84 or local metres: `{"west": float, "south": float, "east": float, "north": float}`.
- `counts` (object): Record counts: `{"roads": int, "buildings": int}`.
- `schema_version` (int): Schema version for the column definitions (currently `1`).
- `body_sha256` (string): Lowercase hex SHA-256 digest of the **uncompressed** body bytes.

## Body

The body is a single `zlib`-compressed byte stream. When decompressed, its SHA-256 digest must match `header.body_sha256`.

### Columnar Storage

Records are stored **one column per field**, in fixed order:
1. All `road` columns (length = `counts.roads`, or total vertex count for geometry arrays).
2. All `building` columns (length = `counts.buildings`, or total vertex count for footprint arrays).

### Encoding Rules

- **Integer columns (`int32` / `int64`)**: Delta-coded. The first element is stored as-is (`v[0]`), and each subsequent element `i > 0` is stored as `v[i] - v[i-1]`.
- **Float columns (`float32`)**: Stored as IEEE 754 32-bit little-endian floats.
- **String columns**: Stored as `uint16` byte length followed by UTF-8 bytes.
- **Array / geometry columns**: Stored as a `uint32` count per record (delta-coded or raw `uint32` lengths) followed by the flattened coordinate values.

## Record Types and Fields

Every fused field carries a `src` tag indicating its provenance:
- `OSM`: Read directly from an OpenStreetMap tag.
- `DERIVED`: Computed from another OSM tag (for example, height from `building:levels * 3.2`).
- `PROC`: Procedural fallback when no source tag was present.

### `road` Records

| Field | Type | Unit | `src` tag meaning |
|---|---|---|---|
| `id` | `int64` | OSM way ID | `OSM` |
| `highway` | `string` | OSM class (e.g. `primary`, `residential`) | `OSM` or `PROC` |
| `name` | `string` | UTF-8 street name | `OSM` or `PROC` |
| `lanes` | `int32` | lane count | `OSM` or `PROC` |
| `oneway` | `int32` | boolean (`0` or `1`) | `OSM` or `PROC` |
| `maxspeed` | `float32` | km/h | `OSM` or `PROC` |
| `points` | `array<float32>` | local metres `(x, z)` pairs | `OSM` |
| `src` | `string` | provenance tag (`OSM`, `DERIVED`, `PROC`) | — |

### `building` Records

| Field | Type | Unit | `src` tag meaning |
|---|---|---|---|
| `id` | `int64` | OSM way/relation ID | `OSM` |
| `building` | `string` | OSM type (e.g. `yes`, `commercial`) | `OSM` or `PROC` |
| `name` | `string` | UTF-8 building name | `OSM` or `PROC` |
| `height` | `float32` | metres | `OSM`, `DERIVED`, or `PROC` |
| `levels` | `int32` | floor count | `OSM` or `PROC` |
| `footprint` | `array<float32>` | local metres `(x, z)` polygon ring | `OSM` |
| `src` | `string` | provenance tag (`OSM`, `DERIVED`, `PROC`) | — |
