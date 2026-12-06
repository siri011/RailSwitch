"""
Unit tests for switch_logic module.
Tests connectivity, routing, switch state changes, and parity with ground truth solver.
"""
import json
import sys
import unittest
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.generator.switch_logic import (
    are_connected,
    find_route,
    compute_connectivity,
    with_switch_states,
    enumerate_switch_configs,
)
from src.evaluation.ground_truth_generator import compute_operational_paths


class TestSwitchLogic(unittest.TestCase):
    """Test switch routing logic."""
    
    def test_single_switch_straight(self):
        """Single switch in straight state."""
        topology = {
            "topology_id": "test_single_straight",
            "nodes": [
                {"id": "A", "type": "station"},
                {"id": "B", "type": "switch"},
                {"id": "C", "type": "endpoint"},
                {"id": "D", "type": "endpoint"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "B"},
                {"id": "T2", "from": "B", "to": "C"},
                {"id": "T3", "from": "B", "to": "D"},
            ],
            "switches": [
                {
                    "id": "B",
                    "state": "straight",
                    "incoming_track": "T1",
                    "straight_track": "T2",
                    "diverted_track": "T3",
                }
            ],
            "crossings": []
        }
        
        # A->C should be reachable (straight)
        self.assertTrue(are_connected(topology, "A", "C"))
        self.assertEqual(find_route(topology, "A", "C"), ["T1", "T2"])
        
        # A->D should be unreachable (diverted blocked)
        self.assertFalse(are_connected(topology, "A", "D"))
        self.assertIsNone(find_route(topology, "A", "D"))
    
    def test_single_switch_diverted(self):
        """Single switch in diverted state."""
        topology = {
            "topology_id": "test_single_diverted",
            "nodes": [
                {"id": "A", "type": "station"},
                {"id": "B", "type": "switch"},
                {"id": "C", "type": "endpoint"},
                {"id": "D", "type": "endpoint"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "B"},
                {"id": "T2", "from": "B", "to": "C"},
                {"id": "T3", "from": "B", "to": "D"},
            ],
            "switches": [
                {
                    "id": "B",
                    "state": "diverted",
                    "incoming_track": "T1",
                    "straight_track": "T2",
                    "diverted_track": "T3",
                }
            ],
            "crossings": []
        }
        
        # A->D should be reachable (diverted)
        self.assertTrue(are_connected(topology, "A", "D"))
        self.assertEqual(find_route(topology, "A", "D"), ["T1", "T3"])
        
        # A->C should be unreachable (straight blocked)
        self.assertFalse(are_connected(topology, "A", "C"))
        self.assertIsNone(find_route(topology, "A", "C"))
    
    def test_switch_state_flip(self):
        """Flipping switch state changes connectivity."""
        base_topology = {
            "topology_id": "test_flip",
            "nodes": [
                {"id": "A", "type": "station"},
                {"id": "B", "type": "switch"},
                {"id": "C", "type": "endpoint"},
                {"id": "D", "type": "endpoint"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "B"},
                {"id": "T2", "from": "B", "to": "C"},
                {"id": "T3", "from": "B", "to": "D"},
            ],
            "switches": [
                {
                    "id": "B",
                    "state": "straight",
                    "incoming_track": "T1",
                    "straight_track": "T2",
                    "diverted_track": "T3",
                }
            ],
            "crossings": []
        }
        
        # Flip to diverted
        flipped = with_switch_states(base_topology, {"B": "diverted"})
        
        # Original unchanged
        self.assertTrue(are_connected(base_topology, "A", "C"))
        self.assertFalse(are_connected(base_topology, "A", "D"))
        
        # Flipped reversed
        self.assertFalse(are_connected(flipped, "A", "C"))
        self.assertTrue(are_connected(flipped, "A", "D"))
    
    def test_two_switch_cascade_all_configs(self):
        """2-switch cascade with hand-written reachability matrix."""
        base_topology = {
            "topology_id": "test_2sw_cascade",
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
                {"id": "SW1", "state": "straight", "incoming_track": "T1", 
                 "straight_track": "T2", "diverted_track": "T3"},
                {"id": "SW2", "state": "straight", "incoming_track": "T2",
                 "straight_track": "T4", "diverted_track": "T5"},
            ],
            "crossings": []
        }
        
        # Test all 4 configurations
        test_cases = [
            # (SW1, SW2, S1->S2, S1->D1, S1->D2)
            ("straight", "straight", True, False, False),  # S1->SW1->SW2->S2
            ("straight", "diverted", False, False, True),   # S1->SW1->SW2->D2
            ("diverted", "straight", False, True, False),   # S1->SW1->D1
            ("diverted", "diverted", False, True, False),   # S1->SW1->D1
        ]
        
        for sw1_state, sw2_state, s1_s2, s1_d1, s1_d2 in test_cases:
            topo = with_switch_states(base_topology, {"SW1": sw1_state, "SW2": sw2_state})
            
            self.assertEqual(
                are_connected(topo, "S1", "S2"), s1_s2,
                f"S1->S2 failed for SW1={sw1_state}, SW2={sw2_state}"
            )
            self.assertEqual(
                are_connected(topo, "S1", "D1"), s1_d1,
                f"S1->D1 failed for SW1={sw1_state}, SW2={sw2_state}"
            )
            self.assertEqual(
                are_connected(topo, "S1", "D2"), s1_d2,
                f"S1->D2 failed for SW1={sw1_state}, SW2={sw2_state}"
            )
    
    def test_inactive_branch_passthrough(self):
        """Pin the inactive-branch behavior: arriving via inactive → exit via incoming."""
        topology = {
            "topology_id": "test_inactive_passthrough",
            "nodes": [
                {"id": "A", "type": "station"},
                {"id": "SW1", "type": "switch"},
                {"id": "B", "type": "station"},
                {"id": "C", "type": "endpoint"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "SW1"},
                {"id": "T2", "from": "SW1", "to": "B"},
                {"id": "T3", "from": "SW1", "to": "C"},
            ],
            "switches": [
                {
                    "id": "SW1",
                    "state": "straight",  # T2 active, T3 inactive
                    "incoming_track": "T1",
                    "straight_track": "T2",
                    "diverted_track": "T3",
                }
            ],
            "crossings": []
        }
        
        # B->A should work (arriving via T2 (active), exit via T1 (incoming))
        self.assertTrue(are_connected(topology, "B", "A"))
        self.assertEqual(find_route(topology, "B", "A"), ["T2", "T1"])
        
        # C->A should work (arriving via T3 (inactive), exit via T1 (incoming))
        self.assertTrue(are_connected(topology, "C", "A"))
        self.assertEqual(find_route(topology, "C", "A"), ["T3", "T1"])
        
        # B->C should NOT work (arriving via T2, can only exit via T1, not T3)
        self.assertFalse(are_connected(topology, "B", "C"))
        
        # C->B should NOT work (arriving via T3 (inactive), can only exit via T1, not T2)
        self.assertFalse(are_connected(topology, "C", "B"))
    
    def test_faulty_track_blocks_route(self):
        """Faulty track should block routes."""
        topology = {
            "topology_id": "test_faulty",
            "nodes": [
                {"id": "A", "type": "station"},
                {"id": "B", "type": "switch"},
                {"id": "C", "type": "endpoint"},
                {"id": "D", "type": "endpoint"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "B"},
                {"id": "T2", "from": "B", "to": "C", "is_faulty": True},
                {"id": "T3", "from": "B", "to": "D"},
            ],
            "switches": [
                {
                    "id": "B",
                    "state": "straight",
                    "incoming_track": "T1",
                    "straight_track": "T2",
                    "diverted_track": "T3",
                }
            ],
            "crossings": []
        }
        
        # A->C should be blocked by fault
        self.assertFalse(are_connected(topology, "A", "C"))
        self.assertIsNone(find_route(topology, "A", "C"))
        
        # A->D should still work
        self.assertFalse(are_connected(topology, "A", "D"))  # diverted track, switch is straight
    
    def test_compatible_crossing_no_turn(self):
        """Compatible crossing allows straight-through, blocks turns."""
        topology = {
            "topology_id": "test_crossing_compatible",
            "nodes": [
                {"id": "S1", "type": "station"},
                {"id": "CR1", "type": "crossing"},
                {"id": "S2", "type": "station"},
                {"id": "S3", "type": "station"},
            ],
            "tracks": [
                {"id": "T1", "from": "S1", "to": "CR1"},
                {"id": "T2", "from": "CR1", "to": "S2"},
                {"id": "T3", "from": "S3", "to": "CR1"},
            ],
            "switches": [],
            "crossings": [
                {"id": "CR1", "track_a": "T1", "track_b": "T2"}
            ]
        }
        
        # S1->S2 should work (straight through)
        self.assertTrue(are_connected(topology, "S1", "S2"))
        self.assertEqual(find_route(topology, "S1", "S2"), ["T1", "T2"])
        
        # S3->S2 should work (entering via T3, but T3 not restricted by crossing)
        # Actually, T3 is not in track_a/track_b, so crossing doesn't restrict it
        # Let's revise: add T3 to another route
        
        # Better test: two separate grade-separated routes
        topology2 = {
            "topology_id": "test_crossing_separate",
            "nodes": [
                {"id": "S1", "type": "station"},
                {"id": "CR1A", "type": "crossing"},
                {"id": "S2", "type": "station"},
                {"id": "S3", "type": "station"},
                {"id": "CR1B", "type": "crossing"},
                {"id": "S4", "type": "station"},
            ],
            "tracks": [
                {"id": "T1", "from": "S1", "to": "CR1A"},
                {"id": "T2", "from": "CR1A", "to": "S2"},
                {"id": "T3", "from": "S3", "to": "CR1B"},
                {"id": "T4", "from": "CR1B", "to": "S4"},
            ],
            "switches": [],
            "crossings": [
                {"id": "CR1A", "track_a": "T1", "track_b": "T2"},
                {"id": "CR1B", "track_a": "T3", "track_b": "T4"},
            ]
        }
        
        # Both routes should work independently
        self.assertTrue(are_connected(topology2, "S1", "S2"))
        self.assertTrue(are_connected(topology2, "S3", "S4"))
        
        # No crossing between routes
        self.assertFalse(are_connected(topology2, "S1", "S4"))
    
    def test_native_crossing_through_pairs(self):
        """Native crossing with through_pairs allows paired routes, blocks others."""
        topology = {
            "topology_id": "test_native_crossing",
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
                {"id": "CR1", "through_pairs": [["T1", "T2"], ["T3", "T4"]]}
            ]
        }
        
        # Pair 1: S1->S2 should work
        self.assertTrue(are_connected(topology, "S1", "S2"))
        self.assertEqual(find_route(topology, "S1", "S2"), ["T1", "T2"])
        
        # Pair 2: S3->S4 should work
        self.assertTrue(are_connected(topology, "S3", "S4"))
        self.assertEqual(find_route(topology, "S3", "S4"), ["T3", "T4"])
        
        # Cross-pair turns should be blocked
        self.assertFalse(are_connected(topology, "S1", "S4"))  # would need T1->T4
        self.assertFalse(are_connected(topology, "S3", "S2"))  # would need T3->T2
    
    def test_disconnected_components(self):
        """Separate components should be unreachable from each other."""
        topology = {
            "topology_id": "test_disconnected",
            "nodes": [
                {"id": "S1", "type": "station"},
                {"id": "SW1", "type": "switch"},
                {"id": "D1", "type": "endpoint"},
                {"id": "D2", "type": "endpoint"},
                {"id": "S2", "type": "station"},
                {"id": "SW2", "type": "switch"},
                {"id": "D3", "type": "endpoint"},
                {"id": "D4", "type": "endpoint"},
            ],
            "tracks": [
                {"id": "T1", "from": "S1", "to": "SW1"},
                {"id": "T2", "from": "SW1", "to": "D1"},
                {"id": "T3", "from": "SW1", "to": "D2"},
                {"id": "T4", "from": "S2", "to": "SW2"},
                {"id": "T5", "from": "SW2", "to": "D3"},
                {"id": "T6", "from": "SW2", "to": "D4"},
            ],
            "switches": [
                {"id": "SW1", "state": "straight", "incoming_track": "T1",
                 "straight_track": "T2", "diverted_track": "T3"},
                {"id": "SW2", "state": "straight", "incoming_track": "T4",
                 "straight_track": "T5", "diverted_track": "T6"},
            ],
            "crossings": []
        }
        
        # Within component 1
        self.assertTrue(are_connected(topology, "S1", "D1"))
        
        # Within component 2
        self.assertTrue(are_connected(topology, "S2", "D3"))
        
        # Across components
        self.assertFalse(are_connected(topology, "S1", "S2"))
        self.assertFalse(are_connected(topology, "S1", "D3"))
    
    def test_enumerate_switch_configs(self):
        """enumerate_switch_configs generates all 2^n combinations."""
        topology = {
            "topology_id": "test_enum",
            "nodes": [
                {"id": "S1", "type": "station"},
                {"id": "SW1", "type": "switch"},
                {"id": "SW2", "type": "switch"},
                {"id": "D1", "type": "endpoint"},
                {"id": "D2", "type": "endpoint"},
                {"id": "D3", "type": "endpoint"},
            ],
            "tracks": [
                {"id": "T1", "from": "S1", "to": "SW1"},
                {"id": "T2", "from": "SW1", "to": "SW2"},
                {"id": "T3", "from": "SW1", "to": "D1"},
                {"id": "T4", "from": "SW2", "to": "D2"},
                {"id": "T5", "from": "SW2", "to": "D3"},
            ],
            "switches": [
                {"id": "SW1", "state": "straight", "incoming_track": "T1",
                 "straight_track": "T2", "diverted_track": "T3"},
                {"id": "SW2", "state": "straight", "incoming_track": "T2",
                 "straight_track": "T4", "diverted_track": "T5"},
            ],
            "crossings": []
        }
        
        configs = enumerate_switch_configs(topology)
        
        # Should have 2^2 = 4 configs
        self.assertEqual(len(configs), 4)
        
        # Collect all state combinations
        state_combos = set()
        for cfg in configs:
            sw1_state = next(s["state"] for s in cfg["switches"] if s["id"] == "SW1")
            sw2_state = next(s["state"] for s in cfg["switches"] if s["id"] == "SW2")
            state_combos.add((sw1_state, sw2_state))
        
        # Should have all 4 combinations
        expected = {
            ("straight", "straight"),
            ("straight", "diverted"),
            ("diverted", "straight"),
            ("diverted", "diverted"),
        }
        self.assertEqual(state_combos, expected)
    
    def test_determinism(self):
        """Same seed should give identical results."""
        from src.generator.layouts import generate_random_layout
        
        topo1 = generate_random_layout(seed=12345, n_switches=3)
        topo2 = generate_random_layout(seed=12345, n_switches=3)
        
        # Should be identical
        self.assertEqual(topo1, topo2)
        
        # Connectivity should also be identical
        conn1 = compute_connectivity(topo1)
        conn2 = compute_connectivity(topo2)
        self.assertEqual(conn1, conn2)


class TestGroundTruthParity(unittest.TestCase):
    """Test parity between switch_logic and ground_truth_generator."""
    
    def test_parity_simple(self):
        """Parity test on simple topology."""
        topology = {
            "topology_id": "parity_simple",
            "nodes": [
                {"id": "A", "type": "station"},
                {"id": "B", "type": "switch"},
                {"id": "C", "type": "endpoint"},
                {"id": "D", "type": "endpoint"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "B"},
                {"id": "T2", "from": "B", "to": "C"},
                {"id": "T3", "from": "B", "to": "D"},
            ],
            "switches": [
                {"id": "B", "state": "straight", "incoming_track": "T1",
                 "straight_track": "T2", "diverted_track": "T3"}
            ],
            "crossings": []
        }
        
        our_result = compute_connectivity(topology)
        ref_result = compute_operational_paths(topology)
        
        self.assertEqual(our_result, ref_result)
    
    def test_parity_existing_files(self):
        """Parity test on existing topology files."""
        topo_dir = PROJECT_ROOT / "data" / "annotations" / "topology"
        
        if not topo_dir.exists():
            self.skipTest("Topology directory not found")
        
        test_files = ["sample_topology.json", "rail_002_complex.json"]
        
        for filename in test_files:
            filepath = topo_dir / filename
            if not filepath.exists():
                continue
            
            topology = json.loads(filepath.read_text(encoding="utf-8"))
            
            # Skip if it has native crossings
            has_native = any(
                c.get("through_pairs") is not None
                for c in topology.get("crossings", [])
            )
            if has_native:
                continue
            
            our_result = compute_connectivity(topology)
            ref_result = compute_operational_paths(topology)
            
            self.assertEqual(
                our_result, ref_result,
                f"Mismatch for {filename}"
            )


if __name__ == "__main__":
    unittest.main()
