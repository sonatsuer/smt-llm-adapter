#!/usr/bin/env python3
"""
Test suite for bin/minizinc-solver.

Run with:
    python3 tests/test_solver.py
    python3 -m pytest tests/test_solver.py  # if pytest is installed

Tests run against the compiled binary. If the binary is missing, all tests
fail immediately with instructions to run build.sh.
"""

import pathlib
import subprocess
import sys
import tempfile
import textwrap
import unittest

REPO_ROOT = pathlib.Path(__file__).parent.parent
BINARY = REPO_ROOT / "bin" / "minizinc-solver"


def run(mzn: str, *extra_args: str) -> subprocess.CompletedProcess:
    """Write mzn to a temp file, invoke the binary, return the result."""
    with tempfile.NamedTemporaryFile(suffix=".mzn", mode="w", delete=False) as f:
        f.write(textwrap.dedent(mzn))
        tmp = pathlib.Path(f.name)
    try:
        return subprocess.run(
            [str(BINARY), str(tmp), *extra_args],
            capture_output=True,
            text=True,
        )
    finally:
        tmp.unlink(missing_ok=True)


class BinaryCheck(unittest.TestCase):
    """Guard: fail fast with a helpful message if the binary is missing."""

    @classmethod
    def setUpClass(cls):
        if not BINARY.exists():
            print(
                f"\n{'='*60}\n"
                f"  Binary not found: {BINARY}\n\n"
                f"  Build it first by running:\n"
                f"    ./build.sh\n"
                f"{'='*60}\n",
                file=sys.stderr,
            )
            sys.exit(1)

    def test_binary_is_executable(self):
        result = subprocess.run(
            [str(BINARY), "--help"], capture_output=True, text=True
        )
        # --help exits 0 and prints usage
        self.assertEqual(result.returncode, 0)
        self.assertIn("gecode", result.stdout)
        self.assertIn("chuffed", result.stdout)


class TestGecode(unittest.TestCase):
    """Gecode solver tests."""

    def test_satisfy_returns_solution(self):
        r = run(
            """
            var 1..5: x;
            constraint x > 3;
            solve satisfy;
            output [show(x), "\\n"];
            """,
            "--solver", "gecode",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        value = int(r.stdout.strip())
        self.assertGreater(value, 3)

    def test_minimize(self):
        r = run(
            """
            var 1..10: x;
            constraint x >= 4;
            solve minimize x;
            output [show(x), "\\n"];
            """,
            "--solver", "gecode",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "4")

    def test_maximize(self):
        r = run(
            """
            var 1..10: x; var 1..10: y;
            constraint x + y <= 12;
            solve maximize x * y;
            output [show(x*y), "\\n"];
            """,
            "--solver", "gecode",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(int(r.stdout.strip()), 36)  # 6*6

    def test_alldifferent(self):
        r = run(
            """
            array[1..4] of var 1..4: x;
            include "alldifferent.mzn";
            constraint alldifferent(x);
            solve satisfy;
            output [show(x), "\\n"];
            """,
            "--solver", "gecode",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        vals = list(map(int, r.stdout.strip().strip("[]").split(",")))
        self.assertEqual(sorted(vals), [1, 2, 3, 4])

    def test_all_solutions(self):
        r = run(
            """
            var 1..3: x;
            constraint x > 1;
            solve satisfy;
            output [show(x), "\\n"];
            """,
            "--solver", "gecode",
            "--all",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        # Should find both x=2 and x=3
        lines = [l for l in r.stdout.splitlines() if l.strip().lstrip("-")]
        values = set(int(l.strip()) for l in lines if l.strip().isdigit())
        self.assertEqual(values, {2, 3})

    def test_timeout_flag_accepted(self):
        # A trivial model that finishes instantly — just checks the flag doesn't break anything
        r = run(
            """
            var 1..3: x;
            solve satisfy;
            output [show(x), "\\n"];
            """,
            "--solver", "gecode",
            "--timeout", "30",
        )
        self.assertEqual(r.returncode, 0, r.stderr)


class TestChuffed(unittest.TestCase):
    """Chuffed solver tests."""

    def test_satisfy_returns_solution(self):
        r = run(
            """
            var 1..5: x;
            constraint x > 3;
            solve satisfy;
            output [show(x), "\\n"];
            """,
            "--solver", "chuffed",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        value = int(r.stdout.strip())
        self.assertGreater(value, 3)

    def test_nqueens(self):
        """N-queens is the canonical Chuffed benchmark."""
        r = run(
            """
            int: n = 6;
            array[1..n] of var 1..n: q;
            include "alldifferent.mzn";
            constraint alldifferent(q);
            constraint alldifferent([q[i]+i | i in 1..n]);
            constraint alldifferent([q[i]-i | i in 1..n]);
            solve satisfy;
            output [show(q), "\\n"];
            """,
            "--solver", "chuffed",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        vals = list(map(int, r.stdout.strip().strip("[]").split(",")))
        self.assertEqual(len(vals), 6)
        self.assertEqual(len(set(vals)), 6)  # all different

    def test_all_solutions(self):
        r = run(
            """
            var 1..3: x;
            constraint x > 1;
            solve satisfy;
            output [show(x), "\\n"];
            """,
            "--solver", "chuffed",
            "--all",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [l for l in r.stdout.splitlines() if l.strip().lstrip("-")]
        values = set(int(l.strip()) for l in lines if l.strip().isdigit())
        self.assertEqual(values, {2, 3})


class TestUnsatisfiable(unittest.TestCase):
    """UNSAT cases must exit 1."""

    def _assert_unsat(self, mzn: str, solver: str):
        r = run(mzn, "--solver", solver)
        self.assertEqual(r.returncode, 1, f"expected exit 1, got {r.returncode}\nstdout: {r.stdout}\nstderr: {r.stderr}")
        self.assertIn("UNSATISFIABLE", r.stderr)

    def test_gecode_unsat(self):
        self._assert_unsat(
            "var 1..3: x; constraint x > 5; solve satisfy;",
            "gecode",
        )

    def test_chuffed_unsat(self):
        self._assert_unsat(
            "var 1..3: x; constraint x > 5; solve satisfy;",
            "chuffed",
        )

    def test_conflicting_constraints(self):
        self._assert_unsat(
            "var 1..10: x; constraint x > 7; constraint x < 3; solve satisfy;",
            "gecode",
        )


class TestErrors(unittest.TestCase):
    """Bad inputs must exit 2."""

    def test_missing_file(self):
        r = subprocess.run(
            [str(BINARY), "/tmp/does_not_exist_xyz.mzn", "--solver", "gecode"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("error", r.stderr.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
