"""
Unit tests for layout generation and integration.
Tests validation, parity with ground truth, smoke tests for downstream, and coverage.
"""
import json
import sys
import unittest
from collections import defaultdict
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.generator.layouts import CURATED_LAYOUTS, generate_random_layout
from src.generator.validation import validate_topology
from src.generator.switch_logic import compute_connectivity, enumerate_switch_configs
from src.evaluation.ground_truth_generator import (
    compute_operational_paths,
    build_ground_truth_for_topology,
)
from src.evaluation.question_generator import build_questions_for_ground_truth


class TestValidation(unittest.TestCase):
    """Test that validator rejects malformed topologies."""
    
    def test_duplicate_node_ids(self):
        """Validator rejects duplicate node IDs."""
        topology = {
            "topology_id": "test_dup_nodes",
            "nodes": [
                {"id": "A", "type": "station"},
                {"id": "A", "type": "endpoint"},  # duplicate
            ],
            "tracks": [],
            "switches": [],
            "crossings": []
        }
        errors = validate_topology(topology)
        self.assertTrue(any("Duplicate node IDs" in e for e in errors))
    
    def test_duplicate_track_ids(self):
        """Validator rejects duplicate track IDs."""
        topology = {
            "topology_id": "test_dup_tracks",
            "nodes": [
                {"id": "A", "type": "station"},
                {"id": "B", "type": "station"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "B"},
                {"id": "T1", "from": "A", "to": "B"},  # duplicate
            ],
            "switches": [],
            "crossings": []
        }
        errors = validate_topology(topology)
        self.assertTrue(any("Duplicate track IDs" in e for e in errors))
    
    def test_nonexistent_node_reference(self):
        """Validator rejects tracks referencing non-existent nodes."""
        topology = {
            "topology_id": "test_bad_ref",
            "nodes": [
                {"id": "A", "type": "station"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "NONEXISTENT"},
            ],
            "switches": [],
            "crossings": []
        }
        errors = validate_topology(topology)
        self.assertTrue(any("non-existent" in e and "to node" in e for e in errors))
    
    def test_self_loop(self):
        """Validator rejects self-loop tracks."""
        topology = {
            "topology_id": "test_self_loop",
            "nodes": [
                {"id": "A", "type": "station"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "A"},
            ],
            "switches": [],
            "crossings": []
        }
        errors = validate_topology(topology)
        self.assertTrue(any("self-loop" in e for e in errors))
    
    def test_switch_node_mismatch(self):
        """Validator rejects switch node without switch entry."""
        topology = {
            "topology_id": "test_sw_mismatch",
            "nodes": [
                {"id": "SW1", "type": "switch"},
            ],
            "tracks": [],
            "switches": [],  # missing switch entry
            "crossings": []
        }
        errors = validate_topology(topology, allow_disconnected=True)
        self.assertTrue(any("without switch entries" in e for e in errors))
    
    def test_switch_wrong_track_count(self):
        """Validator rejects switch with != 3 tracks."""
        topology = {
            "topology_id": "test_sw_tracks",
            "nodes": [
                {"id": "A", "type": "station"},
                {"id": "SW1", "type": "switch"},
                {"id": "B", "type": "endpoint"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "SW1"},
                {"id": "T2", "from": "SW1", "to": "B"},
                # Missing third track
            ],
            "switches": [
                {"id": "SW1", "state": "straight", "incoming_track": "T1",
                 "straight_track": "T2", "diverted_track": "T3"}
            ],
            "crossings": []
        }
        errors = validate_topology(topology)
        # Should have errors about wrong track count or non-existent track
        self.assertTrue(len(errors) > 0)
    
    def test_invalid_switch_state(self):
        """Validator rejects invalid switch state."""
        topology = {
            "topology_id": "test_bad_state",
            "nodes": [
                {"id": "A", "type": "station"},
                {"id": "SW1", "type": "switch"},
                {"id": "B", "type": "endpoint"},
                {"id": "C", "type": "endpoint"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "SW1"},
                {"id": "T2", "from": "SW1", "to": "B"},
                {"id": "T3", "from": "SW1", "to": "C"},
            ],
            "switches": [
                {"id": "SW1", "state": "INVALID", "incoming_track": "T1",
                 "straight_track": "T2", "diverted_track": "T3"}
            ],
            "crossings": []
        }
        errors = validate_topology(topology)
        self.assertTrue(any("invalid state" in e for e in errors))
    
    def test_crossing_compatible_wrong_degree(self):
        """Validator rejects compatible crossing with degree != 2."""
        topology = {
            "topology_id": "test_cr_degree",
            "nodes": [
                {"id": "A", "type": "station"},
                {"id": "CR1", "type": "crossing"},
                {"id": "B", "type": "station"},
                {"id": "C", "type": "station"},
                {"id": "D", "type": "station"},
            ],
            "tracks": [
                {"id": "T1", "from": "A", "to": "CR1"},
                {"id": "T2", "from": "CR1", "to": "B"},
                {"id": "T3", "from": "CR1", "to": "C"},  # 3rd track
                {"id": "T4", "from": "CR1", "to": "D"},  # 4th track
            ],
            "switches": [],
            "crossings": [
                {"id": "CR1", "track_a": "T1", "track_b": "T2"}
            ]
        }
        errors = validate_topology(topology, allow_disconnected=True)
        # Should have error about wrong degree
        self.assertTrue(any("incident tracks" in e and "CR1" in e for e in errors))


class TestParityWithGroundTruth(unittest.TestCase):
    """Test parity between switch_logic and ground truth solver."""
    
    def test_parity_all_curated_layouts(self):
        """All curated layouts match ground truth solver."""
        for layout_fn in CURATED_LAYOUTS:
            topology = layout_fn()
            
            # Skip native crossing layouts (ground truth doesn't support them)
            has_native = any(
                c.get("through_pairs") is not None
                for c in topology.get("crossings", [])
            )
            if has_native:
                continue
            
            # Validate first
            errors = validate_topology(topology, allow_disconnected=True)
            self.assertEqual(errors, [], f"Validation failed for {topology['topology_id']}: {errors}")
            
            # Test all switch configs (up to 6 switches = 64 configs)
            n_switches = len(topology.get("switches", []))
            if n_switches <= 6:
                configs = enumerate_switch_configs(topology)
            else:
                # Just test the base config
                configs = [topology]
            
            for cfg in configs:
                our_result = compute_connectivity(cfg)
                ref_result = compute_operational_paths(cfg)
                
                self.assertEqual(
                    our_result, ref_result,
                    f"Parity mismatch for {topology['topology_id']}"
                )
    
    def test_parity_route_tracks_match(self):
        """Route tracks (not just reachability) match exactly."""
        topology = {
            "topology_id": "parity_routes",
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
                {"id": "SW1", "state": "straight", "incoming_track": "T1",
                 "straight_track": "T2", "diverted_track": "T3"},
                {"id": "SW2", "state": "straight", "incoming_track": "T2",
                 "straight_track": "T4", "diverted_track": "T5"},
            ],
            "crossings": []
        }
        
        our_result = compute_connectivity(topology)
        ref_result = compute_operational_paths(topology)
        
        # Check specific route
        self.assertEqual(
            our_result["S1->S2"]["route_tracks"],
            ref_result["S1->S2"]["route_tracks"]
        )


class TestSmokeDownstream(unittest.TestCase):
    """Smoke tests: ground truth and question generation run without exception."""
    
    def test_ground_truth_generation(self):
        """build_ground_truth_for_topology runs on all compatible layouts."""
        for layout_fn in CURATED_LAYOUTS:
            topology = layout_fn()
            
            # Skip native crossing layouts
            has_native = any(
                c.get("through_pairs") is not None
                for c in topology.get("crossings", [])
            )
            if has_native:
                continue
            
            # Should not raise
            try:
                gt = build_ground_truth_for_topology(topology)
                self.assertIn("topology_id", gt)
                self.assertIn("connectivity", gt)
                self.assertIn("switch_answers", gt)
            except Exception as e:
                self.fail(f"Ground truth generation failed for {topology['topology_id']}: {e}")
    
    def test_question_generation(self):
        """build_questions_for_ground_truth runs on all compatible layouts."""
        for layout_fn in CURATED_LAYOUTS:
            topology = layout_fn()
            
            # Skip native crossing layouts
            has_native = any(
                c.get("through_pairs") is not None
                for c in topology.get("crossings", [])
            )
            if has_native:
                continue
            
            # Build ground truth first
            gt = build_ground_truth_for_topology(topology)
            
            # Generate questions - should not raise
            try:
                questions = build_questions_for_ground_truth(gt)
                self.assertIsInstance(questions, list)
                self.assertGreater(len(questions), 0, 
                    f"No questions generated for {topology['topology_id']}")
            except Exception as e:
                self.fail(f"Question generation failed for {topology['topology_id']}: {e}")
    
    def test_has_connectivity_questions(self):
        """Every layout yields at least 1 connectivity question."""
        for layout_fn in CURATED_LAYOUTS:
            topology = layout_fn()
            
            # Skip native and disconnected
            has_native = any(
                c.get("through_pairs") is not None
                for c in topology.get("crossings", [])
            )
            is_disconnected = "disconnected" in topology["topology_id"]
            if has_native or is_disconnected:
                continue
            
            gt = build_ground_truth_for_topology(topology)
            questions = build_questions_for_ground_truth(gt)
            
            connectivity_qs = [q for q in questions if q["type"] == "connectivity"]
            self.assertGreater(len(connectivity_qs), 0,
                f"No connectivity questions for {topology['topology_id']}")
    
    def test_has_switch_state_questions(self):
        """Every layout with switches yields at least 1 switch_state question."""
        for layout_fn in CURATED_LAYOUTS:
            topology = layout_fn()
            
            # Skip native
            has_native = any(
                c.get("through_pairs") is not None
                for c in topology.get("crossings", [])
            )
            if has_native:
                continue
            
            if not topology.get("switches"):
                continue
            
            gt = build_ground_truth_for_topology(topology)
            questions = build_questions_for_ground_truth(gt)
            
            switch_qs = [q for q in questions if q["type"] == "switch_state"]
            self.assertGreater(len(switch_qs), 0,
                f"No switch_state questions for {topology['topology_id']}")


class TestLayoutCoverage(unittest.TestCase):
    """Test that layout categories meet minimum requirements."""
    
    def test_category_minimums(self):
        """Verify minimum layout counts per category."""
        # Categorize layouts
        by_switch_count = defaultdict(list)
        multi_route = []
        crossing_compatible = []
        crossing_native = []
        faulty = []
        disconnected = []
        
        for layout_fn in CURATED_LAYOUTS:
            topology = layout_fn()
            topo_id = topology["topology_id"]
            n_switches = len(topology.get("switches", []))
            
            by_switch_count[n_switches].append(topo_id)
            
            # Check for multi-route (has alternative paths)
            if "alternate" in topo_id or "merge" in topo_id or "crossover" in topo_id or "diverge_merge" in topo_id:
                multi_route.append(topo_id)
            
            # Check for crossings
            has_native = any(c.get("through_pairs") is not None for c in topology.get("crossings", []))
            has_compatible = any(c.get("track_a") or c.get("track_b") for c in topology.get("crossings", []))
            
            if has_native:
                crossing_native.append(topo_id)
            if has_compatible:
                crossing_compatible.append(topo_id)
            
            # Check for faulty tracks
            if any(t.get("is_faulty") for t in topology.get("tracks", [])):
                faulty.append(topo_id)
            
            # Check for disconnected
            if "disconnected" in topo_id:
                disconnected.append(topo_id)
        
        # Verify minimums
        self.assertGreaterEqual(len(by_switch_count[2]), 3,
            f"Need ≥3 layouts with 2 switches, got {len(by_switch_count[2])}")
        
        self.assertGreaterEqual(len(by_switch_count[3]), 3,
            f"Need ≥3 layouts with 3 switches, got {len(by_switch_count[3])}")
        
        # 4-8 switches combined
        large_layouts = []
        for n in range(4, 9):
            large_layouts.extend(by_switch_count[n])
        self.assertGreaterEqual(len(large_layouts), 3,
            f"Need ≥3 layouts with 4-8 switches, got {len(large_layouts)}")
        
        self.assertGreaterEqual(len(multi_route), 2,
            f"Need ≥2 multi-route layouts, got {len(multi_route)}")
        
        self.assertGreaterEqual(len(crossing_compatible), 2,
            f"Need ≥2 compatible crossing layouts, got {len(crossing_compatible)}")
        
        self.assertGreaterEqual(len(crossing_native), 2,
            f"Need ≥2 native crossing layouts, got {len(crossing_native)}")
        
        self.assertGreaterEqual(len(faulty), 2,
            f"Need ≥2 faulty track layouts, got {len(faulty)}")
        
        self.assertGreaterEqual(len(disconnected), 1,
            f"Need ≥1 disconnected layout, got {len(disconnected)}")
    
    def test_all_layouts_validate(self):
        """All curated layouts pass validation."""
        for layout_fn in CURATED_LAYOUTS:
            topology = layout_fn()
            errors = validate_topology(topology, allow_disconnected=True)
            self.assertEqual(errors, [],
                f"Validation failed for {topology['topology_id']}: {errors}")
    
    def test_determinism(self):
        """Random generator is deterministic."""
        topo1 = generate_random_layout(seed=99, n_switches=4)
        topo2 = generate_random_layout(seed=99, n_switches=4)
        
        # Convert to JSON and compare
        json1 = json.dumps(topo1, sort_keys=True)
        json2 = json.dumps(topo2, sort_keys=True)
        
        self.assertEqual(json1, json2, "Random layout not deterministic")


if __name__ == "__main__":
    unittest.main()
