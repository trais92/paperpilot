"""Einstieg des gepackten Programms (PyInstaller, ADR 0013).

Ohne Argumente, also per Doppelklick, öffnet sich die Startseite im Browser. Mit Argumenten verhält
sich das Programm wie der Befehl `paperpilot` (z. B. `PaperPilot.exe demo`), das nutzt die CI als
Rauchtest. Bricht das Programm unerwartet ab, bleibt das Fenster offen, damit die Meldung lesbar ist.
"""

from __future__ import annotations

import sys
import traceback

from paperpilot_ops.cli import main


def launch(argv: list[str]) -> int:
    try:
        return main(argv or ["start"])
    except SystemExit as exc:  # argparse (--help, --version, falsche Argumente)
        return exc.code if isinstance(exc.code, int) else 0
    except Exception:
        traceback.print_exc()
        if not argv:  # nur beim Doppelklick warten, nie in Skripten oder der CI
            input("\nPaperPilot ist abgebrochen. Enter schließt das Fenster.")
        return 1


if __name__ == "__main__":
    raise SystemExit(launch(sys.argv[1:]))
