# AI Agent With a Spending Limit

A local deterministic agent that enforces a hard $1.00 authorization with SQLite transactions. Financial guardrails live in transactional state, not prompts.

## Guarantees

- Spent plus active reservations never exceeds authorization.
- Work requires a successful reservation.
- Reservations settle or release once.
- Duplicate keys do not execute or charge twice.
- Failures release funds and actual cost cannot exceed reserved cost.
- Invalid input creates no financial mutation.

## Architecture

```text
main.py -> Agent -> deterministic tasks
                 -> BudgetManager -> Ledger -> spending.db
```

`BEGIN IMMEDIATE` starts the write transaction before the balance check, so competing writers evaluate committed state in turn.

## Cost Model

`$1.00 = 1,000,000 microdollars`. All calculations use integers.

## Setup

Prerequisites: Python 3.11+, Visual Studio Code, and the Python extension.

```text
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows PowerShell activation: `.venv\Scripts\Activate.ps1`.

## Verify

```text
python -m pytest -q
python main.py
```

Before the Secret Mission, expect seven passing tests. After adding `tests/test_concurrency.py`, expect eight. A fresh demo spends $0.55, releases one failure, rejects an unaffordable report, blocks a duplicate, and leaves $0.45.

## Deterministic Tasks

| Task | Reserved | Actual | Result |
|---|---:|---:|---|
| `summarize_document` | 300,000 | 240,000 | First eight words |
| `analyze_dataset` | 350,000 | 310,000 | Count, min, max, sum |
| `generate_report` | 500,000 | 450,000 | Fixed report status |
| `fail_task` | 200,000 | 0 | Controlled failure |

## Transactional State Machine

`request -> invalid | rejected | duplicate | reserved -> settled | released`

Only `reserved` can transition to `settled` or `released`.

## Concurrency Result

Two synchronized $0.35 requests against $0.50 reserve $0.70 with unsafe check then update. With the production transaction, one reserves $0.35 and the other sees $0.15 and is rejected.

## Trade-offs

SQLite's single-writer behavior suits this local control-plane demonstration but is not a distributed-database benchmark. Costs are educational simulations, not real token invoices. Reservation expiry and crash recovery remain follow-on work.

## Portfolio Talking Points

Explain estimation, reservation, execution, settlement, idempotency, the unsafe race, its atomic repair, and the deterministic evidence for every invariant.

## Extensions

Add a real LLM adapter behind the same boundary, hierarchical multi-agent budgets, structured observability, and reservation leases with reconciliation.

