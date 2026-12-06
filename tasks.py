TASKS = {
    "summarize_document": {"estimated_microdollars": 300_000, "actual_microdollars": 240_000},
    "analyze_dataset": {"estimated_microdollars": 350_000, "actual_microdollars": 310_000},
    "generate_report": {"estimated_microdollars": 500_000, "actual_microdollars": 450_000},
    "fail_task": {"estimated_microdollars": 200_000, "actual_microdollars": 0},
}

def validate_task(task_name, payload):
    if type(task_name) is not str or task_name not in TASKS:
        raise ValueError("unknown task")
    if type(payload) is not str or not payload.strip():
        raise ValueError("payload must be a non-empty string")
    if task_name == "analyze_dataset":
        try:
            values = [int(item.strip()) for item in payload.split(",")]
        except ValueError:
            raise ValueError("dataset must contain comma-separated integers") from None
        if not values:
            raise ValueError("dataset must contain at least one integer")

def estimate_cost(task_name):
    return TASKS[task_name]["estimated_microdollars"]

def execute_task(task_name, payload):
    validate_task(task_name, payload)
    if task_name == "summarize_document":
        result = "Summary: " + " ".join(payload.split()[:8])
    elif task_name == "analyze_dataset":
        values = [int(item.strip()) for item in payload.split(",")]
        result = (f"Analysis: count={len(values)} min={min(values)} "
                  f"max={max(values)} sum={sum(values)}")
    elif task_name == "generate_report":
        result = f"Report: {payload.strip()} | status=ready"
    else:
        raise RuntimeError("simulated task failure")
    return result, TASKS[task_name]["actual_microdollars"]

def test_failed_task_releases_its_reservation(tmp_path):
    ledger, _, agent = make_system(tmp_path, 500_000)
    outcome = agent.run("fail_task", "fail deterministically", "failure-1")
    assert outcome["status"] == "failed"
    assert ledger.state()["available"] == 500_000
    assert ledger.history()[0][5] == "released"