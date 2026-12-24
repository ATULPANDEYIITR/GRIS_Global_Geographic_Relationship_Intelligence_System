# API reference

Base URL: `http://127.0.0.1:8765`. All writes use `Content-Type: application/json`. Error responses have the form `{"error":"message"}`. The request body limit is 1,000,000 bytes.

## Location

```json
{
  "name": "New Delhi",
  "kind": "city",
  "country": "India",
  "latitude": 28.6139,
  "longitude": 77.209,
  "tags": ["hub", "research"],
  "notes": "Operator-provided context"
}
```

`name` is required and limited to 120 characters. `kind` is one of `city`, `country`, `region`, `site`, `port`, `airport`, or `other`. Latitude must be between -90 and 90; longitude must be between -180 and 180. Tags are optional, unique case-insensitively, and limited to 12 items of 32 characters each. Notes are optional and limited to 500 characters.

## Relationship

```json
{
  "source_id": "<existing-location-id>",
  "target_id": "<another-location-id>",
  "kind": "collaboration",
  "strength": 3,
  "directed": false,
  "notes": "Evidence or analyst note"
}
```

Relationship kinds are `trade`, `transport`, `collaboration`, `proximity`, `shared-border`, and `custom`. Both endpoints must exist and must differ. Strength is an integer from 1 to 5. `directed` is a boolean.

## Import format

```json
{
  "schema_version": 1,
  "locations": [],
  "relationships": []
}
```

Import validates the entire payload before persisting it. The current workspace is retained when validation or persistence fails. A successful import replaces the current workspace. IDs must be unique, and every relationship endpoint must reference an imported location.

## Errors

- `400`: invalid JSON, missing fields, invalid coordinates, unsupported types, invalid endpoints, or invalid import schema.
- `404`: unknown endpoint or record identifier.
- `405`: unsupported HTTP method.
- `500`: storage failure or an unexpected server-side error.

## Operational considerations

The service is intentionally a local single-user app. It does not implement API authentication, authorization, multi-user concurrency, or CSRF protection. Keep it bound to localhost unless using a separately secured reverse proxy and TLS configuration.
