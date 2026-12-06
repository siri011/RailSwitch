import base64
import io
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

PROJECT_FOLDER = Path(__file__).resolve().parents[2]
QUESTIONS_DIR = PROJECT_FOLDER / "data" / "annotations" / "questions"
TOPOLOGY_DIR = PROJECT_FOLDER / "data" / "annotations" / "topology"
SCHEMATIC_DIR = PROJECT_FOLDER / "data" / "generated" / "schematic"
REALISTIC_DIR = PROJECT_FOLDER / "data" / "generated" / "realistic"
RESPONSES_FILE = QUESTIONS_DIR / "model_responses.json"
RESULTS_FILE = QUESTIONS_DIR / "evaluation_results.json"

SYSTEM_PROMPT = (
    "You are evaluating a railway track image. Return ONLY a valid JSON object "
    "mapping each question_id (e.g. 'Q1') to its concise answer "
    "(booleans as true/false, track sequences as comma-separated IDs like 'T1,T2'). No markdown."
)


def normalize(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        cleaned = value.strip().lower().strip(".'\"")
        if cleaned in ("true", "yes"):
            return True
        if cleaned in ("false", "no"):
            return False
        if "," in cleaned:
            return ",".join(part.strip() for part in cleaned.split(",") if part.strip())
        return cleaned
    return value


def encode_img(image_path: Path) -> str:
    im = Image.open(image_path).convert("RGB")
    if im.width > 480:
        im = im.resize((480, int(im.height * 480 / im.width)), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=65, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def query_batch(image_path: Path, questions: list[dict], model: str) -> tuple[dict, float]:
    b64 = encode_img(image_path)
    q_lines = "\n".join(f"- {q['question_id']}: {q['question']}" for q in questions)
    prompt = f"{SYSTEM_PROMPT}\n\nQuestions:\n{q_lines}"

    for attempt in range(6):
        time.sleep(4.0); t0 = time.perf_counter()
        try:
            if model.startswith("gemini"):
                api_key = os.getenv("GEMINI_API_KEY", "").strip()
                if not api_key:
                    raise RuntimeError("GEMINI_API_KEY not set")
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                payload = {
                    "contents": [{
                        "parts": [
                            {"text": prompt},
                            {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
                        ]
                    }],
                    "generationConfig": {"temperature": 0.0},
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=90) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                raw = data["candidates"][0]["content"]["parts"][0]["text"]
            else:
                api_key = os.getenv("GROQ_API_KEY", "").strip()
                if not api_key:
                    raise RuntimeError("GROQ_API_KEY not set")
                url = "https://api.groq.com/openai/v1/chat/completions"
                payload = {
                    "model": model,
                    "temperature": 0.0,
                    "messages": [{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                        ],
                    }],
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}",
                        "User-Agent": "RailSwitch-Benchmark/1.0",
                    },
                )
                with urllib.request.urlopen(req, timeout=90) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                raw = data["choices"][0]["message"]["content"]

            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            match = re.search(r"\{[\s\S]*\}", raw)
            return json.loads(match.group(0) if match else raw), latency_ms
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 5:
                retry_hdr = exc.headers.get("Retry-After") if exc.headers else None
                wait_sec = (int(float(retry_hdr)) + 2) if retry_hdr else min(65, 12 * (attempt + 1))
                print(f"    [Rate limit 429 on {model}] Waiting {wait_sec}s before retry ({attempt + 1}/5)...")
                time.sleep(wait_sec)
                continue
            raise


def run_benchmark_evaluation():
    diff_map = {}
    for tf in TOPOLOGY_DIR.glob("*.json"):
        td = json.loads(tf.read_text(encoding="utf-8"))
        diff_map[td.get("topology_id", tf.stem)] = td.get("difficulty", "normal").lower()
    grouped = defaultdict(list)
    for qf in sorted(QUESTIONS_DIR.glob("*_questions.json")):
        tid = qf.name.replace("_questions.json", "")
        for item in json.loads(qf.read_text(encoding="utf-8")):
            item.setdefault("topology_id", tid)
            grouped[tid].append(item)

    max_topos = int(os.getenv("RAILSWITCH_MAX_TOPOLOGIES", "0"))
    if max_topos > 0:
        grouped = dict(list(grouped.items())[:max_topos])

    cache_store = {}
    if RESPONSES_FILE.exists():
        try:
            for r in json.loads(RESPONSES_FILE.read_text(encoding="utf-8")):
                ans = str(r.get("model_answer", ""))
                if ans and not ans.startswith("ERROR:"):
                    cache_store[(r["model"], r["topology_id"], r["image_type"], r["question_id"])] = ans
        except Exception:
            cache_store = {}

    models = [m.strip() for m in os.getenv("RAILSWITCH_MODELS", "gemini-3.5-flash-lite,qwen/qwen3.8-27b").split(",") if m.strip()]
    lock = threading.Lock()
    results = []
    latencies_by_model = defaultdict(list)

    def flush_cache():
        snapshot = [
            {"model": k[0], "topology_id": k[1], "image_type": k[2], "question_id": k[3], "model_answer": v}
            for k, v in cache_store.items()
        ]
        RESPONSES_FILE.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")

    def eval_single_model(model: str):
        print(f"=== Starting Parallel Evaluation: {model} ({len(grouped)} topologies) ===")
        pace = 4.5 if model.startswith("gemini") else 4.2
        last_call_ts = 0.0

        for idx, (tid, qs) in enumerate(grouped.items(), 1):
            for itype, img in [
                ("schematic", SCHEMATIC_DIR / f"{tid}_schematic.png"),
                ("realistic", REALISTIC_DIR / f"{tid}_realistic.png"),
            ]:
                if not img.exists():
                    continue
                with lock:
                    has_all = all((model, tid, itype, q["question_id"]) in cache_store for q in qs)
                    if has_all:
                        pmap = {q["question_id"]: cache_store[(model, tid, itype, q["question_id"])] for q in qs}
                if has_all:
                    lat_ms = 0.0
                    from_cache = True
                else:
                    from_cache = False
                    elapsed = time.perf_counter() - last_call_ts
                    if elapsed < pace:
                        time.sleep(pace - elapsed)
                    last_call_ts = time.perf_counter()
                    try:
                        pmap, lat_ms = query_batch(img, qs, model)
                        with lock:
                            latencies_by_model[model].append(lat_ms)
                    except Exception as exc:
                        pmap = {q["question_id"]: f"ERROR: {exc}" for q in qs}
                        lat_ms = 0.0

                correct_cnt = 0
                local_rows = []
                for q in qs:
                    qid, exp = q["question_id"], q["answer"]
                    val = pmap.get(qid, "")
                    pred = val if isinstance(val, bool) else str(val).strip()
                    st = "CORRECT" if normalize(pred) == normalize(exp) else "WRONG"
                    if st == "CORRECT":
                        correct_cnt += 1
                    local_rows.append({
                        "model": model,
                        "topology_id": tid,
                        "image_type": itype,
                        "question_id": qid,
                        "difficulty": diff_map.get(tid, "normal"),
                        "question_type": q["type"],
                        "question": q["question"],
                        "expected_answer": exp,
                        "model_answer": pred,
                        "status": st,
                        "batch_latency_ms": lat_ms,
                    })

                tag = "CACHED" if from_cache else f"{lat_ms}ms"
                print(f"  [{model}] [{idx}/{len(grouped)}] {tid} | {itype:9s} -> {correct_cnt}/{len(qs)} correct ({tag})")
                with lock:
                    results.extend(local_rows)
                    if not from_cache and correct_cnt > 0:
                        for row in local_rows:
                            cache_store[(model, tid, itype, row["question_id"])] = row["model_answer"]
                        flush_cache()

    with ThreadPoolExecutor(max_workers=1) as pool:
        list(pool.map(eval_single_model, models))

    with lock:
        flush_cache()

    def acc(rows):
        return round(sum(1 for r in rows if r["status"] == "CORRECT") / len(rows) * 100, 2) if rows else 0.0

    by_model = {}
    visual_degradation_failures = []

    for m in models:
        mr = [r for r in results if r["model"] == m]
        sr = [r for r in mr if r["image_type"] == "schematic"]
        rr = [r for r in mr if r["image_type"] == "realistic"]
        sm = {(r["topology_id"], r["question_id"]): r for r in sr}
        rm = {(r["topology_id"], r["question_id"]): r for r in rr}
        sh = set(sm) & set(rm)

        for k in sorted(sh):
            if sm[k]["status"] == "CORRECT" and rm[k]["status"] == "WRONG":
                visual_degradation_failures.append({
                    "model": m,
                    "topology_id": k[0],
                    "question_id": k[1],
                    "question_type": sm[k]["question_type"],
                    "question": sm[k]["question"],
                    "expected_answer": sm[k]["expected_answer"],
                    "schematic_answer": sm[k]["model_answer"],
                    "realistic_answer": rm[k]["model_answer"],
                })

        lats = latencies_by_model[m]
        by_model[m] = {
            "total_evaluated": len(mr),
            "overall_accuracy_percentage": acc(mr),
            "schematic_accuracy_percentage": acc(sr),
            "realistic_accuracy_percentage": acc(rr),
            "realism_accuracy_drop_percentage": round(acc(sr) - acc(rr), 2),
            "cross_representation_consistency_percentage": round(
                sum(1 for k in sh if normalize(sm[k]["model_answer"]) == normalize(rm[k]["model_answer"])) / len(sh) * 100, 2
            ) if sh else 0.0,
            "avg_batch_latency_ms": round(sum(lats) / len(lats), 1) if lats else 0.0,
            "accuracy_by_difficulty": {
                df: acc([r for r in mr if r.get("difficulty") == df])
                for df in ("normal", "medium", "high")
            },
            "accuracy_by_question_type": {
                qt: acc([r for r in mr if r["question_type"] == qt])
                for qt in sorted({r["question_type"] for r in mr})
            },
        }

    report = {
        "total_questions": len(results),
        "correct": sum(1 for r in results if r["status"] == "CORRECT"),
        "wrong": sum(1 for r in results if r["status"] != "CORRECT"),
        "unanswered": 0,
        "accuracy_percentage": acc(results),
        "summary_by_model": by_model,
        "visual_degradation_failure_cases": visual_degradation_failures,
        "results": results,
    }
    RESULTS_FILE.write_text(json.dumps(report, indent=4), encoding="utf-8")
    print("\n===== BENCHMARK EVALUATION SUMMARY =====\n" + json.dumps(by_model, indent=2))
    print(f"\nVisual Degradation Failure Cases (Schematic PASS -> Realistic FAIL): {len(visual_degradation_failures)}")
    print("Saved evaluation report to:", RESULTS_FILE)


if __name__ == "__main__":
    run_benchmark_evaluation()