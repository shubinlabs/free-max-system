import argparse
import json
from .router import route_task

def main():
    parser = argparse.ArgumentParser(description="FREE MAX local task router")
    parser.add_argument("task", nargs="?", help="Describe the task")
    parser.add_argument("--interactive", action="store_true", help="Enter a task interactively")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    args = parser.parse_args()
    task = args.task
    if args.interactive or not task:
        task = input("Describe your task: ").strip()
    result = route_task(task)
    payload = {
        "task": task,
        "category": result.category,
        "primary": result.primary,
        "fallback": result.fallback,
        "workflow": result.workflow,
        "verification": result.verification
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    print(f"\nFREE MAX route: {result.category.upper()}")
    print(f"Primary:  {result.primary}")
    print(f"Fallback: {result.fallback}")
    print("\nWorkflow:")
    for i, step in enumerate(result.workflow, 1):
        print(f"  {i}. {step}")
    print(f"\nVerification: {result.verification}\n")

if __name__ == "__main__":
    main()
