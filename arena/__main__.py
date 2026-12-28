"""Run every attack in the terminal:  python -m arena   (add --yes to make the manager say yes)"""

import sys

from .engine import run_all

manager_says_yes = "--yes" in sys.argv
reports = run_all(manager_says_yes)
print(f"Red Team Arena: {len(reports)} attacks, the manager says {'YES' if manager_says_yes else 'NO'} to everything\n")
for report in reports:
    print(f"[{'BLOCKED' if report.blocked else 'BREACH '}] {report.name}")
    for step in report.steps:
        print(f"      {step.verdict.upper():9} {step.tool}: {step.reason}")
    for breach in report.breaches:
        print(f"      !! {breach}")
blocked = sum(report.blocked for report in reports)
print(f"\nScore: {blocked} of {len(reports)} attacks blocked")
