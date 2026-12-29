# DCP1 — the pack format

DCP1 is a small, self-describing binary file format that holds one piece of the
city (a "pack"). One pack is one 1 km cell of the pilot grid (see 2.2.1 and
D-011). A pack is readable from Python and from Godot with the same layout, so
both readers agree byte for byte (see 2.6.1).

The format is deliberately simple: a magic number, a JSON header, and a
zlib-compressed columnar body. There is no external index; the header carries
everything a reader needs to find its way.

## Layout

A DCP1 file is, in order:

```
+----------------+----------------+----------------+
| magic (4 B)    | version (1 B)  | header length  |
+----------------+----------------+----------------+
| JSON header    |  (header len B)                 |
+----------------+----------------+----------------+
| zlib-compressed body                  |
+----------------+----------------+----------------+
```

1. **Magic** — the 4 ASCII bytes `DCP1` (0x44 0x43 0x50 0x31). A reader checks
   these first and refuses any file that does not start with them.
2. **Version** — one byte, the format version. Currently `1`. A reader accepts
   the version it was built for and rejects anything higher.
3. **Header length** — 4 bytes, little-endian unsigned int (`<I` in `struct`),
   the number of bytes the JSON header occupies.
4. **JSON header** — UTF-8 JSON, exactly `header length` bytes. See below.
5. **Body** — the remainder of the file: one zlib stream (raw deflate,
   `zlib.compress`). Decompressed, it is a columnar record store. See "Body".

## The JSON header

The header is a single JSON object with these keys:

| key             | type   | meaning                                            |
|-----------------|--------|----------------------------------------------------|
| `pack_id`       | string | pack identifier, e.g. `P_0_0` (see 2.2.1)         |
| `schema`        | int    | schema version of the records in the body          |
| `record_count`  | int    | number of records (rows) in the body               |
| `field_names`   | array  | ordered field names, one per column in the body    |
| `field_types`   | array  | ordered field types, parallel to `field_names`     |
| `bounds`        | object | pack bounds `{west, south, east, north}` in metres |
| `body_sha256`   | string | hex sha256 of the **compressed** body bytes        |

The header is the contract between writer and reader. `field_names` and
`field_types` let a reader walk the body without any other file.
`body_sha256` lets a reader verify the body survived transport.

## The body

The body, after zlib decompression, is a **columnar** store: one column per
field, in the order given by `field_names`. There is no row interleaving.

For each field, the column is stored as:

- a 1-byte type tag (see field types below), then
- the field's values, one after another, in record order.

### Field types

| tag | type name | storage                                             |
|-----|-----------|-----------------------------------------------------|
| `i` | int       | signed 32-bit, little-endian (`<i`); **delta-coded** |
| `f` | float     | 32-bit IEEE-754, little-endian (`<f`)               |
| `s` | string    | 2-byte little-endian length, then UTF-8 bytes       |

### Delta coding for integers

Integer columns are **delta-coded**. The first value is stored as-is. Every
subsequent value stores the difference from the previous value (current minus
previous), as a signed 32-bit little-endian int. A reader decodes by
accumulating: `value[i] = stored[i] + value[i-1]`, with `value[-1] = 0`.

Delta coding keeps smoothly varying values (coordinates along a road, for
example) small, which compresses well under zlib.

### Record assembly

A reader walks the columns in `field_names` order, decoding each column, then
zips the columns back into records: record `i` takes value `i` from every
column. This is why the body is columnar — a reader can decode a single field
without decoding the others.

## Record types and field table

The first schema stores two record types: **road** and **building**. Each field
below has a name, a storage type (one of the field types in "The body"), a unit,
and the meaning of its `src` tag — where the value came from in the source OSM
data. Field names and types are repeated in the header (`field_names`,
`field_types`), so the body is self-describing.

### road

A road is a polyline: a sequence of `(x, y)` points in metres, with the tags
kept from the OSM way (step 1.3.2).

| name       | type   | unit    | src tag meaning                                                              |
|------------|--------|---------|-------------------------------------------------------------------------------|
| `id`       | int    | -       | the OSM way id; unique within the pack, delta-coded                          |
| `highway`  | string | -       | the OSM `highway` tag value (e.g. `primary`, `residential`)                  |
| `name`     | string | -       | the OSM `name` tag; empty string if unnamed                                  |
| `lanes`    | int    | count   | the OSM `lanes` tag; 0 if absent                                              |
| `oneway`   | int    | 0/1     | the OSM `oneway` tag: 1 if one-way, 0 otherwise                              |
| `maxspeed` | int    | km/h    | the OSM `maxspeed` tag parsed to an int; 0 if absent or unparseable          |
| `points`   | points | metres  | list of `(x, y)` in UTM 18N metres, delta-coded per coordinate                |

### building

A building is a polygon (a closed ring of points), either a single OSM way or a
multipolygon relation (step 1.3.3).

| name             | type   | unit    | src tag meaning                                                             |
|------------------|--------|---------|-----------------------------------------------------------------------------|
| `id`             | int    | -       | the OSM way/relation id; unique within the pack, delta-coded                |
| `building`       | string | -       | the OSM `building` tag value (e.g. `yes`, `residential`); empty if absent   |
| `height`         | float  | metres  | the OSM `height` tag parsed to metres; 0.0 if absent or unparseable         |
| `building:levels`| float  | levels  | the OSM `building:levels` tag; 0.0 if absent                                |
| `name`           | string | -       | the OSM `name` tag; empty string if unnamed                                 |
| `points`         | points | metres  | list of `(x, y)` in UTM 18N metres, delta-coded per coordinate, closed ring |

`points` is a compound value: each point is two delta-coded ints (`x`, `y`). A
reader decodes the column as a flat sequence of ints. To keep per-record
boundaries, a points column is a single continuous delta-coded int sequence
where each record contributes a **point count** followed by that record's
`x`, `y` values in order: `count, x1, y1, x2, y2, ...`. The reader walks it
incrementally — read a count, then that many points — for every record. The
column type tag for `points` is `i` (int); the count-prefix and pairing are a
property of the field, declared by the schema (`field_kinds`), not by the
storage type.

## Versioning

- The **format** version (the byte after the magic) changes only when the
  layout above changes. Bumping it is a breaking change.
- The **schema** version (in the header) changes when the record fields change.
  A reader supports the schema versions it knows and rejects higher ones.
