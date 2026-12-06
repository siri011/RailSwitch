"""
CLI tool for generating railway topology datasets.
Outputs deterministic JSON files with configurable switch configurations.
"""
import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Literal

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.generator.layouts import CURATED_LAYOUTS, generate_random_layout
from src.generator.validation import validate_topology
from src.generator.switch_logic import compute_connectivity


def emit_topology_configs(
    base_topology: dict,
    out_dir: Path,
    base_id: str,
    slug: str,
    check_reachability: bool = True
) -> list[Path]:
    """
    Emit topology in 3 switch configs: all straight, all diverted, alternating.
    Reject if no station/endpoint pair changes reachability across configs.
    
    Returns:
        List of output file paths
    """
    switches = base_topology.get("switches", [])
    
    # Generate 3 configurations
    configs = []
    
    # Config 1: All straight
    all_straight = copy.deepcopy(base_topology)
    for sw in all_straight.get("switches", []):
        sw["state"] = "straight"
    all_straight["topology_id"] = f"{base_id}_{slug}_straight"
    configs.append(("straight", all_straight))
    
    # Config 2: All diverted
    all_diverted = copy.deepcopy(base_topology)
    for sw in all_diverted.get("switches", []):
        sw["state"] = "diverted"
    all_diverted["topology_id"] = f"{base_id}_{slug}_diverted"
    configs.append(("diverted", all_diverted))
    
    # Config 3: Alternating (straight first)
    alternating = copy.deepcopy(base_topology)
    for idx, sw in enumerate(alternating.get("switches", [])):
        sw["state"] = "straight" if idx % 2 == 0 else "diverted"
    alternating["topology_id"] = f"{base_id}_{slug}_alternating"
    configs.append(("alternating", alternating))
    
    # Check reachability changes if requested
    if check_reachability and len(configs) > 1:
        # Get all station and endpoint nodes
        nodes = base_topology.get("nodes", [])
        stations = [n["id"] for n in nodes if n.get("type") == "station"]
        endpoints = [n["id"] for n in nodes if n.get("type") == "endpoint"]
        targets = stations + endpoints
        
        # Compute connectivity for each config
        connectivity_results = []
        for cfg_name, topo in configs:
            conn = compute_connectivity(topo)
            connectivity_results.append((cfg_name, conn))
        
        # Check if any station/endpoint pair changes reachability
        has_change = False
        for src in stations:
            for dst in targets:
                if src == dst:
                    continue
                pair_key = f"{src}->{dst}"
                
                # Compare reachability across configs
                reachabilities = [conn.get(pair_key, {}).get("reachable", False) 
                                for _, conn in connectivity_results]
                
                if len(set(reachabilities)) > 1:
                    has_change = True
                    break
            if has_change:
                break
        
        if not has_change:
            reason = f"No station/endpoint reachability changes across switch configs"
            print(f"⚠ Rejecting {base_id}_{slug}: {reason}")
            return []
    
    # Write all configs
    output_paths = []
    for cfg_name, topo in configs:
        output_path = out_dir / f"{topo['topology_id']}.json"
        
        # Validate before writing
        errors = validate_topology(topo, allow_disconnected=True)
        if errors:
            print(f"⚠ Validation errors for {topo['topology_id']}:")
            for err in errors:
                print(f"  - {err}")
            continue
        
        # Write with correct key order and formatting
        ordered_topo = {
            "topology_id": topo["topology_id"],
            "nodes": topo["nodes"],
            "tracks": topo["tracks"],
            "switches": topo["switches"],
            "difficulty": topo.get("difficulty", "normal"),
            "crossings": topo.get("crossings", [])
        }
        
        output_path.write_text(json.dumps(ordered_topo, indent=2), encoding="utf-8")
        output_paths.append(output_path)
        print(f"✓ Generated: {output_path.name}")
    
    return output_paths


def check_layout_rendering(topology: dict) -> dict:
    """
    Check if topology can be auto-laid out without errors.
    Returns dict with status and any warnings.
    """
    result = {"success": True, "warnings": []}
    
    try:
        from src.renderer.schematic_renderer import compute_layout
        
        positions = compute_layout(topology)
        
        # Check no two nodes at same position
        pos_values = list(positions.values())
        if len(pos_values) != len(set(pos_values)):
            result["warnings"].append("Multiple nodes at same position")
        
        # For crossing layouts, check if routes visually intersect
        crossings = topology.get("crossings", [])
        if crossings:
            # Simplified check - just report crossing exists
            result["warnings"].append("Crossing layout - visual intersection not verified")
        
    except Exception as e:
        result["success"] = False
        result["warnings"].append(f"Layout computation failed: {e}")
    
    return result


def render_preview(topology: dict, output_path: Path) -> bool:
    """
    Render preview PNG if matplotlib is available.
    Returns True if successful.
    """
    try:
        from src.renderer.schematic_renderer import render_schematic_from_topology
        render_schematic_from_topology(topology, output_path)
        return True
    except ImportError:
        return False
    except Exception as e:
        print(f"  Warning: Preview render failed: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Generate railway topology dataset")
    parser.add_argument("--out-dir", type=Path, default=Path("data/topologies"),
                       help="Output directory (default: data/topologies)")
    parser.add_argument("--seed", type=int, default=42,
                       help="Random seed for procedural generation (default: 42)")
    parser.add_argument("--procedural", type=int, default=10,
                       help="Number of procedural layouts to generate (default: 10)")
    parser.add_argument("--min-switches", type=int, default=2,
                       help="Minimum switches for procedural layouts (default: 2)")
    parser.add_argument("--max-switches", type=int, default=8,
                       help="Maximum switches for procedural layouts (default: 8)")
    parser.add_argument("--crossing-mode", 
                       choices=["compatible", "native", "both"],
                       default="compatible",
                       help="Crossing mode for layouts (default: compatible)")
    parser.add_argument("--check-layout", action="store_true",
                       help="Run compute_layout on each topology")
    parser.add_argument("--preview", type=Path, default=None,
                       help="Directory for preview PNGs (optional)")
    parser.add_argument("--difficulty", choices=["normal", "medium", "high"], default="normal",
                       help="Difficulty intensity tier (default: normal)")
    parser.add_argument("--start-id", type=int, default=201,
                       help="Starting ID for procedural layouts (default: 201)")
    parser.add_argument("--no-curated", action="store_true",
                       help="Skip curated layouts and only generate procedural layouts")
    
    args = parser.parse_args()
    
    # Create output directory
    args.out_dir.mkdir(parents=True, exist_ok=True)
    
    # Create preview directory if requested
    if args.preview:
        args.preview.mkdir(parents=True, exist_ok=True)
    
    # Create native_crossings subdirectory for native mode
    native_dir = args.out_dir / "native_crossings"
    if args.crossing_mode in ["native", "both"]:
        native_dir.mkdir(parents=True, exist_ok=True)
    
    all_outputs = []
    layout_check_results = {}
    
    print(f"\n{'='*60}")
    print("Generating Curated Layouts")
    print(f"{'='*60}\n")
    
    # Generate curated layouts starting at rail_101
    curated_id = 101
    for layout_fn in ([] if args.no_curated else CURATED_LAYOUTS):
        base_topology = layout_fn()
        original_id = base_topology["topology_id"]
        
        # Determine if this is a native crossing layout
        is_native = any(
            c.get("through_pairs") is not None 
            for c in base_topology.get("crossings", [])
        )
        
        # Use native subdirectory and suffix for native layouts
        if is_native:
            out_dir = native_dir
            slug_parts = original_id.split("_")
            if "native" not in slug_parts:
                slug_parts.append("native")
            slug = "_".join(slug_parts[1:])  # Remove 'layout' prefix if present
        else:
            out_dir = args.out_dir
            slug = "_".join(original_id.split("_")[1:])  # Remove 'layout' prefix
        
        base_id = f"rail_{curated_id:03d}"
        
        # Emit configs
        outputs = emit_topology_configs(
            base_topology,
            out_dir,
            base_id,
            slug,
            check_reachability=True
        )
        
        if outputs:
            all_outputs.extend(outputs)
            
            # Check layout if requested
            if args.check_layout:
                check_result = check_layout_rendering(base_topology)
                layout_check_results[base_id] = check_result
                if not check_result["success"]:
                    print(f"  ⚠ Layout check failed: {check_result['warnings']}")
            
            # Render preview if requested
            if args.preview and outputs:
                # Preview the first config
                first_topo = json.loads(outputs[0].read_text(encoding="utf-8"))
                preview_path = args.preview / f"{base_id}_{slug}.png"
                if render_preview(first_topo, preview_path):
                    print(f"  ✓ Preview: {preview_path.name}")
            
            curated_id += 1
    
    print(f"\n{'='*60}")
    print(f"Generating Procedural Layouts (seed={args.seed})")
    print(f"{'='*60}\n")
    
    # Generate procedural layouts starting at args.start_id
    procedural_id = args.start_id
    generated_count = 0
    attempt = 0
    max_attempts = args.procedural * 20  # Allow retries
    
    import random
    rng = random.Random(args.seed)
    
    while generated_count < args.procedural and attempt < max_attempts:
        attempt += 1
        
        # Random parameters
        n_switches = rng.randint(args.min_switches, args.max_switches)
        n_faults = rng.randint(0, min(2, n_switches // 2))
        n_crossings = rng.randint(0, 1) if args.crossing_mode != "compatible" else 0
        
        # Derive seed from main seed + attempt for determinism
        layout_seed = args.seed * 1000 + attempt
        
        try:
            base_topology = generate_random_layout(
                seed=layout_seed,
                n_switches=n_switches,
                n_faults=n_faults,
                n_crossings=n_crossings,
                crossing_mode=args.crossing_mode
            )
            base_topology["difficulty"] = args.difficulty
            
            # Validate
            errors = validate_topology(base_topology, allow_disconnected=True)
            if errors:
                continue
            
            slug = f"proc_sw{n_switches}_s{layout_seed}"
            base_id = f"rail_{procedural_id:03d}"
            
            outputs = emit_topology_configs(
                base_topology,
                args.out_dir,
                base_id,
                slug,
                check_reachability=True
            )
            
            if outputs:
                all_outputs.extend(outputs)
                
                # Check layout if requested
                if args.check_layout:
                    check_result = check_layout_rendering(base_topology)
                    layout_check_results[base_id] = check_result
                
                # Render preview if requested
                if args.preview and outputs:
                    first_topo = json.loads(outputs[0].read_text(encoding="utf-8"))
                    preview_path = args.preview / f"{base_id}_{slug}.png"
                    if render_preview(first_topo, preview_path):
                        print(f"  ✓ Preview: {preview_path.name}")
                
                procedural_id += 1
                generated_count += 1
        
        except Exception as e:
            print(f"  ⚠ Procedural generation attempt {attempt} failed: {e}")
            continue
    
    # Summary
    print(f"\n{'='*60}")
    print("Generation Complete")
    print(f"{'='*60}\n")
    print(f"Total topologies generated: {len(all_outputs)} files")
    print(f"Output directory: {args.out_dir}")
    
    if args.check_layout:
        failed_layouts = [k for k, v in layout_check_results.items() if not v["success"]]
        if failed_layouts:
            print(f"\n⚠ Layouts with rendering issues: {', '.join(failed_layouts)}")
    
    print()


if __name__ == "__main__":
    main()
