# Aggregation pipeline guide

A pipeline is a JSON array of stages. Each stage transforms the documents and
passes them to the next. Keep `$match` and `$project` early to reduce work.

## Stage cheat sheet

| Stage | Purpose | Example |
| --- | --- | --- |
| `$match` | Filter documents | `{ "$match": { "year": 2010 } }` |
| `$project` | Select, rename, compute fields | `{ "$project": { "title": 1, "decade": { "$subtract": ["$year", { "$mod": ["$year", 10] }] } } }` |
| `$addFields` | Add fields without dropping others | `{ "$addFields": { "total": { "$add": ["$price", "$tax"] } } }` |
| `$sort` | Order documents | `{ "$sort": { "rating": -1 } }` |
| `$limit` | Keep the first N documents | `{ "$limit": 10 }` |
| `$skip` | Drop the first N documents | `{ "$skip": 20 }` |
| `$group` | Aggregate by a key | `{ "$group": { "_id": "$country", "n": { "$sum": 1 } } }` |
| `$count` | Replace the stream with a count | `{ "$count": "total" }` |
| `$unwind` | Flatten an array into documents | `{ "$unwind": "$genres" }` |
| `$lookup` | Join another collection | see below |
| `$facet` | Run several sub-pipelines | see below |
| `$bucket` | Group into ranges | see below |
| `$setWindowFields` | Running totals and ranks | see below |
| `$replaceRoot` | Promote a sub-document | `{ "$replaceRoot": { "newRoot": "$address" } }` |

## Grouping

Count documents per value:

```json
[
  { "$group": { "_id": "$country", "total": { "$sum": 1 } } },
  { "$sort": { "total": -1 } },
  { "$limit": 10 }
]
```

Average and extremes:

```json
[
  {
    "$group": {
      "_id": "$genre",
      "avg_rating": { "$avg": "$rating" },
      "best": { "$max": "$rating" },
      "worst": { "$min": "$rating" }
    }
  },
  { "$sort": { "avg_rating": -1 } }
]
```

Use `$sum: 1` to count, `$avg`, `$min`, `$max`, `$first`, `$last`, `$push`, and
`$addToSet`.

## Joining collections

```json
[
  { "$match": { "year": 2010 } },
  {
    "$lookup": {
      "from": "comments",
      "localField": "_id",
      "foreignField": "movie_id",
      "as": "comments"
    }
  },
  { "$addFields": { "comment_count": { "$size": "$comments" } } },
  { "$project": { "title": 1, "comment_count": 1 } },
  { "$sort": { "comment_count": -1 } },
  { "$limit": 10 }
]
```

Use the `pipeline` form of `$lookup` when you need to filter or project the
joined documents:

```json
[
  {
    "$lookup": {
      "from": "comments",
      "let": { "movie": "$_id" },
      "pipeline": [
        { "$match": { "$expr": { "$eq": ["$movie_id", "$$movie"] } } },
        { "$limit": 5 }
      ],
      "as": "recent_comments"
    }
  }
]
```

## Multiple summaries at once

`$facet` runs independent sub-pipelines over the same input:

```json
[
  { "$match": { "year": { "$gte": 2000 } } },
  {
    "$facet": {
      "by_decade": [
        { "$group": { "_id": { "$subtract": ["$year", { "$mod": ["$year", 10] }] }, "n": { "$sum": 1 } } },
        { "$sort": { "_id": 1 } }
      ],
      "top_rated": [
        { "$sort": { "rating": -1 } },
        { "$limit": 5 },
        { "$project": { "title": 1, "rating": 1 } }
      ],
      "total": [{ "$count": "n" }]
    }
  }
]
```

## Ranges

```json
[
  {
    "$bucket": {
      "groupBy": "$rating",
      "boundaries": [0, 5, 7, 8, 9, 10.01],
      "default": "other",
      "output": { "count": { "$sum": 1 } }
    }
  }
]
```

## Running totals and ranks

```json
[
  { "$match": { "country": "EG" } },
  { "$sort": { "date": 1 } },
  {
    "$setWindowFields": {
      "partitionBy": "$account",
      "sortBy": { "date": 1 },
      "output": {
        "running_total": { "$sum": "$amount", "window": { "documents": ["unbounded", "current"] } }
      }
    }
  },
  { "$limit": 100 }
]
```

## String and date helpers

- Strings: `$concat`, `$toLower`, `$toUpper`, `$trim`, `$split`, `$substrCP`,
  `$regexMatch`.
- Dates: `$year`, `$month`, `$dayOfMonth`, `$dateToString`,
  `$dateFromString`, `$dateTrunc`.
- Types: `$toInt`, `$toDouble`, `$toDate`, `$toString`, `$convert`.

## Performance tips

- Put `$match` before `$group`, `$lookup`, and `$sort` whenever possible.
- `$project` early to drop large fields you do not need.
- `$lookup` with a pipeline that starts with `$match` on the foreign field is
  much cheaper than joining everything.
- `$facet` cannot use indexes inside its sub-pipelines; keep each one small.
- The validator caps results; ask a narrower question instead of raising the cap.
