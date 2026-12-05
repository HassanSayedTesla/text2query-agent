# MongoDB Query Assistant

Turn natural-language questions into **safe, read-only MongoDB aggregation
pipelines**. The assistant discovers collections, inspects schemas, writes the
pipeline, validates it, runs it with your MongoDB tools, and explains the
result.

## Why it exists

Most "text to MongoDB" prompts happily generate writes or JavaScript. This skill
treats safety as a feature:

- only `db.<collection>.aggregate([...])` is allowed;
- `$out`, `$merge`, `$where`, `$function`, `$accumulator`, and `$eval` are
  rejected;
- results are capped at 100 documents by default;
- every pipeline is checked by `scripts/validate_query.py` before it runs.

## Requirements

- An AI agent that can load a skill (Claude Code, Cursor, Codex, Gemini CLI,
  ChatGPT, and others).
- Access to a MongoDB database through the agent's tools, such as a MongoDB MCP
  server. The skill never asks for or stores credentials.

## Layout

```
mongodb_query_assistant/
├── SKILL.md
├── references/
│   ├── query-patterns.md
│   ├── aggregation-guide.md
│   └── safety-guidelines.md
├── scripts/
│   └── validate_query.py
├── examples/
│   ├── basic-queries.md
│   ├── aggregation-examples.md
│   └── conversation-examples.md
└── LICENSE
```

## Using the validator directly

```bash
echo 'db.movies.aggregate([{"$match": {"year": 2010}}, {"$count": "n"}])' \
  | python scripts/validate_query.py --json
```

Accepted queries print `{"ok": true, "query": "..."}`. Rejected queries print
`{"ok": false, "error": "..."}` and exit with status 1.

## License

MIT. See [LICENSE.md](LICENSE.md).
