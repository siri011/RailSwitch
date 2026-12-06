"""
Topology validation ensuring structural integrity and consistency.
"""


def validate_topology(topology: dict, allow_disconnected: bool = False) -> list[str]:
    """
    Validate a railway topology structure.
    
    Checks:
    - Unique node and track IDs
    - Tracks reference existing nodes
    - No self-loops or duplicate parallel tracks
    - Switch nodes and switches list match one-to-one
    - Each switch has exactly 3 distinct incident tracks and valid state
    - Crossing nodes match crossings entries (compatible or native mode)
    - No orphan nodes unless allow_disconnected
    
    Args:
        topology: Topology dict to validate
        allow_disconnected: If True, allow nodes with no incident tracks
        
    Returns:
        List of error messages (empty list if valid)
    """
    errors = []
    
    nodes = topology.get("nodes", [])
    tracks = topology.get("tracks", [])
    switches = topology.get("switches", [])
    crossings = topology.get("crossings", [])
    
    # Check unique node IDs
    node_ids = [n["id"] for n in nodes]
    if len(node_ids) != len(set(node_ids)):
        duplicates = [nid for nid in node_ids if node_ids.count(nid) > 1]
        errors.append(f"Duplicate node IDs: {set(duplicates)}")
    
    node_id_set = set(node_ids)
    node_types = {n["id"]: n.get("type", "junction") for n in nodes}
    
    # Check unique track IDs
    track_ids = [t["id"] for t in tracks]
    if len(track_ids) != len(set(track_ids)):
        duplicates = [tid for tid in track_ids if track_ids.count(tid) > 1]
        errors.append(f"Duplicate track IDs: {set(duplicates)}")
    
    track_id_set = set(track_ids)
    
    # Check tracks reference existing nodes
    for track in tracks:
        tid = track.get("id", "?")
        from_node = track.get("from")
        to_node = track.get("to")
        
        if from_node not in node_id_set:
            errors.append(f"Track {tid} references non-existent from node: {from_node}")
        if to_node not in node_id_set:
            errors.append(f"Track {tid} references non-existent to node: {to_node}")
        
        # Check no self-loops
        if from_node == to_node:
            errors.append(f"Track {tid} is a self-loop: {from_node} -> {to_node}")
    
    # Check for duplicate parallel tracks (same endpoints, any direction)
    track_endpoints = []
    for track in tracks:
        from_node = track.get("from")
        to_node = track.get("to")
        # Normalize to unordered pair
        endpoints = tuple(sorted([from_node, to_node]))
        track_endpoints.append((track["id"], endpoints))
    
    endpoint_groups = {}
    for tid, endpoints in track_endpoints:
        endpoint_groups.setdefault(endpoints, []).append(tid)
    
    for endpoints, tids in endpoint_groups.items():
        if len(tids) > 1:
            errors.append(f"Duplicate parallel tracks between {endpoints}: {tids}")
    
    # Build incident track map
    incident_tracks: dict[str, list[str]] = {nid: [] for nid in node_ids}
    for track in tracks:
        from_node = track.get("from")
        to_node = track.get("to")
        tid = track.get("id")
        if from_node in incident_tracks:
            incident_tracks[from_node].append(tid)
        if to_node in incident_tracks:
            incident_tracks[to_node].append(tid)
    
    # Check switch nodes and switches list match one-to-one
    switch_node_ids = [nid for nid, ntype in node_types.items() if ntype == "switch"]
    switch_ids = [s["id"] for s in switches]
    
    if set(switch_node_ids) != set(switch_ids):
        missing_in_switches = set(switch_node_ids) - set(switch_ids)
        missing_in_nodes = set(switch_ids) - set(switch_node_ids)
        if missing_in_switches:
            errors.append(f"Switch nodes without switch entries: {missing_in_switches}")
        if missing_in_nodes:
            errors.append(f"Switch entries without switch nodes: {missing_in_nodes}")
    
    # Check each switch has exactly 3 distinct incident tracks and valid state
    for sw in switches:
        sw_id = sw["id"]
        state = sw.get("state")
        incoming = sw.get("incoming_track")
        straight = sw.get("straight_track")
        diverted = sw.get("diverted_track")
        
        # Valid state
        if state not in ["straight", "diverted"]:
            errors.append(f"Switch {sw_id} has invalid state: {state}")
        
        # Check all three tracks are defined
        if not incoming or not straight or not diverted:
            errors.append(f"Switch {sw_id} missing track definitions: incoming={incoming}, straight={straight}, diverted={diverted}")
            continue
        
        # Check all three tracks exist
        for track_field, track_id in [("incoming_track", incoming), ("straight_track", straight), ("diverted_track", diverted)]:
            if track_id not in track_id_set:
                errors.append(f"Switch {sw_id} {track_field} references non-existent track: {track_id}")
        
        # Check all three tracks are distinct
        switch_tracks = [incoming, straight, diverted]
        if len(set(switch_tracks)) != 3:
            errors.append(f"Switch {sw_id} tracks are not distinct: incoming={incoming}, straight={straight}, diverted={diverted}")
        
        # Check exactly 3 incident tracks at switch node
        if sw_id in incident_tracks:
            inc_count = len(incident_tracks[sw_id])
            if inc_count != 3:
                errors.append(f"Switch {sw_id} has {inc_count} incident tracks, expected 3: {incident_tracks[sw_id]}")
            
            # Check the three switch tracks match incident tracks
            if set(switch_tracks) != set(incident_tracks[sw_id]):
                errors.append(f"Switch {sw_id} declared tracks {switch_tracks} don't match incident tracks {incident_tracks[sw_id]}")
    
    # Check crossing nodes match crossings entries
    crossing_node_ids = [nid for nid, ntype in node_types.items() if ntype == "crossing"]
    crossing_ids = [c["id"] for c in crossings]
    
    # Every crossing node should have a crossing entry (but not necessarily vice versa in edge cases)
    for cr_node_id in crossing_node_ids:
        if cr_node_id not in crossing_ids:
            errors.append(f"Crossing node {cr_node_id} has no crossing entry")
    
    # Validate each crossing entry
    for cr in crossings:
        cr_id = cr["id"]
        
        # Must be a crossing node
        if cr_id not in crossing_node_ids:
            # Check if it exists as a node at all
            if cr_id in node_id_set:
                errors.append(f"Crossing entry {cr_id} exists as node but node type is not 'crossing': {node_types.get(cr_id)}")
            else:
                errors.append(f"Crossing entry {cr_id} references non-existent node")
            continue
        
        inc_count = len(incident_tracks.get(cr_id, []))
        through_pairs = cr.get("through_pairs")
        track_a = cr.get("track_a")
        track_b = cr.get("track_b")
        
        # Determine mode: native (through_pairs) or compatible (track_a/track_b)
        if through_pairs is not None:
            # Native mode: degree 4 with through_pairs
            if inc_count != 4:
                errors.append(f"Native crossing {cr_id} has {inc_count} incident tracks, expected 4")
            
            # Validate through_pairs structure
            if not isinstance(through_pairs, list) or len(through_pairs) != 2:
                errors.append(f"Native crossing {cr_id} through_pairs must be list of 2 pairs: {through_pairs}")
            else:
                all_pair_tracks = []
                for i, pair in enumerate(through_pairs):
                    if not isinstance(pair, list) or len(pair) != 2:
                        errors.append(f"Native crossing {cr_id} through_pairs[{i}] must be 2-element list: {pair}")
                    else:
                        all_pair_tracks.extend(pair)
                        # Check tracks exist
                        for tid in pair:
                            if tid not in track_id_set:
                                errors.append(f"Native crossing {cr_id} through_pairs references non-existent track: {tid}")
                
                # Check through_pairs covers all 4 incident tracks
                if len(all_pair_tracks) == 4:
                    if set(all_pair_tracks) != set(incident_tracks.get(cr_id, [])):
                        errors.append(f"Native crossing {cr_id} through_pairs {all_pair_tracks} don't match incident tracks {incident_tracks.get(cr_id, [])}")
            
            # In native mode, track_a/track_b should be omitted
            if track_a or track_b:
                errors.append(f"Native crossing {cr_id} should not have track_a/track_b fields")
        
        elif track_a or track_b:
            # Compatible mode: degree 2 with track_a and track_b
            if inc_count != 2:
                errors.append(f"Compatible crossing {cr_id} has {inc_count} incident tracks, expected 2")
            
            # Both track_a and track_b must be set
            if not track_a or not track_b:
                errors.append(f"Compatible crossing {cr_id} must have both track_a and track_b: track_a={track_a}, track_b={track_b}")
            else:
                # Check tracks exist
                if track_a not in track_id_set:
                    errors.append(f"Compatible crossing {cr_id} track_a references non-existent track: {track_a}")
                if track_b not in track_id_set:
                    errors.append(f"Compatible crossing {cr_id} track_b references non-existent track: {track_b}")
                
                # Check they match incident tracks
                if set([track_a, track_b]) != set(incident_tracks.get(cr_id, [])):
                    errors.append(f"Compatible crossing {cr_id} track_a/track_b {[track_a, track_b]} don't match incident tracks {incident_tracks.get(cr_id, [])}")
        else:
            # Crossing entry with no routing information - allow as placeholder
            pass
    
    # Check no orphan nodes unless allow_disconnected
    if not allow_disconnected:
        for nid in node_ids:
            if len(incident_tracks.get(nid, [])) == 0:
                errors.append(f"Orphan node with no incident tracks: {nid}")
    
    return errors
