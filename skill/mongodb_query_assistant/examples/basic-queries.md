# Basic query examples

Each example shows a question and the validated aggregation command.

## Filter by one field

> Which movies were released in 2010?

```json
[{ "$match": { "year": 2010 } }, { "$project": { "_id": 0, "title": 1, "year": 1 } }]
```

## Range filter

> Show movies released between 2000 and 2009.

```json
[
  { "$match": { "year": { "$gte": 2000, "$lte": 2009 } } },
  { "$project": { "_id": 0, "title": 1, "year": 1 } },
  { "$sort": { "year": 1 } }
]
```

## Case-insensitive text match

> Find titles that start with "The".

```json
[
  { "$match": { "title": { "$regex": "^The ", "$options": "i" } } },
  { "$project": { "_id": 0, "title": 1 } },
  { "$limit": 20 }
]
```

## Match an array element

> Which movies are tagged both "Action" and "Sci-Fi"?

```json
[
  { "$match": { "genres": { "$all": ["Action", "Sci-Fi"] } } },
  { "$project": { "_id": 0, "title": 1, "genres": 1 } }
]
```

## Nested field

> Show movies rated at least 8.5.

```json
[
  { "$match": { "imdb.rating": { "$gte": 8.5 } } },
  { "$project": { "_id": 0, "title": 1, "rating": "$imdb.rating" } },
  { "$sort": { "rating": -1 } },
  { "$limit": 20 }
]
```

## Missing values

> Find movies with no runtime recorded.

```json
[
  { "$match": { "runtime": { "$exists": false } } },
  { "$project": { "_id": 0, "title": 1 } },
  { "$limit": 20 }
]
```

## Count

> How many movies are in the collection?

```json
[{ "$count": "total" }]
```

## Distinct values

> Which countries appear in the data?

```json
[
  { "$group": { "_id": "$country" } },
  { "$sort": { "_id": 1 } },
  { "$limit": 50 }
]
```

## Pagination

> Show page 3 of the newest movies, 10 per page.

```json
[
  { "$sort": { "year": -1, "title": 1 } },
  { "$skip": 20 },
  { "$limit": 10 },
  { "$project": { "_id": 0, "title": 1, "year": 1 } }
]
```
