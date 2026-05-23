---
name: constraint-solver
description: >
  This skill should be used when the user presents a problem that can be
  modeled as a constraint satisfaction or combinatorial optimization problem.
  Triggers on: "solve a scheduling problem", "find an assignment", "solve a
  combinatorics puzzle", "optimize subject to constraints", "model this in
  MiniZinc", "is this solvable?", or problems involving allocation, routing,
  graph coloring, covering, packing, bin packing, sequencing, timetabling,
  N-queens, Sudoku, nurse rostering, vehicle routing, or any problem with
  discrete variables and hard constraints.
version: 0.1.0
---

# Constraint Solver Skill

Translate a user's problem to MiniZinc, choose the right solver (Gecode or
Chuffed), run the `minizinc-solver` binary, and present the solution.

---

## Step 1 — Assess suitability

Before modeling, decide whether constraint programming is the right tool.

**Use this skill when the problem has:**
- A finite, discrete search space (integers, Booleans, enumerated types)
- Hard constraints that must all be satisfied
- Optionally, an objective to minimize or maximize
- No closed-form solution (not a simple arithmetic formula or linear algebra problem)

**Do NOT use this skill when:**
- The problem is continuous (use numerical methods / calculus)
- A simple formula or algorithm exists (e.g., "sort this list", "find the GCD")
- The user wants symbolic proof or theorem proving (different tool)
- The search space is astronomical with no constraint structure (no pruning possible)

If unsure, attempt to model it. If the model comes out trivially small or
obviously unbounded with no constraints, say so and suggest a better approach.

---

## Step 2 — Translate to MiniZinc

Write a complete `.mzn` model. For MiniZinc syntax, consult
`references/minizinc-syntax.md`.

**Modeling checklist:**
1. Declare decision variables with tight domains (tighter = faster)
2. Add all hard constraints using built-in globals where possible
   (`alldifferent`, `cumulative`, `circuit`, etc.)
3. If there is an objective, add `solve minimize <expr>;` or
   `solve maximize <expr>;`; otherwise use `solve satisfy;`
4. Add an `output` block so results are human-readable
5. Double-check: every variable appears in at least one constraint

**Example — 4-Queens:**
```minizinc
int: n = 4;
array[1..n] of var 1..n: q;
constraint alldifferent(q);
constraint alldifferent([q[i] + i | i in 1..n]);
constraint alldifferent([q[i] - i | i in 1..n]);
solve satisfy;
output ["Queens: ", show(q), "\n"];
```

---

## Step 3 — Choose the solver

| Problem type | Recommended solver | Reason |
|---|---|---|
| Optimization (minimize/maximize) | **gecode** | Strong LNS, branching heuristics |
| Scheduling, resource allocation | **gecode** | Cumulative / disjunctive constraints |
| Pure satisfaction, highly combinatorial | **chuffed** | Lazy clause learning (LCG) |
| Graph coloring, Latin squares | **chuffed** | LCG excels at symmetry-heavy CSPs |
| N-queens, Sudoku, puzzle solving | **chuffed** | Fast on pure SAT-like search |
| Mixed (satisfaction + light objective) | **gecode** | More predictable on mixed problems |

When in doubt: try **gecode** first. If it times out or struggles, retry with
**chuffed**.

---

## Step 4 — Run the solver

### 4a. Write model to a temp file

Save the MiniZinc model to a temporary file:

```bash
TMPFILE=$(mktemp /tmp/problem_XXXXXX.mzn)
cat > "$TMPFILE" << 'EOF'
<paste the .mzn content here>
EOF
```

### 4b. Locate the binary

The `minizinc-solver` binary lives at `bin/minizinc-solver` relative to this
plugin's root directory. Find the plugin root:

```bash
# The SKILL.md is at: <plugin_root>/skills/constraint-solver/SKILL.md
# So the binary is at:
PLUGIN_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SOLVER="$PLUGIN_ROOT/bin/minizinc-solver"
```

If the binary is missing, instruct the user:
> The solver binary has not been built yet. Run `./build.sh` from the plugin
> directory to download MiniZinc and build the binary (~50 MB, one-time).

### 4c. Invoke the solver

```bash
"$SOLVER" "$TMPFILE" --solver <gecode|chuffed> [--timeout 60]
```

| Flag | When to use |
|---|---|
| `--timeout 30` | Add for any problem that might take >10 s |
| `--all` | Only for satisfaction problems when user wants every solution |
| `--solver chuffed` | Per table in Step 3 |

Exit codes:
- `0` — solution found; output is the variable assignments
- `1` — UNSATISFIABLE (or no solutions exist); report this to the user
- `2` — model error or timeout without solution; show stderr to user

### 4d. Clean up

```bash
rm -f "$TMPFILE"
```

---

## Step 5 — Present the result

**On success (exit 0):**
- Show the variable assignments to the user as a
- Interpret the solution in terms of the original problem
  (e.g., "Nurse A works Monday and Wednesday")
- If the user asked to optimize, state the objective value achieved

**On UNSATISFIABLE (exit 1):**
- Clearly tell the user there is no solution
- Suggest relaxing constraints: which constraints to weaken or remove
- Example: "No valid schedule exists with the current constraints. Consider
  allowing nurses to work 3 shifts instead of 2."

**On error (exit 2):**
- Show the error output
- Check the model for: undeclared variables, wrong array bounds, syntax errors
- Fix and retry

---

## Additional Resources

- **`references/minizinc-syntax.md`** — Complete MiniZinc language reference:
  variable types, constraint globals, output syntax, common patterns
