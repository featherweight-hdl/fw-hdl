# Optimisation inside dv-solve: requirements from the design-space explorer

Status: requirements note (exploration phase 2, step 2.6, 2026-12-15).
Measurements: `explore/results/phase2.md` §2.3a-2.3c, §2.5; solver-loop
counters `explore/results/phase2/dvs26/measure.py` -> `measure.json`.

## 1. What the explorer does today

The explorer searches a space of RTL parameters (e.g. mulN: ARCH x
STAGES; axireg: three REG_TYPE settings) for "meets the target (period,
latency, throughput), then least area". dv-solve only satisfies, so the
phase-2 `solver` algorithm (`SolverLoop` in
`zuspec/synth/explore/study.py`) is an outer loop:

1. Build a fresh problem: one variable per parameter (index into its
   domain); every evaluated point excluded by a blocking constraint
   (`OR` of `!=`); points an additive area model *determines* to be worse
   than the best feasible area also excluded (bound computed in numpy);
   user preferences as soft constraints by priority.
2. `SolveCtx.solve(seed)`; the solution is synthesised (seconds).
3. Repeat until unsat.

Measured on replay (F2 ground truth, 20 seeds per case; `measure.json`):

| design (space) | runs | solve() calls / run | unsat ends | exclusions per call (median / max) | dv-solve time per call | numpy bound time |
|---|---|---|---|---|---|---|
| mulN (8) | 1120 | 5.2 | 34 (3 %) | 2 / 8 | 0.04 ms | 0.09 s total |
| axireg (26) | 360 | 16.4 | 3 (1 %) | 10 / 27 | 0.11 ms | 0.25 s total |

Findings that drive the requirements:

- **Solver time is negligible**: 0.1 ms per call against ~2.4 s per F2
  synthesis (phase2.md §2.4); four orders of magnitude. Speed is not the
  requirement; *expressiveness and incrementality* are, because spaces
  will grow (next: 144 configs per width, §2.5; phase 4 option trees,
  thousands) and the blocking set grows by one per evaluation.
- **The problem is rebuilt every round** (no incremental add / retract),
  so cost grows with the number of exclusions.
- **The bound lives outside the solver.** An in-solver linear area
  expression (`ite` sums, `BIN_SLE` bound) worked in a prototype, but
  the safe pruning rule ("prune only points whose one-hot vector lies in
  the row space of the measured ones") cannot be stated there, and the
  additive model misses ARCH x STAGES interactions: the loop stopped on
  unsat without the best in 1-4 % of runs (phase2.md §2.3c).
- **The objective is measured, not modelled.** Real area comes from
  tools. In-solver optimisation applies to *estimates* (a fitted model or
  a table) and to *preferences*, not to the measurement itself. The outer
  loop stays; dv-solve should make each round one call.
- `SolveCtx.optimize(obj_var, minimize, lo, hi)` exists: a Python binary
  search over `solve()` with `checkpoint()` / `restore()`. It optimises
  one variable, not an expression, and keeps no learnt clauses between
  probes.

## 2. What dv-solve should offer

### R1. Objective declaration

- `add_objective(expr, minimize=True, priority=0)` over any bit-vector
  expression (signed/unsigned), several objectives allowed.
- Combination modes: **lexicographic** (priority order: "meet timing
  slack estimate, then area estimate, then departure from preference"),
  **box** (each optimised independently, one call), **Pareto** (R4).
- Tables as first-class expressions: `table(var_tuple -> value)` lowered
  to `ite` chains or a lookup encoding, so a fitted estimator with
  interaction terms (pairwise table per interacting pair) is an
  expression. This answers the open question in exploration.md §7 (how a
  non-linear fitted model is encoded in bit-vector arithmetic).

### R2. Single-objective algorithm: bound tightening with clause reuse

- **Linear SAT-UNSAT search** (find a model, add `obj < value`, repeat)
  and **binary search on the objective**, both *inside* one incremental
  SAT instance: bounds added under assumptions / activation literals, so
  learnt clauses survive between probes (Eén & Sörensson 2003
  incremental SAT; Nadel & Ryvchin 2016 OBV-BS for bit-vector
  optimisation, bit-by-bit from the MSB).
- Default: OBV-BS-style MSB-first for bit-vector objectives (one SAT call
  per objective bit); linear search when a good first model is likely.
- Returns the optimum and a proof of optimality (final unsat), or the
  best-so-far on a conflict / time limit (anytime).

### R3. Soft constraints as weighted MaxSAT

Today soft constraints are relaxed by priority on conflict. The plan
(exploration.md §7, Phase 2) wants "meets the target with the least
departure from preference" and "among candidates in one noise band,
prefer the one satisfying more soft constraints". That is:

- **Lexicographic / weighted partial MaxSAT** over the soft set:
  priorities as lexicographic levels (Marques-Silva et al. 2011,
  Boolean lexicographic optimisation), weights within a level.
- Algorithms: core-guided OLL / RC2 (Ignatiev, Morgado, Marques-Silva
  2019) for few violated softs (the usual case: users state mostly
  satisfiable preferences); linear SAT-UNSAT with a totalizer encoding
  (Bailleux & Boufkhad 2003) as the fallback. Fu-Malik (2006) is the
  simplest correct core-guided start if RC2 is too much.
- Return which softs were dropped (the correction set): the explorer
  reports it to the user as "what we gave up to meet the target".
  (`arrange.py` already computes correction sets for its own use.)

### R4. Multi-objective: Pareto enumeration

- `pareto(objectives)` iterator: each call returns the next Pareto-
  optimal model, blocking its dominated region (the guided improvement
  algorithm, Rayside et al. 2009; Z3 `Optimize` pareto mode).
- Use: enumerate the *estimated* area/slack/latency front so the
  explorer synthesises only front candidates.

### R5. Incremental problem editing

- Add and retract constraints between solves without rebuild: `push()` /
  `pop()` scopes, or named activation literals (`add_constraint(e,
  group=g)`; `disable(g)`). Blocking clauses from evaluations are
  permanent; bounds from a fitted model are retracted when the model is
  refitted.
- Checkpoint/restore exists; it must keep learnt clauses that do not
  depend on retracted groups.

### R6. Diverse k-best and spread sampling under a bound

- `solve_n` exists (independent solves). Add: k distinct models within
  `obj <= best + margin`, spread across the space (dv-solve's spread
  sampling), so the explorer can batch k evaluations in parallel and
  prune only with a margin (the 2.3c fix for the additive-model misses).

## 3. API the explorer would call

```python
ctx = SolveCtx(buf)                       # vars = parameter indices
est = ctx.table_expr((arch, stages), est_area_table)   # R1, fitted model
ctx.add_objective(est, minimize=True, priority=0)      # R1
ctx.add_objective(ctx.soft_violations(), minimize=True, priority=1)  # R3
for p in evaluated:
    ctx.add_constraint(block(p))                       # R5, permanent
with ctx.scope():                                      # R5, retractable
    ctx.add_constraint(est <= best_area + margin)
    res = ctx.optimize(seed=s, timeout_ms=100)         # R2, lexicographic
    # res.status: OPTIMAL | SAT_BEST_SO_FAR | UNSAT
    # res.values, res.objective_values, res.dropped_softs (R3)
cands = ctx.sample_k(k=4, bound=est <= best_area + margin)   # R6
for model in ctx.pareto([est_area, -est_slack]):       # R4
    ...
```

One call per round replaces today's rebuild + numpy bound + single solve.

## 4. Prior art

- Bjørner, Phan, Fleckenstein, "νZ - An Optimizing SMT Solver", TACAS
  2015 (Z3 `Optimize`: lexicographic, box, Pareto; MaxRes for soft
  constraints).
- Sebastiani, Trentin, "OptiMathSAT: A Tool for Optimization Modulo
  Theories", CAV 2015; Sebastiani, Tomasi, "Optimization Modulo Theories
  with Linear Rational Costs", ACM TOCL 16(2), 2015.
- Nadel, Ryvchin, "Bit-Vector Optimization", TACAS 2016 (OBV-BS).
- Eén, Sörensson, "Temporal Induction by Incremental SAT Solving",
  BMC 2003 (assumptions; clause reuse across calls).
- Ignatiev, Morgado, Marques-Silva, "RC2: an Efficient MaxSAT Solver",
  JSAT 11, 2019; Fu, Malik, "On Solving the Partial MAX-SAT Problem",
  SAT 2006; Davies, Bacchus, "Solving MAXSAT by Solving a Sequence of
  Simpler SAT Instances" (MaxHS), CP 2011.
- Marques-Silva, Argelich, Graça, Lynce, "Boolean lexicographic
  optimization: algorithms & applications", AMAI 62, 2011.
- Bailleux, Boufkhad, "Efficient CNF Encoding of Boolean Cardinality
  Constraints", CP 2003 (totalizer).
- Rayside, Estler, Jackson, "The Guided Improvement Algorithm for Exact,
  General-Purpose, Many-Objective Combinatorial Optimization", MIT
  CSAIL technical report, 2009.
- IEEE 1800-2017 §18.5.14 (SystemVerilog `soft` constraints, priority by
  order), the semantics dv-solve's soft constraints follow today.

## 5. Order of work (suggested)

R5 (incremental editing) and R1 (objective + tables) first: they remove
the rebuild and move the bound inside. Then R2 (OBV-BS) and R3
(lexicographic MaxSAT with dropped-soft report). R4 and R6 when the
enlarged mulN space (144 configs per width) or phase-4 option trees make
front enumeration and batched sampling pay. None of this changes the
explorer's outer loop over measured results; it makes each round one
solver call and makes the margin-pruning fix expressible.
