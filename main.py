
import utils.net
import utils.clients
import utils.http_session
import utils.transport
import utils.session
from ledger import Ledger
from agent import Agent
from budget import BudgetManager


AUTHORIZED_MICRODOLLARS = 1_000_000

def format_money(microdollars):
    if microdollars is None:
        return "-"
    dollars, remainder = divmod(microdollars, 1_000_000)
    return f"${dollars}.{remainder // 10_000:02d}"

def print_decision(decision):
    status, task = decision["status"], decision["task_name"]
    if status == "settled":
        print(f"SETTLED  {task} charged={format_money(decision['actual_microdollars'])}")
    elif status == "failed":
        print(f"FAILED   {task} reason={decision['reason']}")
    elif status == "rejected":
        print(f"REJECTED {task} reason={decision['reason']}")
    elif status == "duplicate":
        print(f"DUPLICATE {task} original={decision['original_status']}")
    else:
        print(f"INVALID  {task} reason={decision['reason']}")


def main():
    ledger = Ledger("spending.db", AUTHORIZED_MICRODOLLARS)
    agent = Agent(BudgetManager(ledger))
    requests = [
        ("summarize_document", "Concurrency bugs hide between check and update.", "demo-summary"),
        ("analyze_dataset", "8, 13, 21, 34", "demo-analysis"),
        ("fail_task", "release this reservation", "demo-failure"),
        ("generate_report", "November Build and Brew", "demo-report"),
        ("summarize_document", "This must not run twice.", "demo-summary"),
    ]
    print("AI Agent Spending Decisions\n" + "=" * 30)
    for task_name, payload, key in requests:
        print_decision(agent.run(task_name, payload, key))
    state = ledger.state()
    print("\nBudget Dashboard\n" + "=" * 30)
    print(f"Authorized:          {format_money(state['authorized'])}")
    print(f"Spent:               {format_money(state['spent'])}")
    print(f"Active reservations: {format_money(state['reserved'])}")
    print(f"Available:           {format_money(state['available'])}")
    print(f"Utilization:         {state['spent'] * 100 // state['authorized']}%")
    print("\nPersistent Ledger\n" + "=" * 30)
    for row in ledger.history():
        key, task, estimated, reserved, actual, status, _, error = row
        detail = f" error={error}" if error else ""
        print(f"{key}: {task} status={status} estimate={format_money(estimated)} "
              f"reserved={format_money(reserved)} actual={format_money(actual)}{detail}")

if __name__ == "__main__":
    main()


# def print_decision(decision):
#     status, task = decision["status"], decision["task_name"]
#     if status == "settled":
#         print(f"SETTLED  {task} charged={format_money(decision['actual_microdollars'])}")
#     elif status == "failed":
#         print(f"FAILED   {task} reason={decision['reason']}")
#     elif status == "rejected":
#         print(f"REJECTED {task} reason={decision['reason']}")
#     elif status == "duplicate":
#         print(f"DUPLICATE {task} original={decision['original_status']}")
#     else:
#         print(f"INVALID  {task} reason={decision['reason']}")

# def main():
#     ledger = Ledger("spending.db", AUTHORIZED_MICRODOLLARS)
#     agent = Agent(BudgetManager(ledger))
#     requests = [
#         ("summarize_document", "Concurrency bugs hide between check and update.", "demo-summary"),
#         ("analyze_dataset", "8, 13, 21, 34", "demo-analysis"),
#         ("fail_task", "release this reservation", "demo-failure"),
#         ("generate_report", "November Build and Brew", "demo-report"),
#         ("summarize_document", "This must not run twice.", "demo-summary"),
#     ]
#     print("AI Agent Spending Decisions\n" + "=" * 30)
#     for task_name, payload, key in requests:
#         print_decision(agent.run(task_name, payload, key))
#     state = ledger.state()
#     print("\nBudget Dashboard\n" + "=" * 30)
#     print(f"Authorized:          {format_money(state['authorized'])}")
#     print(f"Spent:               {format_money(state['spent'])}")
#     print(f"Active reservations: {format_money(state['reserved'])}")
#     print(f"Available:           {format_money(state['available'])}")
#     print(f"Utilization:         {state['spent'] * 100 // state['authorized']}%")
#     print("\nPersistent Ledger\n" + "=" * 30)
#     for row in ledger.history():
#         key, task, estimated, reserved, actual, status, _, error = row
#         detail = f" error={error}" if error else ""
#         print(f"{key}: {task} status={status} estimate={format_money(estimated)} "
#               f"reserved={format_money(reserved)} actual={format_money(actual)}{detail}")
   
# if __name__ == "__main__":
#     main()
