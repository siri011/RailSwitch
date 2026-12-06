"""
Curated and procedural railway topology layout builders.
Covers diverse patterns: cascades, fan-outs, yards, crossings, faults, disconnected components.
"""
import random
from typing import Literal


# ============================================================================
# Curated Layouts: 2-Switch Configurations
# ============================================================================

def layout_2sw_simple_diverge() -> dict:
    """2 switches in series: S1 -> SW1 -> SW2 -> S2, with branches to D1 and D2."""
    return {
        "topology_id": "layout_2sw_simple_diverge",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "S2", "type": "station"},
            {"id": "D1", "type": "endpoint"},
            {"id": "D2", "type": "endpoint"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "SW2"},
            {"id": "T3", "from": "SW1", "to": "D1"},
            {"id": "T4", "from": "SW2", "to": "S2"},
            {"id": "T5", "from": "SW2", "to": "D2"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T2", "straight_track": "T4", "diverted_track": "T5"},
        ],
        "crossings": []
    }


def layout_2sw_parallel_branches() -> dict:
    """2 switches diverging from same station to different endpoints."""
    return {
        "topology_id": "layout_2sw_parallel_branches",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "D1", "type": "endpoint"},
            {"id": "D2", "type": "endpoint"},
            {"id": "D3", "type": "endpoint"},
            {"id": "D4", "type": "endpoint"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "S1", "to": "SW2"},
            {"id": "T3", "from": "SW1", "to": "D1"},
            {"id": "T4", "from": "SW1", "to": "D2"},
            {"id": "T5", "from": "SW2", "to": "D3"},
            {"id": "T6", "from": "SW2", "to": "D4"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T3", "diverted_track": "T4"},
            {"id": "SW2", "state": "straight", "incoming_track": "T2", "straight_track": "T5", "diverted_track": "T6"},
        ],
        "crossings": []
    }


def layout_2sw_converge_merge() -> dict:
    """2 switches merging: S1 -> SW1 \\  / SW2 -> S2, alternative routes."""
    return {
        "topology_id": "layout_2sw_converge_merge",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "S2", "type": "station"},
            {"id": "D1", "type": "endpoint"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "SW2"},
            {"id": "T3", "from": "SW1", "to": "D1"},
            {"id": "T4", "from": "S1", "to": "SW2"},
            {"id": "T5", "from": "SW2", "to": "S2"},
        ],
        "switches": [
            # SW1 is diverging switch
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            # SW2 is merging switch (incoming from S2 side)
            {"id": "SW2", "state": "straight", "incoming_track": "T5", "straight_track": "T2", "diverted_track": "T4"},
        ],
        "crossings": []
    }


# ============================================================================
# Curated Layouts: 3-Switch Configurations
# ============================================================================

def layout_3sw_cascade() -> dict:
    """3 switches in linear cascade."""
    return {
        "topology_id": "layout_3sw_cascade",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "SW3", "type": "switch"},
            {"id": "S2", "type": "station"},
            {"id": "D1", "type": "endpoint"},
            {"id": "D2", "type": "endpoint"},
            {"id": "D3", "type": "endpoint"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "SW2"},
            {"id": "T3", "from": "SW1", "to": "D1"},
            {"id": "T4", "from": "SW2", "to": "SW3"},
            {"id": "T5", "from": "SW2", "to": "D2"},
            {"id": "T6", "from": "SW3", "to": "S2"},
            {"id": "T7", "from": "SW3", "to": "D3"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T2", "straight_track": "T4", "diverted_track": "T5"},
            {"id": "SW3", "state": "straight", "incoming_track": "T4", "straight_track": "T6", "diverted_track": "T7"},
        ],
        "crossings": []
    }


def layout_3sw_fanout() -> dict:
    """3 switches in fan-out: 1 feeds 2 others."""
    return {
        "topology_id": "layout_3sw_fanout",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "SW3", "type": "switch"},
            {"id": "D1", "type": "endpoint"},
            {"id": "D2", "type": "endpoint"},
            {"id": "D3", "type": "endpoint"},
            {"id": "D4", "type": "endpoint"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "SW2"},
            {"id": "T3", "from": "SW1", "to": "SW3"},
            {"id": "T4", "from": "SW2", "to": "D1"},
            {"id": "T5", "from": "SW2", "to": "D2"},
            {"id": "T6", "from": "SW3", "to": "D3"},
            {"id": "T7", "from": "SW3", "to": "D4"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T2", "straight_track": "T4", "diverted_track": "T5"},
            {"id": "SW3", "state": "straight", "incoming_track": "T3", "straight_track": "T6", "diverted_track": "T7"},
        ],
        "crossings": []
    }


def layout_3sw_alternate_route() -> dict:
    """3 switches creating alternative routes between S1 and S2."""
    return {
        "topology_id": "layout_3sw_alternate_route",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "SW3", "type": "switch"},
            {"id": "S2", "type": "station"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "SW3"},  # direct route
            {"id": "T3", "from": "SW1", "to": "SW2"},  # alternative route
            {"id": "T4", "from": "SW2", "to": "SW3"},  # alternative route continuation
            {"id": "T5", "from": "SW3", "to": "S2"},
            {"id": "T6", "from": "SW2", "to": "S2"},  # direct from SW2
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T3", "straight_track": "T4", "diverted_track": "T6"},
            {"id": "SW3", "state": "straight", "incoming_track": "T5", "straight_track": "T2", "diverted_track": "T4"},
        ],
        "crossings": []
    }


# ============================================================================
# Curated Layouts: 4-8 Switches (Yards, Ladders)
# ============================================================================

def layout_4sw_yard_ladder() -> dict:
    """4-switch yard ladder with parallel tracks."""
    return {
        "topology_id": "layout_4sw_yard_ladder",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "SW3", "type": "switch"},
            {"id": "SW4", "type": "switch"},
            {"id": "D1", "type": "endpoint"},
            {"id": "D2", "type": "endpoint"},
            {"id": "D3", "type": "endpoint"},
            {"id": "S2", "type": "station"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "SW2"},
            {"id": "T3", "from": "SW1", "to": "D1"},
            {"id": "T4", "from": "SW2", "to": "SW3"},
            {"id": "T5", "from": "SW2", "to": "D2"},
            {"id": "T6", "from": "SW3", "to": "SW4"},
            {"id": "T7", "from": "SW3", "to": "D3"},
            {"id": "T8", "from": "SW4", "to": "S2"},
            {"id": "T9", "from": "SW4", "to": "D3"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T2", "straight_track": "T4", "diverted_track": "T5"},
            {"id": "SW3", "state": "straight", "incoming_track": "T4", "straight_track": "T6", "diverted_track": "T7"},
            {"id": "SW4", "state": "straight", "incoming_track": "T6", "straight_track": "T8", "diverted_track": "T9"},
        ],
        "crossings": []
    }


def layout_6sw_double_ladder() -> dict:
    """6-switch complex yard with double ladder pattern."""
    return {
        "topology_id": "layout_6sw_double_ladder",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "SW3", "type": "switch"},
            {"id": "SW4", "type": "switch"},
            {"id": "SW5", "type": "switch"},
            {"id": "SW6", "type": "switch"},
            {"id": "D1", "type": "endpoint"},
            {"id": "D2", "type": "endpoint"},
            {"id": "D3", "type": "endpoint"},
            {"id": "D4", "type": "endpoint"},
            {"id": "S2", "type": "station"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "SW2"},
            {"id": "T3", "from": "SW1", "to": "SW4"},
            {"id": "T4", "from": "SW2", "to": "SW3"},
            {"id": "T5", "from": "SW2", "to": "D1"},
            {"id": "T6", "from": "SW3", "to": "S2"},
            {"id": "T7", "from": "SW3", "to": "D2"},
            {"id": "T8", "from": "SW4", "to": "SW5"},
            {"id": "T9", "from": "SW4", "to": "D3"},
            {"id": "T10", "from": "SW5", "to": "SW6"},
            {"id": "T11", "from": "SW5", "to": "D4"},
            {"id": "T12", "from": "SW6", "to": "S2"},
            {"id": "T13", "from": "SW6", "to": "D4"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T2", "straight_track": "T4", "diverted_track": "T5"},
            {"id": "SW3", "state": "straight", "incoming_track": "T4", "straight_track": "T6", "diverted_track": "T7"},
            {"id": "SW4", "state": "straight", "incoming_track": "T3", "straight_track": "T8", "diverted_track": "T9"},
            {"id": "SW5", "state": "straight", "incoming_track": "T8", "straight_track": "T10", "diverted_track": "T11"},
            {"id": "SW6", "state": "straight", "incoming_track": "T10", "straight_track": "T12", "diverted_track": "T13"},
        ],
        "crossings": []
    }


def layout_8sw_series_cascade() -> dict:
    """8 switches in series cascade."""
    nodes = [{"id": "S1", "type": "station"}]
    for i in range(1, 9):
        nodes.append({"id": f"SW{i}", "type": "switch"})
    nodes.append({"id": "S2", "type": "station"})
    for i in range(1, 9):
        nodes.append({"id": f"D{i}", "type": "endpoint"})
    
    tracks = [{"id": "T1", "from": "S1", "to": "SW1"}]
    track_id = 2
    for i in range(1, 8):
        # Straight track to next switch
        tracks.append({"id": f"T{track_id}", "from": f"SW{i}", "to": f"SW{i+1}"})
        track_id += 1
        # Diverted track to endpoint
        tracks.append({"id": f"T{track_id}", "from": f"SW{i}", "to": f"D{i}"})
        track_id += 1
    # Final switch tracks
    tracks.append({"id": f"T{track_id}", "from": "SW8", "to": "S2"})
    final_straight = f"T{track_id}"
    track_id += 1
    tracks.append({"id": f"T{track_id}", "from": "SW8", "to": "D8"})
    final_diverted = f"T{track_id}"
    
    switches = []
    switches.append({
        "id": "SW1",
        "state": "straight",
        "incoming_track": "T1",
        "straight_track": "T2",
        "diverted_track": "T3"
    })
    for i in range(2, 8):
        incoming_id = 2 + (i-2) * 2  # T2, T4, T6, T8, T10, T12
        straight_id = incoming_id + 2
        diverted_id = incoming_id + 3
        switches.append({
            "id": f"SW{i}",
            "state": "straight",
            "incoming_track": f"T{incoming_id}",
            "straight_track": f"T{straight_id}",
            "diverted_track": f"T{diverted_id}"
        })
    switches.append({
        "id": "SW8",
        "state": "straight",
        "incoming_track": "T14",
        "straight_track": final_straight,
        "diverted_track": final_diverted
    })
    
    return {
        "topology_id": "layout_8sw_series_cascade",
        "nodes": nodes,
        "tracks": tracks,
        "switches": switches,
        "crossings": []
    }


# ============================================================================
# Multi-Route Layouts (Reachability Depends on Switch States)
# ============================================================================

def layout_crossover_ladder() -> dict:
    """Crossover ladder where S1->S2 reachability depends on switch configuration."""
    return {
        "topology_id": "layout_crossover_ladder",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "S2", "type": "station"},
            {"id": "D1", "type": "endpoint"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "SW2"},
            {"id": "T3", "from": "SW1", "to": "D1"},
            {"id": "T4", "from": "SW2", "to": "S2"},
            {"id": "T5", "from": "SW2", "to": "D1"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T2", "straight_track": "T4", "diverted_track": "T5"},
        ],
        "crossings": []
    }


def layout_diverge_merge_cycle() -> dict:
    """Diverge and merge creating multiple paths between stations."""
    return {
        "topology_id": "layout_diverge_merge_cycle",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "SW3", "type": "switch"},
            {"id": "S2", "type": "station"},
            {"id": "D1", "type": "endpoint"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "SW2"},
            {"id": "T3", "from": "SW1", "to": "SW3"},
            {"id": "T4", "from": "SW2", "to": "S2"},
            {"id": "T5", "from": "SW3", "to": "S2"},
            {"id": "T6", "from": "SW2", "to": "D1"},
            {"id": "T7", "from": "SW3", "to": "D1"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T2", "straight_track": "T4", "diverted_track": "T6"},
            {"id": "SW3", "state": "straight", "incoming_track": "T3", "straight_track": "T5", "diverted_track": "T7"},
        ],
        "crossings": []
    }


# ============================================================================
# Crossing Layouts (Compatible Mode)
# ============================================================================

def layout_crossing_compatible_simple() -> dict:
    """Simple grade-separated crossing (compatible mode)."""
    return {
        "topology_id": "layout_crossing_compatible_simple",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "S2", "type": "station"},
            {"id": "S3", "type": "station"},
            {"id": "S4", "type": "station"},
            {"id": "CR1A", "type": "crossing"},
            {"id": "CR1B", "type": "crossing"},
            {"id": "SW1", "type": "switch"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "CR1A"},
            {"id": "T2", "from": "CR1A", "to": "S2"},
            {"id": "T3", "from": "S3", "to": "CR1B"},
            {"id": "T4", "from": "CR1B", "to": "S4"},
            {"id": "T5", "from": "S1", "to": "SW1"},
            {"id": "T6", "from": "SW1", "to": "S2"},
            {"id": "T7", "from": "SW1", "to": "S3"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T5", "straight_track": "T6", "diverted_track": "T7"},
        ],
        "crossings": [
            {"id": "CR1A", "track_a": "T1", "track_b": "T2"},
            {"id": "CR1B", "track_a": "T3", "track_b": "T4"},
        ]
    }


def layout_crossing_compatible_complex() -> dict:
    """Complex crossing with switches (compatible mode)."""
    return {
        "topology_id": "layout_crossing_compatible_complex",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "CR1A", "type": "crossing"},
            {"id": "CR1B", "type": "crossing"},
            {"id": "S2", "type": "station"},
            {"id": "S3", "type": "station"},
            {"id": "D1", "type": "endpoint"},
            {"id": "D2", "type": "endpoint"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "CR1A"},
            {"id": "T3", "from": "SW1", "to": "D1"},
            {"id": "T4", "from": "CR1A", "to": "S2"},
            {"id": "T5", "from": "S3", "to": "CR1B"},
            {"id": "T6", "from": "CR1B", "to": "SW2"},
            {"id": "T7", "from": "SW2", "to": "S2"},
            {"id": "T8", "from": "SW2", "to": "D2"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T6", "straight_track": "T7", "diverted_track": "T8"},
        ],
        "crossings": [
            {"id": "CR1A", "track_a": "T2", "track_b": "T4"},
            {"id": "CR1B", "track_a": "T5", "track_b": "T6"},
        ]
    }


# ============================================================================
# Crossing Layouts (Native Mode)
# ============================================================================

def layout_crossing_native_simple() -> dict:
    """Simple 4-way crossing (native mode with through_pairs)."""
    return {
        "topology_id": "layout_crossing_native_simple",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "S2", "type": "station"},
            {"id": "S3", "type": "station"},
            {"id": "S4", "type": "station"},
            {"id": "CR1", "type": "crossing"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "CR1"},
            {"id": "T2", "from": "CR1", "to": "S2"},
            {"id": "T3", "from": "S3", "to": "CR1"},
            {"id": "T4", "from": "CR1", "to": "S4"},
        ],
        "switches": [],
        "crossings": [
            {"id": "CR1", "through_pairs": [["T1", "T2"], ["T3", "T4"]]},
        ]
    }


def layout_crossing_native_with_switches() -> dict:
    """Native crossing with switches feeding into it."""
    return {
        "topology_id": "layout_crossing_native_with_switches",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "CR1", "type": "crossing"},
            {"id": "S2", "type": "station"},
            {"id": "S3", "type": "station"},
            {"id": "D1", "type": "endpoint"},
            {"id": "D2", "type": "endpoint"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "CR1"},
            {"id": "T3", "from": "SW1", "to": "D1"},
            {"id": "T4", "from": "CR1", "to": "S2"},
            {"id": "T5", "from": "S3", "to": "CR1"},
            {"id": "T6", "from": "CR1", "to": "SW2"},
            {"id": "T7", "from": "SW2", "to": "S2"},
            {"id": "T8", "from": "SW2", "to": "D2"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T6", "straight_track": "T7", "diverted_track": "T8"},
        ],
        "crossings": [
            {"id": "CR1", "through_pairs": [["T2", "T4"], ["T5", "T6"]]},
        ]
    }


# ============================================================================
# Faulty Track Layouts
# ============================================================================

def layout_faulty_blocks_route() -> dict:
    """Faulty track blocks primary route, requires alternative."""
    return {
        "topology_id": "layout_faulty_blocks_route",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "S2", "type": "station"},
            {"id": "D1", "type": "endpoint"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "S2", "is_faulty": True},
            {"id": "T3", "from": "SW1", "to": "D1"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
        ],
        "crossings": []
    }


def layout_faulty_multi_switch() -> dict:
    """Multiple faulty tracks in complex layout."""
    return {
        "topology_id": "layout_faulty_multi_switch",
        "nodes": [
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "SW2", "type": "switch"},
            {"id": "S2", "type": "station"},
            {"id": "D1", "type": "endpoint"},
            {"id": "D2", "type": "endpoint"},
        ],
        "tracks": [
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "SW2", "is_faulty": True},
            {"id": "T3", "from": "SW1", "to": "D1"},
            {"id": "T4", "from": "SW2", "to": "S2"},
            {"id": "T5", "from": "SW2", "to": "D2", "is_faulty": True},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T2", "straight_track": "T4", "diverted_track": "T5"},
        ],
        "crossings": []
    }


# ============================================================================
# Disconnected Components Layout
# ============================================================================

def layout_disconnected_components() -> dict:
    """Two separate unconnected railway networks."""
    return {
        "topology_id": "layout_disconnected_components",
        "nodes": [
            # Component 1
            {"id": "S1", "type": "station"},
            {"id": "SW1", "type": "switch"},
            {"id": "D1", "type": "endpoint"},
            {"id": "D2", "type": "endpoint"},
            # Component 2
            {"id": "S2", "type": "station"},
            {"id": "SW2", "type": "switch"},
            {"id": "D3", "type": "endpoint"},
            {"id": "D4", "type": "endpoint"},
        ],
        "tracks": [
            # Component 1
            {"id": "T1", "from": "S1", "to": "SW1"},
            {"id": "T2", "from": "SW1", "to": "D1"},
            {"id": "T3", "from": "SW1", "to": "D2"},
            # Component 2
            {"id": "T4", "from": "S2", "to": "SW2"},
            {"id": "T5", "from": "SW2", "to": "D3"},
            {"id": "T6", "from": "SW2", "to": "D4"},
        ],
        "switches": [
            {"id": "SW1", "state": "straight", "incoming_track": "T1", "straight_track": "T2", "diverted_track": "T3"},
            {"id": "SW2", "state": "straight", "incoming_track": "T4", "straight_track": "T5", "diverted_track": "T6"},
        ],
        "crossings": []
    }


# ============================================================================
# Registry of All Curated Layouts
# ============================================================================

CURATED_LAYOUTS = [
    # 2-switch
    layout_2sw_simple_diverge,
    layout_2sw_parallel_branches,
    layout_2sw_converge_merge,
    # 3-switch
    layout_3sw_cascade,
    layout_3sw_fanout,
    layout_3sw_alternate_route,
    # 4-8 switch
    layout_4sw_yard_ladder,
    layout_6sw_double_ladder,
    layout_8sw_series_cascade,
    # Multi-route
    layout_crossover_ladder,
    layout_diverge_merge_cycle,
    # Crossings
    layout_crossing_compatible_simple,
    layout_crossing_compatible_complex,
    layout_crossing_native_simple,
    layout_crossing_native_with_switches,
    # Faults
    layout_faulty_blocks_route,
    layout_faulty_multi_switch,
    # Disconnected
    layout_disconnected_components,
]


# ============================================================================
# Random Layout Generator
# ============================================================================

def generate_random_layout(
    seed: int,
    n_switches: int,
    n_faults: int = 0,
    n_merges: int = 0,
    n_crossings: int = 0,
    crossing_mode: Literal["compatible", "native", "both"] = "compatible"
) -> dict:
    """
    Generate a random railway topology layout deterministically.
    
    Args:
        seed: Random seed for determinism
        n_switches: Number of switches (2-8)
        n_faults: Number of faulty tracks
        n_merges: Number of merging switches (0 means all diverging)
        n_crossings: Number of grade crossings
        crossing_mode: "compatible", "native", or "both"
        
    Returns:
        Topology dict
    """
    rng = random.Random(seed)
    
    # Build a simple linear cascade with branches
    nodes = [{"id": "S1", "type": "station"}]
    tracks = []
    switches = []
    
    track_id = 1
    endpoint_id = 1
    
    # Create switches
    for i in range(1, n_switches + 1):
        nodes.append({"id": f"SW{i}", "type": "switch"})
    
    # Create endpoints
    for i in range(1, n_switches + 1):
        nodes.append({"id": f"D{i}", "type": "endpoint"})
    nodes.append({"id": "S2", "type": "station"})
    incoming_track_id = f"T{track_id}"
    tracks.append({"id": incoming_track_id, "from": "S1", "to": "SW1"})
    track_id += 1
    for i in range(1, n_switches + 1):
        straight_track_id = f"T{track_id}"
        next_target = f"SW{i+1}" if i < n_switches else "S2"
        tracks.append({"id": straight_track_id, "from": f"SW{i}", "to": next_target})
        track_id += 1
        diverted_track_id = f"T{track_id}"
        tracks.append({"id": diverted_track_id, "from": f"SW{i}", "to": f"D{i}"})
        track_id += 1
        switches.append({"id": f"SW{i}", "state": rng.choice(["straight", "diverted"]), "incoming_track": incoming_track_id, "straight_track": straight_track_id, "diverted_track": diverted_track_id})
        incoming_track_id = straight_track_id

    # Add faults randomly
    if n_faults > 0 and len(tracks) > 0:
        fault_indices = rng.sample(range(len(tracks)), min(n_faults, len(tracks)))
        for idx in fault_indices:
            tracks[idx]["is_faulty"] = True
    
    # Add crossings (simplified: just create placeholder crossing nodes)
    crossings = []
    if n_crossings > 0:
        for i in range(1, n_crossings + 1):
            if crossing_mode == "native" or (crossing_mode == "both" and rng.random() < 0.5):
                # Native mode crossing - requires 4 tracks, skip for now in simple generator
                pass
            else:
                # Compatible mode crossing
                cr_id = f"CR{i}A"
                nodes.append({"id": cr_id, "type": "crossing"})
                # Create two tracks through crossing
                cr_track1 = f"TC{2*i-1}"
                cr_track2 = f"TC{2*i}"
                dummy_station = f"SC{i}"
                nodes.append({"id": dummy_station, "type": "station"})
                tracks.append({"id": cr_track1, "from": dummy_station, "to": cr_id})
                tracks.append({"id": cr_track2, "from": cr_id, "to": f"D{endpoint_id}"})
                endpoint_id += 1
                nodes.append({"id": f"D{endpoint_id-1}", "type": "endpoint"})
                crossings.append({"id": cr_id, "track_a": cr_track1, "track_b": cr_track2})
    
    topology = {
        "topology_id": f"random_seed{seed}_sw{n_switches}",
        "nodes": nodes,
        "tracks": tracks,
        "switches": switches,
        "crossings": crossings
    }
    
    return topology
