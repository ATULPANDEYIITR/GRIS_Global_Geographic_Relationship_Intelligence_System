# Architecture

## System boundary

GRIS is a single-user, local-first application. The browser is served by the same Python process as the JSON API. The server binds to loopback by default; it does not provide identity, multi-user authorization, or public hosting.

## Components

```text
Browser (static HTML/CSS/JS)
          |
          | same-origin HTTP / JSON
          v
Python HTTP API (gris/api.py)
          |
          +--> Domain validation (gris/models.py)
          +--> Analytics (gris/analytics.py)
          +--> Atomic JSON store (gris/store.py)
                         |
                         v
                data/workspace.json

C++17 CLI --> C++ geospatial library (cpp/src/geo.cpp)
```

## Domain model

A location is an operator-entered geographic entity with a stable identifier, name, type, optional country/area, decimal-degree latitude and longitude, tags, notes, and timestamps. A relationship connects two distinct location identifiers and records type, integer strength from 1 to 5, direction, notes, and timestamps. Referential integrity is enforced during creation and import. Deleting a location also deletes its attached relationships.

## Persistence

The JSON store uses schema version 1 and standard-library locking. Writes serialize to a temporary file in the destination directory, flush and sync the file, then replace the destination atomically. Failed mutations restore the in-memory snapshot. The store is limited to 2,000 locations and 10,000 relationships; imports must have a valid schema and all relationship endpoints must resolve.

Atomic replacement protects against partial file writes but is not a substitute for backups, encryption at rest, or multi-process database locking. Run one GRIS process per workspace file.

## Analytics

- Haversine great-circle distance uses a mean Earth radius of 6,371.0088 km.
- Shortest path uses breadth-first search over recorded edges. Undirected records are traversable in both directions; directed records only from source to target.
- Connected components and node degree are weak/undirected summaries: every recorded edge connects both endpoints for these two metrics, regardless of its traversal direction. Degree counts unique neighboring locations. Shortest-path traversal still respects direction.
- Network density is recorded relationship count divided by the number of possible unordered location pairs. It is a simple descriptive ratio, not a weighted/directed graph statistic.
- Nearest-pair analysis examines at most 500 locations, ordered by name, to bound worst-case work.

## Frontend

The UI has no third-party runtime dependency. It uses semantic forms, native dialogs, keyboard focus indicators, reduced-motion support, responsive layouts, and text-node rendering for user-controlled content. The world view is a schematic equirectangular projection with simplified continent silhouettes, not an authoritative basemap.

## Security controls

The API accepts same-origin JSON requests, limits request size, validates input, bounds record counts, restricts static files to the shipped assets, and sends CSP, `nosniff`, no-referrer, and anti-framing headers. The default bind is loopback. There is no authentication, TLS termination, or CSRF token model for multi-user deployment; network exposure requires a trusted reverse proxy/security boundary.
