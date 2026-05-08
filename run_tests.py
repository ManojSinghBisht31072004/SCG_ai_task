import json
import os
import requests
from datetime import datetime
from test_cases import TEST_CASES
from validator import validate_response

BASE_URL     = "http://127.0.0.1:8000"
RESULTS_DIR  = "results"
RESULTS_FILE = f"{RESULTS_DIR}/test_results.json"
PROGRESS_FILE = f"{RESULTS_DIR}/progress.json"  # tracks where we stopped

os.makedirs(RESULTS_DIR, exist_ok=True)


def load_progress():
    """Load previously completed test results if they exist"""
    try:
        with open(PROGRESS_FILE, "r") as f:
            return json.load(f)
    except:
        return {}


def save_progress(completed: dict):
    """Save progress after each test so we can resume"""
    with open(PROGRESS_FILE, "w") as f:
        json.dump(completed, f, indent=2)


def run_all_tests():
    # ── Load previous progress ──
    completed = load_progress()

    if completed:
        print(f"\n[RESUME] Found {len(completed)} previously completed tests")
        print(f"[RESUME] Resuming from test {len(completed) + 1}...\n")
    else:
        print(f"\n[START] Starting fresh — 0 tests completed\n")

    passed = sum(1 for r in completed.values() if r["status"] == "pass")
    failed = sum(1 for r in completed.values() if r["status"] != "pass")

    print(f"{'='*62}")
    print(f"  Day 2 – Gemini  |  {len(TEST_CASES)} Test Cases")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*62}\n")

    for case in TEST_CASES:
        case_id = str(case["id"])

        # ── Skip already completed tests ──
        if case_id in completed:
            r = completed[case_id]
            tag = "✅ DONE" if r["status"] == "pass" else "❌ DONE"
            print(f"[{case['id']:02d}] {tag} (already completed) | {case['label']}")
            continue

        # ── Run the test ──
        try:
            resp = requests.post(
                f"{BASE_URL}/extract",
                json={"text": case["text"]},
                timeout=30
            )

            if resp.status_code == 200:
                data = resp.json()
                is_valid, err_msg = validate_response(data)

                if is_valid:
                    passed += 1
                    tag = "✅ PASS"
                else:
                    failed += 1
                    tag = "❌ FAIL"

                print(f"[{case['id']:02d}] {tag}  {case['label']}")
                print(f"      name={data.get('name')} | email={data.get('email')} | sentiment={data.get('sentiment')}")
                print()

                result = {
                    "id":           case["id"],
                    "label":        case["label"],
                    "input_sample": case["text"][:120],
                    "status":       "pass" if is_valid else "fail",
                    "output":       data,
                    "error":        None if is_valid else err_msg
                }

            else:
                failed += 1
                detail = resp.json().get("detail", "unknown")
                print(f"[{case['id']:02d}] ❌ FAIL  {case['label']} → HTTP {resp.status_code}\n")

                result = {
                    "id":           case["id"],
                    "label":        case["label"],
                    "input_sample": case["text"][:120],
                    "status":       "fail",
                    "output":       None,
                    "error":        f"HTTP {resp.status_code}: {detail}"
                }

        except Exception as exc:
            failed += 1
            print(f"[{case['id']:02d}] ❌ ERROR  {case['label']} → {exc}\n")
            result = {
                "id":           case["id"],
                "label":        case["label"],
                "input_sample": case["text"][:120],
                "status":       "error",
                "output":       None,
                "error":        str(exc)
            }

        # ── Save progress after every single test ──
        completed[case_id] = result
        save_progress(completed)

    # ── Final summary ──
    total        = len(TEST_CASES)
    success_rate = (passed / total) * 100
    target_met   = "✅ TARGET MET" if success_rate >= 95 else "❌ BELOW TARGET"

    print(f"\n{'='*62}")
    print(f"  FINAL SUMMARY")
    print(f"  Total        : {total}")
    print(f"  Passed       : {passed} ✅")
    print(f"  Failed       : {failed} ❌")
    print(f"  Success Rate : {success_rate:.1f}%  {target_met}")
    print(f"{'='*62}\n")

    # ── Save final report ──
    report = {
        "run_at":           datetime.now().isoformat(),
        "model":            "gemini-2.5-flash",
        "total":            total,
        "passed":           passed,
        "failed":           failed,
        "success_rate_pct": round(success_rate, 2),
        "results":          list(completed.values())
    }
    with open(RESULTS_FILE, "w") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"📄 Full results saved → {RESULTS_FILE}")


if __name__ == "__main__":
    run_all_tests()