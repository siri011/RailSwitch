"""
Switch-routing engine mirroring compute_operational_paths from ground_truth_generator.py.
Provides connectivity queries, route finding, and switch configuration enumeration.
"""
import copy
from collections import deque
from itertools import product


def are_connected(topology: dict, src: str, dst: str) -> bool:
    """
    Check if two nodes are reachable under current switch states and track faults.
    
    Args:
        topology: Railway topology dict
        src: Source node ID
        dst: Destination node ID
        
    Returns:
        True if dst is reachable from src
    """
    result = compute_connectivity(topology)
    pair_key = f"{src}->{dst}"
    return result.get(pair_key, {}).get("reachable", False)


def find_route(topology: dict, src: str, dst: str) -> list[str] | None:
    """
    Find the track sequence from src to dst under current switch states.
    
    Args:
        topology: Railway topology dict
        src: Source node ID
        dst: Destination node ID
        
    Returns:
        List of track IDs forming the route, or None if unreachable
    """
    result = compute_connectivity(topology)
    pair_key = f"{src}->{dst}"
    info = result.get(pair_key, {})
    if info.get("reachable", False):
        return info.get("route_tracks", [])
    return None


def compute_connectivity(topology: dict) -> dict[str, dict]:
    """
    Mirror of compute_operational_paths from ground_truth_generator.py.
    
    Computes operational train reachability and shortest track paths between every
    ordered pair of nodes, strictly enforcing:
    - Switch states ('straight' vs 'diverted')
    - Faulty / disconnected track segments (is_faulty == True)
    - Grade-separated / non-turning crossings (compatible mode)
    - Native crossing through_pairs (native mode)
    
    Returns:
        Dict mapping "src->dst" to {"reachable": bool, "route_tracks": list[str]}
    """
    # Remove faulty tracks
    active_tracks = [t for t in topology.get("tracks", []) if not t.get("is_faulty", False)]
    switches = {s["id"]: s for s in topology.get("switches", [])}
    crossings = {c["id"]: c for c in topology.get("crossings", [])}

    # Build adjacency list (undirected)
    adj: dict[str, list[tuple[str, str]]] = {}
    for tr in active_tracks:
        u, v, tid = tr["from"], tr["to"], tr["id"]
        adj.setdefault(u, []).append((v, tid))
        adj.setdefault(v, []).append((u, tid))

    node_ids = [n["id"] for n in topology.get("nodes", [])]
    pair_results: dict[str, dict] = {}

    # BFS from each node to every other node
    for start in node_ids:
        for dest in node_ids:
            if start == dest:
                continue

            queue = deque([(start, None, [])])
            visited: set[tuple[str, str | None]] = set()
            found_path: list[str] | None = None

            while queue:
                curr, prev_track, path_tracks = queue.popleft()
                if curr == dest:
                    found_path = path_tracks
                    break

                state_key = (curr, prev_track)
                if state_key in visited:
                    continue
                visited.add(state_key)

                for nxt, tid in adj.get(curr, []):
                    # Never immediately reuse previous track
                    if tid == prev_track:
                        continue

                    # Enforce switch routing rules
                    if curr in switches:
                        sw = switches[curr]
                        active_out = (
                            sw["straight_track"]
                            if sw.get("state") == "straight"
                            else sw["diverted_track"]
                        )
                        inc_track = sw.get("incoming_track")
                        
                        # Arrived via incoming_track → may leave only via active track
                        if prev_track == inc_track:
                            if tid != active_out:
                                continue
                        # Arrived via any other track (including inactive branch) → may leave only via incoming
                        elif prev_track is not None:
                            if tid != inc_track:
                                continue
                        # Started at switch (no previous track) → any adjacent track allowed

                    # Enforce crossing rules
                    if curr in crossings:
                        cr = crossings[curr]
                        
                        # Native mode: through_pairs
                        through_pairs = cr.get("through_pairs")
                        if through_pairs and prev_track is not None:
                            # Find which pair prev_track belongs to, must exit via its partner
                            allowed = None
                            for pair in through_pairs:
                                if prev_track == pair[0]:
                                    allowed = pair[1]
                                    break
                                elif prev_track == pair[1]:
                                    allowed = pair[0]
                                    break
                            if allowed is not None and tid != allowed:
                                continue
                        
                        # Compatible mode: track_a/track_b (grade-separated)
                        t_a, t_b = cr.get("track_a"), cr.get("track_b")
                        if t_a and t_b and prev_track is not None:
                            # Arrived via one → must leave via the other
                            allowed = t_b if prev_track == t_a else (t_a if prev_track == t_b else None)
                            if allowed and tid != allowed:
                                continue

                    queue.append((nxt, tid, path_tracks + [tid]))

            pair_results[f"{start}->{dest}"] = {
                "reachable": found_path is not None,
                "route_tracks": found_path or [],
            }

    return pair_results


def with_switch_states(topology: dict, switch_states: dict[str, str]) -> dict:
    """
    Create a deep copy of topology with modified switch states.
    
    Args:
        topology: Original topology dict
        switch_states: Dict mapping switch_id to "straight" or "diverted"
        
    Returns:
        New topology dict with updated switch states
    """
    new_topo = copy.deepcopy(topology)
    for sw in new_topo.get("switches", []):
        if sw["id"] in switch_states:
            sw["state"] = switch_states[sw["id"]]
    return new_topo


def enumerate_switch_configs(topology: dict, limit: int | None = None) -> list[dict]:
    """
    Generate all switch state configurations up to a limit.
    
    Args:
        topology: Base topology dict
        limit: Maximum number of configurations to generate (None for all)
        
    Returns:
        List of topology dicts with different switch configurations
    """
    switches = topology.get("switches", [])
    if not switches:
        return [copy.deepcopy(topology)]
    
    switch_ids = [sw["id"] for sw in switches]
    n_switches = len(switch_ids)
    
    # All possible configurations: 2^n
    total_configs = 2 ** n_switches
    if limit is not None:
        total_configs = min(total_configs, limit)
    
    configs = []
    states = ["straight", "diverted"]
    
    for config_values in product(states, repeat=n_switches):
        if len(configs) >= total_configs:
            break
        
        switch_states = dict(zip(switch_ids, config_values))
        configs.append(with_switch_states(topology, switch_states))
    
    return configs
