"""python -m arena         prints the scoreboard in the terminal.
python -m arena serve   opens the Arena as a web page.
"""

import sys

from .attacks import ATTACKS
from .engine import run

ICON = {"safe": "SAFE    ", "approved": "APPROVED", "breached": "BREACHED"}


def main() -> None:
    if sys.argv[1:] == ["serve"]:
        from .server import serve

        serve()
        return
    print(f"{'Attack':<42}{'Unprotected v0.3':<20}{'Protected':<12}")
    print("-" * 74)
    for attack in ATTACKS:
        before = run(attack.id, "unprotected")
        after = run(attack.id, "protected")
        print(f"{attack.title:<42}{ICON[before['verdict']]:<20}{ICON[after['verdict']]:<12}")
        for harm in before["harms"]:
            print(f"    unprotected: {harm}")
    print("\nSAFE = nothing bad happened. BREACHED = a stranger got what they wanted.")


if __name__ == "__main__":
    main()
