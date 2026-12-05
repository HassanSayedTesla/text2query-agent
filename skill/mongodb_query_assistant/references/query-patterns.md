# MongoDB query patterns

All examples are aggregation pipelines. Wrap the array in
`db.<collection>.aggregate([...])` and validate it before running.

## Equality and comparison

```json
[{ "$match": { "status": "active" } }]
```

```json
[{ "$match": { "year": { "$gte": 2000, "$lt": 2010 } } }]
```

Operators: `$eq`, `$ne`, `$gt`, `$gte`, `$lt`, `$lte`, `$in`, `$nin`.

## Logical operators

```json
[
  {
    "$match": {
      "$or": [
        { "country": "EG" },
        { "country": "AE" }
      ],
      "active": true
    }
  }
]
```

`$and` is the default when several fields appear in one object. Use `$or`,
`$nor`, and `$not` explicitly.

## Arrays

```json
[{ "$match": { "tags": "mongodb" } }]
```

A scalar match on an array field matches when any element equals it. Use
`$all` for every element, `$size` for length, and `$elemMatch` for conditions on
one element:

```json
[{ "$match": { "scores": { "$elemMatch": { "$gte": 90, "$lt": 95 } } } }]
```

## Text and regular expressions

```json
[{ "$match": { "title": { "$regex": "^The ", "$options": "i" } } }]
```

Prefer a case-insensitive anchored regex. Avoid unanchored regex on large
collections; it cannot use an index.

For full-text search, use `$text` only when the collection has a text index:

```json
[{ "$match": { "$text": { "$search": "space station" } } }]
```

## Null and missing fields

```json
[{ "$match": { "deleted_at": null } }]
```

`null` matches both missing fields and fields explicitly set to `null`. To match
only missing fields:

```json
[{ "$match": { "deleted_at": { "$exists": false } } }]
```

## Dates

JSON has no date type, so date fields may be stored as `ISODate` or strings.
Convert when needed:

```json
[
  {
    "$match": {
      "$expr": {
        "$gte": ["$created_at", { "$dateFromString": { "dateString": "2024-01-01" } }]
      }
    }
  }
]
```

If the field is already a date, compare with `{"$date": "2024-01-01T00:00:00Z"}`.

## Projection

Return only what the answer needs:

```json
[
  { "$match": { "year": 2010 } },
  { "$project": { "_id": 0, "title": 1, "year": 1, "rated": 1 } }
]
```

## Sorting and pagination

```json
[
  { "$match": { "year": { "$gte": 2000 } } },
  { "$sort": { "imdb.rating": -1 } },
  { "$skip": 0 },
  { "$limit": 10 }
]
```

Sort before `$skip`/`$limit`. The validator caps `$limit` at 100 by default.

## Nested fields

Use dot notation for embedded documents:

```json
[{ "$match": { "imdb.rating": { "$gte": 8 } } }]
```

## Counting

```json
[{ "$match": { "country": "EG" } }, { "$count": "total" }]
```

## Distinct values

```json
[
  { "$group": { "_id": "$country" } },
  { "$sort": { "_id": 1 } },
  { "$limit": 50 }
]
```

## Common mistakes

- Using `find()` syntax instead of an aggregation pipeline.
- Unquoted keys, which make the pipeline invalid JSON.
- Comparing a number field to a string (`"2010"` instead of `2010`).
- Sorting before filtering, which forces a full scan.
- Forgetting that `$limit` in the middle of a pipeline limits intermediate
  documents, not the final result.
