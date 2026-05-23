# smt-llm-adapter

A Claude Code plugin that lets Claude solve constraint satisfaction and
optimization problems by translating them to MiniZinc and running Gecode or
Chuffed — bundled into a single self-contained binary.

---

## What it does

When you describe a problem with discrete variables and hard constraints —
scheduling, assignment, graph coloring, packing, puzzles — Claude will:

1. Assess whether constraint programming is the right approach
2. Translate the problem to a MiniZinc model
3. Pick the best solver (Gecode for optimization, Chuffed for combinatorial SAT)
4. Run the solver and present the solution in plain English

---

## Setup

### 1. Build the solver binary (one time, ~2 min)

```bash
./build.sh
```

This downloads the MiniZinc 2.8.7 bundle (~50 MB) from GitHub releases,
extracts Gecode and Chuffed, and packages everything into a single
self-contained binary at `bin/minizinc-solver`.

Requirements: `curl`, `python3` (≥ 3.10)

### 2. Install the plugin in Claude Code

Open Claude Code and add this directory as a local plugin:

```
Settings → Plugins → Add local plugin → select this directory
```

Or from the command line:

```bash
claude --plugin-dir /path/to/smt-llm-adapter
```

---

## Usage

Just describe your problem to Claude. Examples that trigger the skill:

- *"Schedule 4 nurses over 6 shifts where each nurse works at most 2 shifts and each shift needs exactly one nurse"*
- *"Can you solve a 9x9 Sudoku? Here are the clues: ..."*
- *"I need to assign 5 tasks to 3 workers, minimizing total cost. The cost matrix is ..."*
- *"Is it possible to color this graph with 3 colors? Edges: (1,2), (1,3), (2,3), (2,4), (3,5)"*
- *"Find the optimal packing of items with weights [3,5,2,4,6] into bins of capacity 8"*

---

## Manual CLI usage

The binary can also be used directly:

```bash
# Solve with Gecode (good for optimization)
bin/minizinc-solver model.mzn --solver gecode

# Solve with Chuffed (good for combinatorial problems)
bin/minizinc-solver model.mzn --solver chuffed

# With a 30-second timeout
bin/minizinc-solver model.mzn --solver gecode --timeout 30

# Find all solutions
bin/minizinc-solver model.mzn --solver chuffed --all
```

Exit codes: `0` = solution found, `1` = unsatisfiable, `2` = error

---

## Project structure

```
smt-llm-adapter/
├── src/solver.py                        # CLI tool source (stdlib only)
├── solver.spec                          # PyInstaller spec
├── build.sh                             # Build script
├── bin/minizinc-solver                  # Built binary (gitignored)
├── skills/
│   └── constraint-solver/
│       ├── SKILL.md                     # Claude Code skill
│       └── references/
│           └── minizinc-syntax.md       # MiniZinc language reference
├── .claude-plugin                       # Plugin manifest
└── README.md
```

---

## Solver selection guide

| Problem type | Use |
|---|---|
| Minimize/maximize an objective | Gecode |
| Scheduling, resource allocation | Gecode |
| Graph coloring, N-queens, Sudoku | Chuffed |
| Pure satisfaction, combinatorial | Chuffed |
| Mixed / unsure | Gecode (try Chuffed if slow) |

---

## Rebuilding

```bash
# Rebuild with a different MiniZinc version
./build.sh --minizinc-ver 2.9.0

# Rebuild without re-downloading (faster)
./build.sh --skip-download
```
