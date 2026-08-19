# API Reference

## Product APIs

### `POST /api/v1/shorten`

Request:

```json
{"url":"https://example.com/docs","custom_alias":"docs"}
```

Response: `201`

```json
{"code":"docs","short_url":"http://localhost:8000/r/docs","target_url":"https://example.com/docs","created_at":"..."}
```

### `GET /r/{code}`

Resolves the code and records a click event before returning a `307 Temporary Redirect`.

### `GET /api/v1/urls/{code}/analytics`

Returns total click count and first/last click timestamps.

## Agentic workflow APIs

### `POST /api/v1/workflows`

```json
{
  "requirement":"Build a URL shortener with analytics and reliability controls.",
  "scenario":"greenfield",
  "auto_run":true
}
```

### `GET /api/v1/workflows/{workflow_id}`

Returns current state summary and reliability metrics.

### `POST /api/v1/workflows/{workflow_id}/approve`

```json
{"approved":true,"reviewer":"architect","rationale":"Architecture and controls reviewed."}
```

### `POST /api/v1/workflows/{workflow_id}/replan`

Use this when an upstream requirement changes. The orchestrator versions the requirement and invalidates downstream context.
