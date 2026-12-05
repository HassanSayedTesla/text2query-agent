# Aggregation examples

## Group and count

> How many movies per decade?

```json
[
  {
    "$group": {
      "_id": { "$multiply": [{ "$floor": { "$divide": ["$year", 10] } }, 10] },
      "movies": { "$sum": 1 }
    }
  },
  { "$sort": { "_id": 1 } }
]
```

## Top N per group

> The three highest-rated movies for each genre.

```json
[
  { "$unwind": "$genres" },
  { "$sort": { "genres": 1, "imdb.rating": -1 } },
  {
    "$group": {
      "_id": "$genres",
      "top": { "$push": { "title": "$title", "rating": "$imdb.rating" } }
    }
  },
  { "$project": { "top": { "$slice": ["$top", 3] } } },
  { "$sort": { "_id": 1 } }
]
```

## Join with another collection

> The five movies with the most comments.

```json
[
  {
    "$lookup": {
      "from": "comments",
      "localField": "_id",
      "foreignField": "movie_id",
      "as": "comments"
    }
  },
  { "$addFields": { "comment_count": { "$size": "$comments" } } },
  { "$sort": { "comment_count": -1 } },
  { "$limit": 5 },
  { "$project": { "_id": 0, "title": 1, "comment_count": 1 } }
]
```

## Filtered join

> For each of the ten newest movies, show up to three recent comments.

```json
[
  { "$sort": { "year": -1 } },
  { "$limit": 10 },
  {
    "$lookup": {
      "from": "comments",
      "let": { "movie": "$_id" },
      "pipeline": [
        { "$match": { "$expr": { "$eq": ["$movie_id", "$$movie"] } } },
        { "$sort": { "date": -1 } },
        { "$limit": 3 },
        { "$project": { "_id": 0, "text": 1, "date": 1 } }
      ],
      "as": "recent_comments"
    }
  },
  { "$project": { "_id": 0, "title": 1, "year": 1, "recent_comments": 1 } }
]
```

## Several summaries at once

> Give me the total count, the average runtime, and the five longest movies.

```json
[
  {
    "$facet": {
      "total": [{ "$count": "n" }],
      "average_runtime": [
        { "$group": { "_id": null, "avg": { "$avg": "$runtime" } } },
        { "$project": { "_id": 0, "avg": 1 } }
      ],
      "longest": [
        { "$sort": { "runtime": -1 } },
        { "$limit": 5 },
        { "$project": { "_id": 0, "title": 1, "runtime": 1 } }
      ]
    }
  }
]
```

## Bucket by rating

> Count movies in rating bands.

```json
[
  {
    "$bucket": {
      "groupBy": "$imdb.rating",
      "boundaries": [0, 5, 6, 7, 8, 9, 10.01],
      "default": "unrated",
      "output": { "movies": { "$sum": 1 } }
    }
  }
]
```

## Running total

> Show the cumulative number of movies released per year.

```json
[
  { "$match": { "year": { "$gte": 1990 } } },
  { "$group": { "_id": "$year", "releases": { "$sum": 1 } } },
  { "$sort": { "_id": 1 } },
  {
    "$setWindowFields": {
      "sortBy": { "_id": 1 },
      "output": {
        "running_total": { "$sum": "$releases", "window": { "documents": ["unbounded", "current"] } }
      }
    }
  }
]
```

## Derived fields

> Classify movies as short, normal, or long.

```json
[
  {
    "$addFields": {
      "length": {
        "$switch": {
          "branches": [
            { "case": { "$lt": ["$runtime", 90] }, "then": "short" },
            { "case": { "$lte": ["$runtime", 150] }, "then": "normal" }
          ],
          "default": "long"
        }
      }
    }
  },
  { "$group": { "_id": "$length", "movies": { "$sum": 1 } } },
  { "$sort": { "movies": -1 } }
]
```

## Date formatting

> Count comments per month.

```json
[
  {
    "$group": {
      "_id": { "$dateToString": { "format": "%Y-%m", "date": "$date" } },
      "comments": { "$sum": 1 }
    }
  },
  { "$sort": { "_id": 1 } }
]
```
