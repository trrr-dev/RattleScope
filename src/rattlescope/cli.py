"""Command-line entry point for inspecting AnTT reports."""

import argparse
import sys
from pathlib import Path

from .antt import ReportError, load_report
from .compare import METRICS, compare_reports
from .render import render_comparison, render_error, render_import


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rattlescope", description="Inspecciona informes JSON de AnTT.")
    commands = parser.add_subparsers(dest="command", required=True)
    import_command = commands.add_parser("import", help="lee un informe AnTT FILE o DIR")
    import_command.add_argument("informe", type=Path, metavar="INFORME")
    compare_command = commands.add_parser("compare", help="compara dos informes AnTT")
    compare_command.add_argument("base", type=Path, metavar="BASE")
    compare_command.add_argument("candidate", type=Path, metavar="CANDIDATA")
    compare_command.add_argument("--metric", choices=METRICS, default="kernel")
    for command in (import_command, compare_command):
        command.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)

    try:
        if args.command == "import":
            text = render_import(load_report(args.informe), args.format)
        else:
            result = compare_reports(load_report(args.base), load_report(args.candidate), args.metric)
            text = render_comparison(result, args.format)
    except ReportError as exc:
        print(render_error(exc), file=sys.stderr)
        return 2
    if hasattr(sys.stdout, "buffer"):
        sys.stdout.buffer.write((text + "\n").encode("utf-8", errors="backslashreplace"))
    else:
        print(text)
    return 0
