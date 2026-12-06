from agent import Agent
from budget import BudgetError, BudgetManager
from ledger import Ledger

def make_system(tmp_path, authorized=1_000_000):
    ledger = Ledger(tmp_path / "ledger.db", authorized)
    manager = BudgetManager(ledger)
    return ledger, manager, Agent(manager)

def test_success_settles_actual_cost_and_returns_unused_reservation(tmp_path):
    ledger, _, agent = make_system(tmp_path)
    outcome = agent.run("summarize_document", "one two three four five six seven eight nine", "summary-1")
    assert outcome["status"] == "settled"
    assert outcome["actual_microdollars"] == 240_000
    assert ledger.state() == {"authorized": 1_000_000, "spent": 240_000,
                              "reserved": 0, "available": 760_000}

def test_rejects_task_that_cannot_be_fully_reserved(tmp_path):
    ledger, _, agent = make_system(tmp_path, 200_000)
    outcome = agent.run("summarize_document", "small input", "too-costly")
    assert outcome["status"] == "rejected"
    assert outcome["reason"] == "insufficient_budget"
    assert ledger.state()["spent"] == ledger.state()["reserved"] == 0

def test_failed_task_releases_its_reservation(tmp_path):
    ledger, _, agent = make_system(tmp_path, 500_000)
    outcome = agent.run("fail_task", "fail deterministically", "failure-1")
    assert outcome["status"] == "failed"
    assert ledger.state()["available"] == 500_000
    assert ledger.history()[0][5] == "released"

def test_duplicate_idempotency_key_does_not_execute_or_charge_twice(tmp_path):
    ledger, _, agent = make_system(tmp_path)
    first = agent.run("summarize_document", "first payload", "same-key")
    second = agent.run("summarize_document", "second payload", "same-key")
    assert first["status"] == "settled"
    assert second["status"] == "duplicate"
    assert ledger.state()["spent"] == 240_000
    assert len(ledger.history()) == 1

def test_invalid_inputs_fail_without_financial_mutation(tmp_path):
    ledger, _, agent = make_system(tmp_path)
    outcomes = [agent.run("unknown", "payload", "invalid-1"),
                agent.run("summarize_document", "   ", "invalid-2"),
                agent.run("summarize_document", "payload", "")]
    assert all(item["status"] == "invalid" for item in outcomes)
    assert ledger.state()["spent"] == ledger.state()["reserved"] == 0
    assert ledger.history() == []

def assert_raises(exception_type, action):
    try:
        action()
    except exception_type:
        return
    raise AssertionError(f"expected {exception_type.__name__}")

def test_actual_cost_ceiling_and_one_time_release(tmp_path):
    ledger, manager, _ = make_system(tmp_path, 500_000)
    assert manager.reserve("manual-1", "manual", 100_000)["approved"] is True
    assert_raises(BudgetError, lambda: manager.settle("manual-1", 100_001, "too expensive"))
    assert ledger.state()["reserved"] == 100_000
    manager.release("manual-1", "cancelled")
    assert_raises(BudgetError, lambda: manager.release("manual-1", "second release"))
    assert ledger.state()["reserved"] == 0

def test_budget_invariant_holds_after_every_decision(tmp_path):
    ledger, _, agent = make_system(tmp_path)
    requests = [("summarize_document", "a useful document", "sequence-1"),
                ("analyze_dataset", "2, 3, 5, 8", "sequence-2"),
                ("generate_report", "too expensive now", "sequence-3")]
    for task_name, payload, key in requests:
        agent.run(task_name, payload, key)
        state = ledger.state()
        assert state["spent"] + state["reserved"] <= state["authorized"]
        assert state["available"] >= 0