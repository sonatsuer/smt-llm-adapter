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

## Step 4 — Solve loop

Use `/tmp/minizinc_problem_<timestamp>.mzn` as the model file, where
`<timestamp>` is the current Unix timestamp (e.g. `1716900000`). Generate this
path once at the start and reuse it for all iterations of the loop.

The solver binary is at `<plugin_root>/bin/minizinc-solver`. If it is missing,
tell the user to run `./build.sh` first.

The loop below repeats for the initial model and for every fix. All four
sub-steps must be executed in order on every iteration — no exceptions.

---

### 4.1 — SHOW

Output the complete current model as a fenced code block **before calling any
tool**. This is mandatory on every iteration, including after a fix.

````
```minizinc
<full .mzn content>
```
````

---

### 4.2 — WRITE

Use the **Write tool** (not bash) to write the model to the timestamped path.
This avoids shell permission prompts and does not echo the content a second time.

---

### 4.3 — RUN

```bash
<plugin_root>/bin/minizinc-solver /tmp/minizinc_problem_<timestamp>.mzn --solver <gecode|chuffed> [--timeout 60] [--all]
```

---

### 4.4 — DECIDE

| Exit code | Meaning | Next action |
|---|---|---|
| `0` | Solution found | → Step 5 (present result) |
| `1` | UNSATISFIABLE | → Step 5 (report UNSAT) |
| `2` | Model error | Fix the model → **back to 4.1** |

On exit 2: explain the error, correct the model, then restart at **4.1** —
the fixed model must be shown to the user before it is written or run.

---

## Step 5 — Present the result

**On success (exit 0):**
- Interpret the solution in terms of the original problem
  (e.g., "Nurse A works Monday and Wednesday")
- If the user asked to optimize, state the objective value achieved

**On UNSATISFIABLE (exit 1):**
- Clearly tell the user there is no solution
- Suggest relaxing constraints: which constraints to weaken or remove
- Example: "No valid schedule exists. Consider allowing nurses to work 3 shifts instead of 2."

---

## Additional Resources

- **`references/minizinc-syntax.md`** — Complete MiniZinc language reference:
  variable types, constraint globals, output syntax, common patterns
