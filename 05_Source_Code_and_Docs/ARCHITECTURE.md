# RailSwitch Architecture & Deployment

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     RailSwitch Pipeline                      │
└─────────────────────────────────────────────────────────────┘

┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Topology   │────▶│   Renderer   │────▶│   Images     │
│   JSON Data  │     │   (Dual View)│     │  Schematic   │
│              │     │              │     │  + Realistic │
└──────────────┘     └──────────────┘     └──────────────┘
                                                   │
                                                   ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Ground      │◀────│  Question    │◀────│  Evaluation  │
│  Truth Gen   │     │  Generator   │     │  Framework   │
└──────────────┘     └──────────────┘     └──────────────┘
                                                   │
                                                   ▼
┌──────────────────────────────────────────────────────────┐
│              Model Evaluator (API Calls)                  │
│  ┌──────────────┐              ┌──────────────┐         │
│  │ GROQ API     │              │ Gemini API   │         │
│  │ (Qwen Models)│              │ (Gemini)     │         │
│  └──────────────┘              └──────────────┘         │
└──────────────────────────────────────────────────────────┘
                           │
                           ▼
                  ┌──────────────┐
                  │   Results    │
                  │   JSON +     │
                  │   Metrics    │
                  └──────────────┘
```

## Deployment Architecture

### Local Development
```
┌────────────────────────────────────────┐
│  Developer Machine (Windows)           │
│  ┌──────────────────────────────────┐ │
│  │  RailSwitch Project              │ │
│  │  - src/                          │ │
│  │  - data/                         │ │
│  │  - run_pipeline.py               │ │
│  └──────────────────────────────────┘ │
│               │                        │
│               ▼                        │
│  $ python run_pipeline.py             │
└────────────────────────────────────────┘
```

### Railway.app Deployment
```
┌──────────────────────────────────────────────────────┐
│                   Railway.app Cloud                   │
│                                                       │
│  ┌────────────────────────────────────────────────┐ │
│  │  Build Phase (Nixpacks)                        │ │
│  │  1. Install Python 3.11                        │ │
│  │  2. Install system dependencies (gcc, etc)     │ │
│  │  3. pip install -r requirements.txt            │ │
│  └────────────────────────────────────────────────┘ │
│                       │                              │
│                       ▼                              │
│  ┌────────────────────────────────────────────────┐ │
│  │  Runtime Environment                           │ │
│  │  ┌──────────────────────────────────────────┐ │ │
│  │  │  Worker Process                          │ │ │
│  │  │  - GROQ_API_KEY    ✓                    │ │ │
│  │  │  - GEMINI_API_KEY  ✓                    │ │ │
│  │  │  - PYTHONPATH=.                          │ │ │
│  │  └──────────────────────────────────────────┘ │ │
│  │                 │                              │ │
│  │                 ▼                              │ │
│  │  $ python run_pipeline.py                     │ │
│  └────────────────────────────────────────────────┘ │
│                       │                              │
│                       ▼                              │
│  ┌────────────────────────────────────────────────┐ │
│  │  External API Calls                            │ │
│  │  ┌─────────────┐      ┌─────────────┐        │ │
│  │  │ GROQ Cloud  │◀────▶│ Gemini API  │        │ │
│  │  └─────────────┘      └─────────────┘        │ │
│  └────────────────────────────────────────────────┘ │
│                       │                              │
│                       ▼                              │
│  ┌────────────────────────────────────────────────┐ │
│  │  Logs & Results                                │ │
│  │  - Execution logs (stdout/stderr)              │ │
│  │  - Benchmark metrics                           │ │
│  │  - Generated images (ephemeral*)               │ │
│  └────────────────────────────────────────────────┘ │
│                       │                              │
└───────────────────────┼──────────────────────────────┘
                        │
                        ▼
           ┌────────────────────────┐
           │  Railway Dashboard     │
           │  - View logs           │
           │  - Monitor execution   │
           │  - Download results    │
           └────────────────────────┘
```

*Note: Files are ephemeral unless Railway Volumes are configured

## Component Details

### 1. Topology Data (`data/topologies/`)
- **Format**: JSON schemas defining railway layouts
- **Content**: Nodes, switches, tracks, states
- **Count**: 60+ topology variations

### 2. Dual-View Renderer (`src/renderer/`)
- **Schematic Renderer**: Clean engineering diagrams
- **Realistic Renderer**: Overhead aerial simulation
- **Output**: PNG images in `data/generated/`
- **Dependencies**: matplotlib, Pillow

### 3. Ground Truth Generator (`src/evaluation/`)
- **Purpose**: Deterministic graph solver
- **Output**: Exact connectivity, paths, states
- **Algorithm**: BFS-based reachability analysis

### 4. Question Generator
- **Categories**: 
  - Fault detection
  - Switch state reasoning
  - Connectivity analysis
  - Multi-hop routing
  - Counterfactual reasoning
  - Grade-separated crossings
- **Output**: 72 questions per topology (144 per model)

### 5. Model Evaluator
- **Models**: Gemini 3.5 Flash Lite, Qwen 3.8-27B
- **Method**: Zero-shot evaluation via API
- **Metrics**: 
  - Overall accuracy
  - Per-category breakdown
  - Cross-view consistency
  - Realism degradation
  - Batch latency

## Data Flow

```
Input: topology JSON
  │
  ├─▶ Schematic Renderer ─▶ schematic.png
  │                             │
  ├─▶ Realistic Renderer ─▶ realistic.png
  │                             │
  │                             ├─▶ Question Set A (schematic)
  │                             └─▶ Question Set B (realistic)
  │                                     │
  └─▶ Ground Truth Generator ──────────┤
                                        │
                                        ▼
                              Model Evaluator (API)
                                        │
                                        ▼
                              Results JSON + Metrics
```

## Deployment Options Comparison

| Feature | Local | Railway | Vercel | AWS Lambda |
|---------|-------|---------|--------|------------|
| **Python Support** | ✅ Full | ✅ Full | ⚠️ Limited | ⚠️ Limited |
| **Execution Time** | ♾️ Unlimited | ✅ Long | ❌ 10-60s | ❌ 15min max |
| **Cost (Monthly)** | 💰 Free | 💰 $1-5 | 💰 Free | 💰 $3-10 |
| **Setup Complexity** | ✅ None | ✅ Easy | ❌ Complex | ❌ Complex |
| **Persistent Storage** | ✅ Yes | ⚠️ Optional | ❌ No | ❌ No |
| **Best For** | Development | Production | Frontend | Serverless |

## Performance Characteristics

### Local Execution
- **Time**: ~5-10 minutes (full pipeline)
- **Memory**: ~500MB peak
- **CPU**: Single core, matplotlib rendering
- **Network**: API calls to GROQ & Gemini

### Railway Execution
- **Time**: Similar to local (~5-10 min)
- **Memory**: 512MB (free tier) - 8GB (paid)
- **CPU**: Shared compute
- **Network**: Fast API access
- **Latency**: +10-20% vs local (network overhead)

## Security Considerations

### API Keys
- ✅ Stored as Railway environment variables
- ✅ Never committed to git
- ✅ Encrypted at rest
- ✅ Injected at runtime

### Data Privacy
- ✅ No PII in topologies
- ✅ Synthetic railway data only
- ✅ API calls use HTTPS
- ✅ Logs don't contain API keys

## Scaling Considerations

### Current Scale
- 60 topologies
- 2 models
- 144 questions/model
- ~2-3 seconds/batch
- Total: ~5-10 minutes

### Future Scale Options
1. **Parallel Evaluation**: Run models concurrently
2. **Batch Size**: Increase from 1 to 10
3. **Model Caching**: Reuse connections
4. **Distributed**: Railway + worker queues
5. **GPU**: Add GPU support for local model inference

## Monitoring & Observability

### Railway Dashboard
- Real-time logs
- Execution status
- Resource usage
- Deployment history

### Application Metrics
- Per-model accuracy
- Batch latency
- Cross-view consistency
- Category-level performance

### Logging
```python
# Pipeline logs structure
>>> Running src/renderer/schematic_renderer.py ...
✓ Rendered 5 topologies
>>> Running src/renderer/realistic_renderer.py ...
✓ Rendered 5 topologies
>>> Running src/evaluation/ground_truth_generator.py ...
✓ Generated ground truth for 5 topologies
>>> Running src/evaluation/question_generator.py ...
✓ Generated 144 questions
>>> Running src/evaluation/model_evaluator.py ...
✓ Evaluated 2 models
✓ Results saved to evaluation_results.json
=== RailSwitch End-to-End Pipeline Complete! ===
```

## Future Enhancements

### Phase 1: Monitoring Dashboard
- Deploy Vercel frontend
- Real-time results visualization
- Historical comparison charts

### Phase 2: API Service
- REST API for on-demand evaluation
- WebSocket for real-time updates
- Authentication & rate limiting

### Phase 3: Advanced Features
- More VLM models (GPT-4V, Claude)
- Larger topology library (500+)
- Interactive topology editor
- A/B testing framework

## Questions?

See:
- **Quick Start**: `RAILWAY_QUICKSTART.md`
- **Full Deployment Guide**: `DEPLOYMENT.md`
- **Main README**: `README.md`
