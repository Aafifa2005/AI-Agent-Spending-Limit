from tasks import estimate_cost, execute_task, validate_task

class Agent:
    def __init__(self, budget_manager):
        self.budget_manager = budget_manager

    def run(self, task_name, payload, idempotency_key):
        try:
            if type(idempotency_key) is not str or not idempotency_key.strip():
                raise ValueError("idempotency key must be a non-empty string")
            validate_task(task_name, payload)
        except ValueError as error:
            return {"status": "invalid", "task_name": task_name,
                    "idempotency_key": idempotency_key, "reason": str(error)}
        decision = self.budget_manager.reserve(
            idempotency_key, task_name, estimate_cost(task_name)
        )
        if not decision["approved"]:
            if decision["reason"] == "duplicate":
                return {"status": "duplicate", "task_name": task_name,
                        "idempotency_key": idempotency_key,
                        "original_status": decision["existing_status"]}
            return {"status": "rejected", "task_name": task_name,
                    "idempotency_key": idempotency_key,
                    "reason": decision["reason"]}

        try:
            result, actual = execute_task(task_name, payload)
            self.budget_manager.settle(idempotency_key, actual, result)
            return {"status": "settled", "task_name": task_name,
                    "idempotency_key": idempotency_key, "result": result,
                    "actual_microdollars": actual}
        except Exception as error:
            try:
                self.budget_manager.release(idempotency_key, str(error))
            except Exception:
                pass
            return {"status": "failed", "task_name": task_name,
                    "idempotency_key": idempotency_key, "reason": str(error)}