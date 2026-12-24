# GRIS · Global Geographic Relationship Intelligence System

GRIS is a local-first workspace for recording geographic entities and the relationships between them. It combines a responsive browser dashboard, a small Python HTTP API, geospatial distance calculations, and a C++17 geospatial core. It is designed for analyst-maintained data: **relationships are user-entered records, not automatically verified geopolitical facts**.

![GRIS dashboard](docs/dashboard-preview.svg)

## What it does

- **Location registry:** maintain cities, countries, regions, sites, ports, and airports with validated coordinates, tags, and notes.
- **Relationship registry:** connect two locations with a typed, weighted, directed or undirected relationship and supporting notes.
- **Spatial overview:** plot location coordinates and recorded relationships on a schematic equirectangular world canvas.
- **Network analysis:** inspect connected components, degree, network density, isolated locations, relationship types, and shortest paths.
- **Geospatial analysis:** calculate great-circle distances using the haversine formula.
- **Import and export:** move a complete versioned JSON workspace between machines; imports are validated before replacement.
- **Local-first storage:** write data to an atomic JSON file on your machine. No account, external API, map tile service, or third-party runtime library is required.

## Requirements

- Python 3.11 or newer (standard library only)
- CMake 3.20+ and a C++17 compiler to build the optional geospatial CLI
- Node.js 20+ only for the JavaScript syntax check
- Docker / Docker Compose are optional

## Quick start

```bash
git clone https://github.com/ATULPANDEYIITR/GRIS_Global_Geographic_Relationship_Intelligence_System.git
cd GRIS_Global_Geographic_Relationship_Intelligence_System
python -m gris --host 127.0.0.1 --port 8765
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). The service binds to loopback by default and stores its workspace in `data/workspace.json`.

The equivalent convenience entry point is:

```bash
python main.py
```

To explore the UI, choose **Explore sample data**. The sample contains five well-known coordinate labels and **fictional, illustrative relationship records**; it is not a statement that those relationships exist. Loading the sample replaces the current workspace, and the UI asks before doing so.

## Usage

1. Add a location and enter its latitude and longitude in decimal degrees.
2. Add at least one more location to enable relationship creation.
3. Add a relationship, choose its type and strength, and mark it directed when direction matters.
4. Use the map and Insights view to inspect the network and geographic proximity.
5. Export a JSON backup before moving data or replacing the workspace.

Location deletion also removes relationships that reference that location. The interface asks before destructive actions.

## Configuration

Settings are read from process environment variables or command-line arguments. Command-line values take precedence.

| Variable | Default | Purpose |
|---|---|---|
| `GRIS_HOST` | `127.0.0.1` | HTTP bind address. Keep loopback for a single-user machine. |
| `GRIS_PORT` | `8765` | HTTP port, from 0 to 65535. |
| `GRIS_DATA_FILE` | `data/workspace.json` | Workspace JSON file path. |
| `GRIS_LOG_LEVEL` | `INFO` | Standard Python logging level. |

Copy `.env.example` as a reference; GRIS intentionally does not load `.env` automatically. Set variables in your shell or deployment environment. The app has no default credentials because it is a local single-user tool, not an authenticated multi-user service. Do not expose it to an untrusted network without placing it behind an authentication and TLS layer.

## API overview

All write requests use `Content-Type: application/json`. The server rejects request bodies larger than 1 MB. Full schema and examples are in [docs/API.md](docs/API.md).

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health status |
| `GET` | `/api/workspace` | Versioned workspace export |
| `GET` | `/api/locations` | List locations |
| `POST` | `/api/locations` | Create a location |
| `PUT` | `/api/locations/{id}` | Replace a location |
| `DELETE` | `/api/locations/{id}` | Delete location and attached relationships |
| `GET` | `/api/relationships` | List relationships |
| `POST` | `/api/relationships` | Create a relationship |
| `DELETE` | `/api/relationships/{id}` | Delete a relationship |
| `GET` | `/api/summary` | Summary metrics |
| `GET` | `/api/insights` | Network and proximity analysis |
| `GET` | `/api/path?from={id}&to={id}` | Shortest relationship path (BFS) |
| `GET` | `/api/distance?lat1=…&lon1=…&lat2=…&lon2=…` | Great-circle distance |
| `GET` | `/api/export` | Downloadable workspace JSON |
| `POST` | `/api/import` | Validate and replace workspace |
| `POST` | `/api/demo` | Load illustrative sample data |
| `POST` | `/api/reset` | Clear the workspace |

## C++17 geospatial CLI

Build and test the native distance implementation:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build --output-on-failure
```

Run a distance calculation (binary location may be `build/` or `build/Release/` on Windows):

```bash
./build/gris_geo_cli distance 28.6139 77.2090 51.5072 -0.1276
```

The CLI validates coordinate ranges and prints a great-circle distance in kilometres.

## Tests and quality checks

```bash
python -m unittest discover -s tests -v
python -m compileall -q gris tests
node --check static/app.js
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build --output-on-failure
```

The Python suite covers domain validation, persistence, rollback on invalid imports, API behavior, response security headers, and geospatial/network analysis. The C++ suite covers known distances, dateline behavior, and invalid coordinates. GitHub Actions runs the checks on pushes and pull requests.

## Docker

```bash
docker compose up --build
```

The Compose configuration publishes the application on `127.0.0.1:8765` and stores data in a named volume. This is a local deployment convenience, not a production multi-user security boundary. Set a reverse proxy with authentication and TLS before any network-facing deployment.

## Architecture

- `gris/models.py`: input validation and domain records.
- `gris/store.py`: thread-safe JSON store with atomic file replacement.
- `gris/analytics.py`: Haversine distance, graph traversal, connectivity metrics, and nearest pairs.
- `gris/api.py`: dependency-free HTTP API, static asset delivery, and security headers.
- `static/`: accessible responsive dashboard with no third-party runtime assets.
- `cpp/`: reusable C++17 geospatial library and native tests.
- `tests/`: standard-library Python unit and HTTP integration tests.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/API.md](docs/API.md), and [SECURITY.md](SECURITY.md).

## Troubleshooting

- **Port already in use:** start with `--port 8766` or set `GRIS_PORT`.
- **Workspace file cannot be loaded:** check that the JSON file is valid, has `schema_version: 1`, and is writable by the current user. Back up the file before manually changing it.
- **Cannot create a relationship:** both locations must exist, endpoints must be different, and strength must be an integer from 1 to 5.
- **Map has no markers:** check that locations have valid decimal-degree coordinates. The map is schematic and uses an equirectangular projection; it is intended for orientation, not navigation.
- **C++ build fails:** verify CMake 3.20+ and a compiler with C++17 support.
- **Browser cannot reach the API:** keep the browser on the same origin and check that the Python process is running on the configured host and port.

## Data and limitations

GRIS is an analyst workspace, not a geocoder, official GIS boundary database, intelligence feed, route planner, or source-verification product. Coordinates and relationships are entered by the operator. The map uses simplified illustrative continent silhouettes and does not provide authoritative borders or map measurements. There is no authentication, access control, encryption at rest, multi-user concurrency, or hosted service in this release. Use a protected deployment layer for shared or sensitive workloads.

## License

No license has been added or changed. All rights remain with their respective owners unless a license is supplied separately.
