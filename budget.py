class BudgetError(Exception):
    pass

class BudgetManager:
    def __init__(self, ledger):
        self.ledger = ledger

    @staticmethod
    def _positive_integer(value, label):
        if type(value) is not int or value <= 0:
            raise ValueError(f"{label} must be a positive integer")

    def reserve(self, idempotency_key, task_name, estimated_microdollars):
        if type(idempotency_key) is not str or not idempotency_key.strip():
            raise ValueError("idempotency key must be a non-empty string")
        if type(task_name) is not str or not task_name.strip():
            raise ValueError("task name must be a non-empty string")
        self._positive_integer(estimated_microdollars, "estimated cost")
        connection = self.ledger.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT status FROM task_runs WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if existing is not None:
                connection.commit()
                return {"approved": False, "reason": "duplicate",
                        "existing_status": existing[0]}
            state = self.ledger.state(connection)
            if estimated_microdollars > state["available"]:
                  connection.execute(
                    """INSERT INTO task_runs(
                        idempotency_key, task_name, estimated_microdollars,
                        reserved_microdollars, status, error
                    ) VALUES(?, ?, ?, 0, 'rejected', 'insufficient_budget')""",
                    (idempotency_key, task_name, estimated_microdollars),
                )
                  connection.commit()
                  return {"approved": False, "reason": "insufficient_budget"}
            connection.execute(
                """INSERT INTO task_runs(
                    idempotency_key, task_name, estimated_microdollars,
                    reserved_microdollars, status
                ) VALUES(?, ?, ?, ?, 'reserved')""",
                (idempotency_key, task_name, estimated_microdollars,
                 estimated_microdollars),
            )
            connection.commit()
            return {"approved": True,
                    "reserved_microdollars": estimated_microdollars}
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def settle(self, idempotency_key, actual_microdollars, result):
        if type(actual_microdollars) is not int or actual_microdollars < 0:
            raise ValueError("actual cost must be a non-negative integer")
        connection = self.ledger.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT reserved_microdollars, status FROM task_runs WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if row is None or row[1] != "reserved":
                raise BudgetError("reservation is missing or already finalized")
            if actual_microdollars > row[0]:
                raise BudgetError("actual cost cannot exceed reserved cost")
            cursor = connection.execute(
                """UPDATE task_runs SET actual_microdollars = ?, status = 'settled',
                    result = ?, updated_at = CURRENT_TIMESTAMP
                WHERE idempotency_key = ? AND status = 'reserved'""",
                (actual_microdollars, result, idempotency_key),
            )
            if cursor.rowcount != 1:
                raise BudgetError("reservation could not be settled")
            connection.commit()
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def release(self, idempotency_key, error):
        connection = self.ledger.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            cursor = connection.execute(
                """UPDATE task_runs SET actual_microdollars = 0, status = 'released',
                    error = ?, updated_at = CURRENT_TIMESTAMP
                WHERE idempotency_key = ? AND status = 'reserved'""",
                (error, idempotency_key),
            )
            if cursor.rowcount != 1:
                raise BudgetError("reservation is missing or already finalized")
            connection.commit()
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()