# GRIS delivery plan

## Definition of done

- [x] Preserve the initial repository state before implementation.
- [x] Define a clear domain model for geographic locations and typed relationships.
- [x] Validate required text, coordinates, tags, relationship endpoints, direction, and strength.
- [x] Persist workspace data safely and support validated import/export.
- [x] Provide a usable responsive dashboard for locations, relationships, map view, and insights.
- [x] Implement great-circle distance and relationship-network analysis.
- [x] Keep runtime dependencies at zero for the Python application and browser UI.
- [x] Add unit and HTTP integration tests plus a native C++ test suite.
- [x] Add CI, container configuration, secure defaults, and operating documentation.
- [ ] Verify a fresh clone and all checks on GitHub Actions after push.
- [ ] Add a release tag after successful remote verification.

## Prioritized milestones

1. **M1 — Domain foundation:** schema, validation, persistence, safe update/delete behavior.
2. **M2 — Intelligence core:** Haversine distance, path search, network metrics, proximity pairs.
3. **M3 — Analyst workspace:** responsive UI, map visualization, CRUD, filtering, import/export.
4. **M4 — Engineering quality:** automated tests, CI, dependency update policy, security headers.
5. **M5 — Operations:** Docker image/Compose, runbook, README, change log, progress log.
6. **M6 — Release verification:** fresh checkout, remote CI result, version tag.

## Scope decisions

- Treat GRIS as an operator-maintained geographic relationship workspace because the initial repository contains only generic Python/C++ entry points and no domain data contract.
- Do not infer real-world political, commercial, security, or diplomatic relationships. Users create and annotate those records.
- Keep the first release local-first and dependency-free; do not introduce paid APIs, new external services, a license, or public deployment.
- Use a simplified schematic map to avoid silently relying on external basemap services or implying authoritative boundaries.
