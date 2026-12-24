"""Geospatial and graph analytics used by the API."""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from math import asin, cos, radians, sin, sqrt
from typing import Any

EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in kilometres using the haversine formula."""
    phi1, phi2 = radians(lat1), radians(lat2)
    d_phi = radians(lat2 - lat1)
    d_lambda = radians(lon2 - lon1)
    a = sin(d_phi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(min(1.0, sqrt(max(0.0, a))))


def _adjacency(locations: list[dict[str, Any]], relationships: list[dict[str, Any]], *, respect_direction: bool = True) -> dict[str, set[str]]:
    graph = {location["id"]: set() for location in locations}
    for relation in relationships:
        source, target = relation["source_id"], relation["target_id"]
        if source in graph and target in graph:
            graph[source].add(target)
            if not respect_direction or not relation.get("directed", False):
                graph[target].add(source)
    return graph


def shortest_path(locations: list[dict[str, Any]], relationships: list[dict[str, Any]], source_id: str, target_id: str) -> list[str] | None:
    graph = _adjacency(locations, relationships)
    if source_id not in graph or target_id not in graph:
        return None
    queue = deque([source_id])
    parents: dict[str, str | None] = {source_id: None}
    while queue:
        node = queue.popleft()
        if node == target_id:
            path: list[str] = []
            while node is not None:
                path.append(node)
                node = parents[node]  # type: ignore[assignment]
            return list(reversed(path))
        for neighbour in graph[node]:
            if neighbour not in parents:
                parents[neighbour] = node
                queue.append(neighbour)
    return None


def insights(locations: list[dict[str, Any]], relationships: list[dict[str, Any]]) -> dict[str, Any]:
    # Connectivity and degree are weak/undirected summaries; path search remains directional.
    graph = _adjacency(locations, relationships, respect_direction=False)
    degree = {node: len(neighbours) for node, neighbours in graph.items()}
    ids = {location["id"]: location["name"] for location in locations}
    location_by_id = {location["id"]: location for location in locations}
    kinds = Counter(location["kind"] for location in locations)
    relationship_kinds = Counter(relation["kind"] for relation in relationships)

    visited: set[str] = set()
    components = 0
    for node in graph:
        if node in visited:
            continue
        components += 1
        queue = deque([node])
        visited.add(node)
        while queue:
            current = queue.popleft()
            for neighbour in graph[current]:
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append(neighbour)

    count = len(locations)
    possible = count * (count - 1) / 2
    top_connected = sorted(
        ({"id": node, "name": ids[node], "degree": score} for node, score in degree.items()),
        key=lambda item: (-item["degree"], item["name"].casefold()),
    )[:5]
    isolated = sorted((ids[node] for node, score in degree.items() if score == 0), key=str.casefold)

    nearest_pairs: list[dict[str, Any]] = []
    # Limit quadratic work for large workspaces; examine deterministic first 500 points.
    candidates = sorted(locations, key=lambda item: item["name"].casefold())[:500]
    for index, left in enumerate(candidates):
        for right in candidates[index + 1:]:
            distance = haversine_km(left["latitude"], left["longitude"], right["latitude"], right["longitude"])
            nearest_pairs.append({"source_id": left["id"], "target_id": right["id"], "source": left["name"], "target": right["name"], "distance_km": round(distance, 1)})
    nearest_pairs.sort(key=lambda item: (item["distance_km"], item["source"], item["target"]))

    return {
        "location_count": count,
        "relationship_count": len(relationships),
        "location_kinds": dict(sorted(kinds.items())),
        "relationship_kinds": dict(sorted(relationship_kinds.items())),
        "network_density": round(len(relationships) / possible, 4) if possible else 0,
        "connected_components": components,
        "average_degree": round(sum(degree.values()) / count, 2) if count else 0,
        "top_connected": top_connected,
        "isolated_locations": isolated,
        "nearest_pairs": nearest_pairs[:5],
        "nearest_pairs_note": "Nearest pairs are calculated from at most 500 locations, ordered by name." if count > 500 else None,
    }
