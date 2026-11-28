"""Deterministic conflict-based search with conservative acknowledged move barriers.

Each edge consumes one logical barrier, regardless of metric length. Sources,
destinations and conflict zones stay exclusive throughout a barrier. SEARCH_LIMIT
never means infeasible and never contains executable partial routes.
"""
from collections import deque
from dataclasses import dataclass
import heapq
from itertools import count

from .graph import identifier


@dataclass(frozen=True)
class Plan:
    status: str
    routes: dict
    expanded: int = 0
    reason: str = ""


def _route(graph, start, goal, constraints, locked, blocked, max_steps, budget):
    forbidden = {}
    for tick, token in constraints:
        forbidden.setdefault(tick, set()).add(token)
    last_constraint = max(forbidden, default=-1)
    distances = {goal: 0}
    incoming = {n: [] for n in graph.nodes}
    for edge in graph.edges.values():
        if edge.id not in blocked:
            incoming[edge.target].append(edge.source)
    queue = deque([goal])
    while queue:
        node = queue.popleft()
        for previous in incoming[node]:
            if previous not in distances:
                distances[previous] = distances[node]+1
                queue.append(previous)
    serial = count()
    frontier = [(distances.get(start, max_steps+1), 0, next(serial), start)]
    parent = {(start, 0): None}
    while frontier:
        if budget[0] <= 0:
            return None
        budget[0] -= 1
        _, tick, _, node = heapq.heappop(frontier)
        if node == goal and all(not graph.move_resources(goal, None) & set(forbidden.get(t, ()))
                                for t in range(tick, last_constraint+1)):
            route, key = [], (node, tick)
            while parent[key] is not None:
                previous, edge_id = parent[key]
                route.append(edge_id)
                key = previous
            return tuple(reversed(route))
        if tick >= max_steps:
            continue
        options = (None,) if locked else (*graph.outgoing[node], None)
        for edge_id in options:
            if edge_id in blocked:
                continue
            following = node if edge_id is None else graph.edges[edge_id].target
            if (following not in distances or tick+1+distances[following] > max_steps
                    or graph.move_resources(node, edge_id) & forbidden.get(tick, set())):
                continue
            key = following, tick+1
            if key not in parent:
                parent[key] = ((node, tick), edge_id)
                heapq.heappush(frontier, (tick+1+distances[following], tick+1,
                                         next(serial), following))
    return None


def _conflict(graph, starts, routes):
    positions = dict(starts)
    for tick in range(max(map(len, routes.values()), default=0)+1):
        owners = {}
        for vehicle in sorted(starts):
            route = routes[vehicle]
            edge_id = route[tick] if tick < len(route) else None
            for token in sorted(graph.move_resources(positions[vehicle], edge_id)):
                if token in owners:
                    return tick, token, owners[token], vehicle
                owners[token] = vehicle
            if edge_id is not None:
                positions[vehicle] = graph.edges[edge_id].target
    return None



def _prioritized(graph, starts, goals, locked, blocked, max_steps, budget):
    routes = {}
    # Clear occupied junctions before routing more vehicles through them.
    vehicles = sorted(starts, key=lambda v: (-len(graph.outgoing[starts[v]]), v))
    for vehicle in vehicles:
        constraints = set()
        # Unplanned vehicles still physically occupy their start nodes.
        for other in set(starts)-set(routes)-{vehicle}:
            constraints.update((tick, token) for tick in range(max_steps+1)
                               for token in graph.move_resources(starts[other], None))
        for other, route in routes.items():
            node = starts[other]
            for tick in range(max_steps+1):
                edge_id = route[tick] if tick < len(route) else None
                constraints.update((tick, token) for token in graph.move_resources(node, edge_id))
                if edge_id is not None:
                    node = graph.edges[edge_id].target
        route = _route(graph, starts[vehicle], goals[vehicle], constraints,
                       vehicle in locked, blocked, max_steps, budget)
        if route is None:
            return None
        routes[vehicle] = route
    return routes


def plan(graph, starts, goals, *, locked=(), blocked_edges=(), max_steps=128, max_search=100000):
    if not isinstance(starts, dict) or not starts or set(starts) != set(goals):
        raise ValueError("starts and goals must map the same nonempty fleet")
    for vehicle in starts:
        identifier(vehicle)
    if (any(n not in graph.nodes for n in (*starts.values(), *goals.values()))
            or len(set(starts.values())) != len(starts)):
        raise ValueError("fleet starts must occupy distinct known nodes; goals must be known")
    if any(type(v) is not int or v < 1 for v in (max_steps, max_search)):
        raise ValueError("positive integer search bounds required")
    locked, blocked = frozenset(locked), frozenset(blocked_edges)
    occupied = set()
    for node in starts.values():
        tokens = graph.move_resources(node, None)
        if occupied & tokens:
            raise ValueError('fleet starts overlap an exclusive occupancy resource')
        occupied.update(tokens)
    if not locked <= starts.keys() or not blocked <= graph.edges.keys():
        raise ValueError("unknown locked vehicle or blocked edge")
    if len(set(goals.values())) != len(goals):
        return Plan("INFEASIBLE", {}, reason="exclusive final nodes must be distinct")
    if any((v in locked and starts[v] != goals[v]) or
           graph.distance(starts[v], goals[v], blocked) is None for v in starts):
        return Plan("UNREACHABLE", {}, reason="directed goal is unreachable or vehicle is locked")
    if len(starts) == len(graph.nodes) and starts != goals:
        return Plan("INFEASIBLE", {}, reason="exclusive move barriers require an empty destination")
    # Fast reservation planning handles ordinary throughput; CBS recovers priority failures.
    fast_budget = [max_search//3]
    routes = _prioritized(graph, starts, goals, locked, blocked, max_steps, fast_budget)
    fast_used = max_search//3-fast_budget[0]
    if routes is not None:
        return Plan("PASS", routes, fast_used)
    budget, serial = [max_search-fast_used], count()
    constraints = {v: frozenset() for v in sorted(starts)}
    routes = {v: _route(graph, starts[v], goals[v], (), v in locked, blocked, max_steps, budget)
              for v in sorted(starts)}
    if any(route is None for route in routes.values()):
        return Plan("SEARCH_LIMIT", {}, max_search-budget[0], "initial route exceeds search bounds")
    frontier = [(sum(map(len, routes.values())), next(serial), constraints, routes)]
    seen = {tuple(constraints.items())}
    while frontier and budget[0] > 0:
        _, _, constraints, routes = heapq.heappop(frontier)
        budget[0] -= 1
        conflict = _conflict(graph, starts, routes)
        if conflict is None:
            return Plan("PASS", routes, max_search-budget[0])
        tick, token, left, right = conflict
        for vehicle in (left, right):
            child = dict(constraints)
            child[vehicle] = child[vehicle] | {(tick, token)}
            key = tuple(child.items())
            if key in seen:
                continue
            seen.add(key)
            route = _route(graph, starts[vehicle], goals[vehicle], child[vehicle],
                           vehicle in locked, blocked, max_steps, budget)
            if route is not None:
                next_routes = dict(routes, **{vehicle: route})
                heapq.heappush(frontier, (sum(map(len, next_routes.values())), next(serial),
                                         child, next_routes))
    return Plan("SEARCH_LIMIT", {}, max_search-budget[0], "no solution within configured search bounds")
