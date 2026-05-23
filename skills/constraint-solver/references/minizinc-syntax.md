# MiniZinc Language Reference

Quick reference for writing MiniZinc models. All syntax is MiniZinc 2.x compatible.

---

## File structure

```minizinc
% 1. Parameters (known data)
int: n = 8;
array[1..3] of int: weights = [2, 5, 1];

% 2. Decision variables (what the solver will determine)
array[1..n] of var 1..n: x;

% 3. Constraints
constraint alldifferent(x);

% 4. Objective
solve minimize sum(x);   % or: solve satisfy;

% 5. Output (what to print when a solution is found)
output ["Solution: ", show(x), "\n"];
```

---

## Parameters vs Variables

| Declaration | Meaning |
|---|---|
| `int: n = 10;` | Fixed integer parameter |
| `float: rate = 0.5;` | Fixed float |
| `bool: flag = true;` | Fixed boolean |
| `string: name = "A";` | Fixed string |
| `var int: x;` | Integer decision variable (unbounded — avoid this) |
| `var 0..100: x;` | Integer variable in range 0–100 |
| `var bool: b;` | Boolean decision variable |
| `var 1..n: x;` | Integer variable using parameter n |
| `array[1..n] of var 1..m: a;` | Array of integer variables |
| `array[1..n, 1..m] of var bool: grid;` | 2D boolean array |

**Always bound your variables.** Unbounded `var int` forces the solver to
search an infinite space, usually causing an immediate error.

---

## Arithmetic constraints

```minizinc
constraint x + y = z;
constraint x * 2 <= 10;
constraint x mod 3 = 0;
constraint x div 2 = 3;
constraint abs(x - y) <= 2;
constraint x = max(a, b);
constraint x = min(a, b);
```

---

## Boolean / logical constraints

```minizinc
constraint b1 /\ b2;          % AND
constraint b1 \/ b2;          % OR
constraint not b1;             % NOT
constraint b1 -> b2;           % implies
constraint b1 <-> b2;          % iff
constraint (x > 3) -> (y < 7); % conditional
```

---

## Global constraints (import automatically in MiniZinc stdlib)

### alldifferent — all values distinct
```minizinc
constraint alldifferent(array_of_vars);
% Example: no two values equal
constraint alldifferent([x[i] | i in 1..n]);
```

### cumulative — scheduling with resource capacity
```minizinc
% Tasks with start times, durations, resource requirements, capacity limit
constraint cumulative(start, duration, resource, capacity);
% start, duration, resource: arrays of var int  |  capacity: int
```

### circuit — Hamiltonian circuit (TSP)
```minizinc
% next[i] = j means "go from city i to city j"
constraint circuit(next);
```

### global_cardinality — count occurrences
```minizinc
% Each value cover[i] appears exactly count[i] times in x
constraint global_cardinality(x, cover, count);
```

### bin_packing_capa — bin packing
```minizinc
% bin[i] = which bin item i goes into; item weight w[i]; bin capacity cap
constraint bin_packing_capa(cap, bin, w);
```

### member — value in set/array
```minizinc
constraint member(arr, val);  % val must appear in arr
```

### count — count matching values
```minizinc
var int: n_ones;
constraint count(x, 1, n_ones);  % n_ones = number of 1s in x
```

### increasing / decreasing — ordering
```minizinc
constraint increasing(x);
constraint decreasing(x);
```

### lex_less / lex_lesseq — lexicographic ordering
```minizinc
constraint lex_less(row1, row2);
```

### table — allowed tuple combinations
```minizinc
% x must match one row in the table
array[1..3, 1..2] of int: allowed = [|1,2|2,3|3,1|];
constraint table([x, y], allowed);
```

---

## Array comprehensions

```minizinc
[expr | i in 1..n]                         % basic
[expr | i in 1..n where condition]         % filtered
[expr | i in 1..n, j in 1..m]             % nested (row-major)
sum([a[i] | i in 1..n])                    % sum
max([a[i] | i in 1..n])                    % max
min([a[i] | i in 1..n])                    % min
forall([c[i] | i in 1..n])                 % all constraints true
exists([c[i] | i in 1..n])                 % at least one true
```

---

## Sets

```minizinc
set of int: Days = 1..7;
var set of Days: working_days;
constraint card(working_days) = 3;   % exactly 3 elements
constraint 1 in working_days;        % Monday must be included
constraint Days subset working_days; % (rarely useful)
```

---

## Solve directives

```minizinc
solve satisfy;                    % find any solution
solve minimize cost;              % minimize variable/expression
solve maximize profit;            % maximize variable/expression

% With search annotation (optional, can speed up solving)
solve :: int_search(x, first_fail, indomain_min) satisfy;
```

Common search annotations:
- Variable selection: `first_fail` (smallest domain), `input_order`, `largest`
- Value selection: `indomain_min`, `indomain_max`, `indomain_random`

---

## Output block

```minizinc
output [
    "x = ", show(x), "\n",
    "cost = ", show(cost), "\n",
];

% Conditional output
output [
    if fix(x[i]) > 0 then "Item " ++ show(i) ++ " is selected\n" else "" endif
    | i in 1..n
];

% 2D grid output
output [
    show(grid[i,j]) ++ if j = n then "\n" else " " endif
    | i in 1..n, j in 1..n
];
```

---

## Common patterns

### N-Queens (n×n board)
```minizinc
int: n = 8;
array[1..n] of var 1..n: q;
constraint alldifferent(q);
constraint alldifferent([q[i] + i | i in 1..n]);
constraint alldifferent([q[i] - i | i in 1..n]);
solve satisfy;
output [show(q), "\n"];
```

### Nurse scheduling
```minizinc
int: nurses = 4; int: shifts = 5; int: max_shifts = 2;
array[1..nurses, 1..shifts] of var bool: works;
% Each shift needs exactly 1 nurse
constraint forall(s in 1..shifts)(
    sum(n in 1..nurses)(works[n,s]) = 1
);
% Each nurse works at most max_shifts
constraint forall(n in 1..nurses)(
    sum(s in 1..shifts)(works[n,s]) <= max_shifts
);
solve satisfy;
output [
    "Nurse " ++ show(n) ++ ": " ++
    concat([if fix(works[n,s]) then "S" ++ show(s) ++ " " else "" endif | s in 1..shifts]) ++ "\n"
    | n in 1..nurses
];
```

### Graph coloring
```minizinc
int: n_nodes = 5; int: n_colors = 3;
array[1..n_nodes] of var 1..n_colors: color;
% Edges that must have different colors (adjacency list)
array[1..6, 1..2] of int: edges = [|1,2|1,3|2,3|2,4|3,5|4,5|];
constraint forall(e in 1..6)(
    color[edges[e,1]] != color[edges[e,2]]
);
solve satisfy;
output ["Colors: ", show(color), "\n"];
```

### Bin packing (minimize number of bins)
```minizinc
int: n_items = 6;
int: bin_cap = 10;
array[1..n_items] of int: item_size = [3,5,2,4,6,1];
int: max_bins = n_items;  % upper bound
array[1..n_items] of var 1..max_bins: bin;
var 1..max_bins: n_bins;
constraint forall(i in 1..n_items)(bin[i] <= n_bins);
constraint bin_packing_capa(bin_cap, bin, item_size);
solve minimize n_bins;
output ["Bins used: ", show(n_bins), "\nAssignment: ", show(bin), "\n"];
```

### Job-shop scheduling
```minizinc
int: n_jobs = 3; int: n_machines = 3;
array[1..n_jobs, 1..n_machines] of int: duration = [|3,1,2|2,3,1|1,2,3|];
% start[j,m] = when job j starts on machine m
array[1..n_jobs, 1..n_machines] of var 0..20: start;
% Job ordering (each job's operations run in order)
constraint forall(j in 1..n_jobs, m in 1..n_machines-1)(
    start[j,m] + duration[j,m] <= start[j,m+1]
);
% Machine non-overlap (no two jobs on same machine at same time)
constraint forall(m in 1..n_machines)(
    cumulative(
        [start[j,m] | j in 1..n_jobs],
        [duration[j,m] | j in 1..n_jobs],
        [1 | j in 1..n_jobs],
        1
    )
);
var int: makespan = max(j in 1..n_jobs)(start[j,n_machines] + duration[j,n_machines]);
solve minimize makespan;
output ["Makespan: ", show(makespan), "\n"];
```

---

## Debugging tips

- **"variable has empty domain"**: a constraint is trivially unsatisfiable at
  model load time — check your bounds or fixed values
- **Slow or no solution**: tighten variable domains, add symmetry-breaking
  constraints (`x[1] <= x[2]`), switch solver
- **Wrong output**: use `fix(var)` in output only when you know the value is
  determined; otherwise use `show(var)`
- **Verify with small n**: test with n=2 or n=3 before scaling up
