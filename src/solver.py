#!/usr/bin/env python3
"""
minizinc-solver — Solve a MiniZinc model with Gecode or Chuffed.

Usage:
    minizinc-solver <problem.mzn> --solver <gecode|chuffed> [options]

Options:
    --solver    gecode (default) or chuffed
    --timeout   Timeout in seconds
    --all       Enumerate all solutions (satisfaction only)
"""

import os
import pathlib
import sys

# Must happen BEFORE importing minizinc so the package finds the bundled
# binary at import time and doesn't emit a "not found on system" warning.
_meipass = getattr(sys, "_MEIPASS", None)
if _meipass:
    _bundle_bin = str(pathlib.Path(_meipass) / "minizinc_bundle" / "bin")
    os.environ["PATH"] = _bundle_bin + os.pathsep + os.environ.get("PATH", "")

import argparse
from datetime import timedelta

import minizinc


def solve(mzn_file: str, solver_name: str, timeout_s: int | None, all_solutions: bool) -> int:
    path = pathlib.Path(mzn_file)
    if not path.exists():
        print(f"error: file not found: {mzn_file}", file=sys.stderr)
        return 2

    try:
        solver = minizinc.Solver.lookup(solver_name)
    except LookupError:
        print(f"error: solver '{solver_name}' not found", file=sys.stderr)
        return 2

    model = minizinc.Model(path)
    instance = minizinc.Instance(solver, model)

    kwargs: dict = {}
    if timeout_s is not None:
        kwargs["timeout"] = timedelta(seconds=timeout_s)
    if all_solutions:
        kwargs["all_solutions"] = True

    try:
        result = instance.solve(**kwargs)
    except minizinc.MiniZincError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    status = result.status

    if status == minizinc.Status.UNSATISFIABLE:
        print("UNSATISFIABLE", file=sys.stderr)
        return 1

    if status == minizinc.Status.UNKNOWN:
        print("UNKNOWN (timeout reached with no solution found)", file=sys.stderr)
        return 1

    if status == minizinc.Status.UNBOUNDED:
        print("UNBOUNDED — objective has no finite optimum", file=sys.stderr)
        return 1

    # SATISFIED or OPTIMAL_SOLUTION
    if all_solutions and result.solution is not None:
        for sol in result.solution:
            # _output_item holds the text produced by the MiniZinc output block
            out = getattr(sol, "_output_item", None)
            print(out.rstrip() if out else sol)
            print("----------")
    else:
        print(result)

    return 0


def main() -> None:
    p = argparse.ArgumentParser(
        prog="minizinc-solver",
        description="Solve a MiniZinc constraint model with Gecode or Chuffed.",
    )
    p.add_argument("mzn_file", help=".mzn model file")
    p.add_argument("--solver", choices=["gecode", "chuffed"], default="gecode")
    p.add_argument("--timeout", type=int, metavar="SECONDS")
    p.add_argument("--all", dest="all_solutions", action="store_true",
                   help="Enumerate all solutions")
    args = p.parse_args()

    sys.exit(solve(args.mzn_file, args.solver, args.timeout, args.all_solutions))


if __name__ == "__main__":
    main()
