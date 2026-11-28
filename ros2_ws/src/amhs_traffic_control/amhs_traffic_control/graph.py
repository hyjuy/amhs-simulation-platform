"""Validated directed topology and exclusive swept resources; no ROS dependency."""
from collections import deque
from dataclasses import dataclass
import math
from types import MappingProxyType


def identifier(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("identifiers must be nonempty strings")
    return value


def number(value, name, *, positive=False):
    if (type(value) not in (int, float) or not math.isfinite(value)
            or value < 0 or (positive and value == 0)):
        raise ValueError(name + " must be finite and " + ("positive" if positive else "nonnegative"))
    return value


@dataclass(frozen=True)
class Edge:
    id: str
    source: str
    target: str
    length_m: float
    resources: frozenset


def _on_segment(point, a, b):
    cross = (point[0]-a[0])*(b[1]-a[1]) - (point[1]-a[1])*(b[0]-a[0])
    return (abs(cross) < 1e-9 and
            min(a[0], b[0])-1e-9 <= point[0] <= max(a[0], b[0])+1e-9 and
            min(a[1], b[1])-1e-9 <= point[1] <= max(a[1], b[1])+1e-9)


def _intersect(a, b, c, d):
    def cross(p, q, r):
        return (q[0]-p[0])*(r[1]-p[1]) - (q[1]-p[1])*(r[0]-p[0])
    return (any((_on_segment(c, a, b), _on_segment(d, a, b),
                 _on_segment(a, c, d), _on_segment(b, c, d))) or
            (cross(a, b, c)*cross(a, b, d) < 0 and cross(c, d, a)*cross(c, d, b) < 0))


class Graph:
    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict) or not isinstance(data.get("nodes"), list) or not data["nodes"]:
            raise ValueError("nodes must be a nonempty list")
        if not isinstance(data.get("segments"), list):
            raise ValueError("segments must be a list")
        nodes, points = set(), {}
        for node in data["nodes"]:
            if not isinstance(node, dict):
                raise ValueError("each node must be an object")
            name = identifier(node.get("id"))
            if name in nodes:
                raise ValueError("duplicate node: " + name)
            if type(node.get("capacity", 1)) is not int or node.get("capacity", 1) != 1:
                raise ValueError("only exclusive node capacity=1 is supported")
            nodes.add(name)
            if "x" in node or "y" in node:
                xy = node.get("x"), node.get("y")
                if any(type(v) not in (int, float) or not math.isfinite(v) for v in xy):
                    raise ValueError("coordinates must be two finite numbers")
                points[name] = xy
        if points and len(points) != len(nodes):
            raise ValueError("supply coordinates for every node or none")
        if len(set(points.values())) != len(points):
            raise ValueError("coincident coordinates must be represented by one exclusive node")
        resources = set()
        if not isinstance(data.get("resources", []), list):
            raise ValueError("resources must be a list")
        for resource in data.get("resources", []):
            if not isinstance(resource, dict):
                raise ValueError("resource must be an object")
            name = identifier(resource.get("id"))
            if name in resources or type(resource.get("capacity", 1)) is not int or resource.get("capacity", 1) != 1:
                raise ValueError("resources must be distinct with capacity=1")
            resources.add(name)
        occupancy = {}
        for node in data['nodes']:
            declared = node.get('resources', [])
            if not isinstance(declared, list) or any(not isinstance(r, str) or r not in resources for r in declared):
                raise ValueError('node resources must refer to declared resources')
            occupancy[node['id']] = frozenset({('node', node['id'])} |
                                              {('zone', r) for r in declared})
        edges, swept = {}, {}
        for item in data["segments"]:
            if not isinstance(item, dict):
                raise ValueError("segment must be an object")
            name = identifier(item.get("id"))
            source, target = identifier(item.get("from")), identifier(item.get("to"))
            if name in edges or source not in nodes or target not in nodes or source == target:
                raise ValueError("duplicate segment, undefined endpoint or self-loop")
            if type(item.get("capacity", 1)) is not int or item.get("capacity", 1) != 1:
                raise ValueError("only exclusive segment capacity=1 is supported")
            length = number(item.get("length_m", 1), "length_m", positive=True)
            declared = item.get("resources", [])
            if not isinstance(declared, list) or any(not isinstance(r, str) or r not in resources for r in declared):
                raise ValueError("segment resources must refer to declared resources")
            # Hold source AND destination until every command in this barrier is acknowledged.
            tokens = {("node", source), ("node", target), ("lane", *sorted((source, target)))}
            tokens.update(("zone", r) for r in declared)
            tokens.update(occupancy[source] | occupancy[target])
            if points:
                if points[source] == points[target]:
                    raise ValueError("zero-length geometric segment")
                tokens.update(("node", n) for n, p in points.items()
                              if _on_segment(p, points[source], points[target]))
            edges[name] = (source, target, length)
            swept[name] = tokens
        if points:
            # ponytail: quadratic geometry import; spatial indexing only if measured import cost warrants it.
            names = sorted(edges)
            for i, left in enumerate(names):
                a, b, _ = edges[left]
                for right in names[i+1:]:
                    c, d, _ = edges[right]
                    if {a, b} & {c, d}:
                        continue
                    if _intersect(points[a], points[b], points[c], points[d]):
                        token = ("crossing", left, right)
                        swept[left].add(token)
                        swept[right].add(token)
        graph = cls()
        graph.nodes = frozenset(nodes)
        graph.occupancy = MappingProxyType(occupancy)
        graph.points = MappingProxyType(points)
        graph.edges = MappingProxyType({name: Edge(name, *values, frozenset(swept[name]))
                                        for name, values in sorted(edges.items())})
        graph.outgoing = MappingProxyType({n: tuple(e.id for e in graph.edges.values() if e.source == n)
                                           for n in sorted(nodes)})
        graph.layout_id = identifier(data.get("layout_id", "anonymous"))
        return graph

    def move_resources(self, source, edge_id):
        if source not in self.nodes:
            raise ValueError("unknown node")
        if edge_id is None:
            return self.occupancy[source]
        if edge_id not in self.edges or self.edges[edge_id].source != source:
            raise ValueError("segment must leave the current node")
        return self.edges[edge_id].resources

    def distance(self, source, target, blocked_edges=()):
        if source not in self.nodes or target not in self.nodes:
            raise ValueError("unknown node")
        queue, seen = deque([(source, 0)]), {source}
        while queue:
            node, distance = queue.popleft()
            if node == target:
                return distance
            for name in self.outgoing[node]:
                following = self.edges[name].target
                if name not in blocked_edges and following not in seen:
                    seen.add(following)
                    queue.append((following, distance+1))
        return None
