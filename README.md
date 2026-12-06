# 🚆 RailSwitch: A Visual Reasoning Benchmark for Multimodal AI on Railway Layouts

**Team:** Evalynx | **Team Lead:** Upparam Shravani | **Track:** Innodata AI Hackathon

---

## 1. Overview & Motivation

Multimodal AI models often excel at object recognition yet fail at **structural connectivity and multi-hop spatial reasoning**. In railway networks, tracks may visually cross or branch near switches without forming a valid physical route.

**RailSwitch** is a synthetic visual reasoning benchmark built on a **Single Source of Truth** architecture:
1. A structured JSON graph defines stations, endpoints, tracks, faults, and switch orientations (`straight` or `diverted`).
2. From the exact same topology graph, the pipeline generates:
   - **Engineering Schematics** (clean symbolic diagrams)
   - **Realistic Overhead Renders** (ballast, sleepers, steel rails, signals, and environmental clutter)
   - **Deterministic Ground Truth & Reasoning Questions** across 7 reasoning categories.

---

## 2. Submission Directory Structure

```text
RailSwitch_Evalynx_Submission/
├── README.md                         # Complete project guide & execution steps
├── 01_Topology_Specifications/       # 158 structured JSON railway network topologies
├── 02_Paired_Visual_Dataset/
│   ├── schematic/                    # 158 engineering schematic renders (.png)
│   └── realistic/                    # 158 photorealistic overhead renders (.png)
├── 03_Ground_Truth_and_QA/
│   ├── ground_truth/                 # 158 deterministic reachability & state oracle files
│   └── questions/                    # 158 question suites (7,800 total evaluation pairs)
├── 04_Benchmark_Evaluations/
│   ├── lite_full_158.json            # Full-scale benchmark report (N = 158 topologies / 7,800 Qs)
│   ├── fair_comparison_20.json       # Controlled head-to-head comparison (N = 20 / 570 Qs)
│   ├── evaluation_results.json       # Latest consolidated evaluation metrics
│   └── model_responses.json          # Cached VLM responses for reproducible evaluation
└── 05_Source_Code_and_Docs/
    ├── src/
    │   ├── generator/                # Topology generation, switch logic & validation
    │   ├── renderer/                 # Paired schematic & realistic image renderers
    │   └── evaluation/               # Ground-truth oracle, question generator & VLM evaluator
    ├── config/                       # JSON schema definitions
    ├── tests/                        # Unit tests for switch logic & layouts
    ├── run_pipeline.py               # End-to-end pipeline runner
    └── requirements.txt              # Python dependencies
```

---

## 3. How to Execute the Project

### Step 1: Install Dependencies
Navigate to the source code directory and install the required Python packages:
```bash
cd 05_Source_Code_and_Docs
pip install -r requirements.txt
```

### Step 2: Run Unit Tests (Verify Switch & Layout Logic)
```bash
pytest tests/
```

### Step 3: Run End-to-End Dataset Generation Pipeline
Generates topologies, paired schematic/realistic PNGs, ground-truth annotations, and reasoning questions:
```bash
python run_pipeline.py
```

### Step 4: Run Multimodal AI Model Evaluation

#### A. Instant Reproducible Evaluation (Using Cached Responses — 0 API Calls)
Evaluates and compares `gemini-3.5-flash-lite` vs. `gemini-3.5-flash` on the 20-topology benchmark subset:
```bash
set RAILSWITCH_MODELS=gemini-3.5-flash-lite,gemini-3.5-flash
set RAILSWITCH_MAX_TOPOLOGIES=20
python src\evaluation\model_evaluator.py
```

#### B. Live Evaluation with a Gemini API Key
```bash
set GEMINI_API_KEY=YOUR_GEMINI_API_KEY
set RAILSWITCH_MODELS=gemini-3.5-flash-lite
set RAILSWITCH_MAX_TOPOLOGIES=158
python src\evaluation\model_evaluator.py
```

---

## 4.  Benchmark Results

### Controlled Model Comparison (`N = 20` Topologies, `570` Questions / Model)

Evaluated across `gemini-3.5-flash-lite`, `gemini-3.5-flash`, and `qwen/qwen3.8-27b`:

| Model | Overall Accuracy | Schematic Accuracy | Realistic Accuracy |
| :--- | :---: | :---: | :---: |
| **`gemini-3.5-flash-lite`** | **75.96%** (`433/570`) | **77.19%** (`220/285`) | **74.74%** (`213/285`) |
| **`gemini-3.5-flash`** | **75.61%** (`431/570`) | **80.35%** (`229/285`) | **70.88%** (`202/285`) |
| **`qwen/qwen3.8-27b`** | **65.96%** (`376/570`) | **67.37%** (`192/285`) | **64.56%** (`184/285`) |

> *Note: `gemini-3.5-flash` realistic score includes transient API rate-limit (`HTTP 429`) responses on two multi-switch cascade topologies (`rail_104_3sw_cascade_alternating`, `rail_104_3sw_cascade_diverted`).*

---

### Reasoning Breakdown by Question Type (`N = 20` Controlled Set)

| Question Category | `gemini-3.5-flash-lite` | `gemini-3.5-flash` | `qwen/qwen3.8-27b` |
| :--- | :---: | :---: | :---: |
| **Switch Count** | **97.50%** | **95.00%** | **92.50%** |
| **Route Count** | **87.50%** | **82.50%** | **92.50%** |
| **Switch Direction** | **86.32%** | **85.26%** | **63.16%** |
| **Route Connectivity** | **85.26%** | **82.11%** | **69.47%** |
| **Active Track** | **73.86%** | **71.59%** | **59.09%** |
| **Switch State** | **70.53%** | **74.74%** | **60.00%** |
| **Route Reasoning** | **51.25%** | **57.50%** | **50.00%** |