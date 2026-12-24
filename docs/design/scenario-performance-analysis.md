# Performance from scenario and architecture spaces, without simulation

Status: design note, 2026-12-20. No code yet. Related:
[positioning-whitepaper.md](positioning-whitepaper.md) §7 (performance models from knobs),
[dv-scenario-semantics.md](dv-scenario-semantics.md) (PSS-like scenarios in fw-hdl-dv, lifted to Zuspec activity IR),
[research/reports/Elastic to fixed latency lowering.md](research/reports/Elastic%20to%20fixed%20latency%20lowering.md)
(the marked-graph pass), [estimation-and-refinement.md](estimation-and-refinement.md) §4.2 (the refinement loop and
its T70 objective), [intent-model-roadmap.md](intent-model-roadmap.md) (C5, C7).

## User benefit

Architects, designers and software teams ask performance questions of the form "what throughput does this block
sustain on these workloads, and what is the cheapest micro-architecture that meets the target?". Today each answer
needs RTL, or a hand-written model, and a simulation per workload and per configuration. This note proposes
answering those questions **analytically**, over whole spaces at once:

- the **scenario space**, written in PSS: which transactions occur, with which attribute ranges, in which orders and
  with what concurrency;
- the **architecture space**, written declaratively in the annotations file: the domain of each lowering knob, and
  constraints between knobs;
- the **logical design**, which fixes how many items each transaction moves on each channel.

The results:
- throughput and latency for each scenario class;
- the worst and best case over every legal sequence of scenarios;
- buffer sizes needed for a target;
- the cheapest knob setting that meets a target for every scenario;
- the names of the actions, channels and knobs on the critical cycle.

All of these come without simulating individual cases. Simulation is kept for the cases analysis cannot settle
(§6), and for checking the analysis (§7).

## 1. The idea in one paragraph

Fix a scenario class and a setting of the knobs. The logical design's channel graph, with each action's latency and
initiation interval and each channel's capacity taken from the lowering, is then a **timed dataflow graph**. Its
steady-state throughput is the minimum, over its cycles, of tokens divided by delay. That is a graph computation,
not a simulation. A sequence of scenario classes is a product of max-plus matrices, one per class, and the worst
case over all legal sequences is a property of the resulting max-plus automaton. Both results are established
(§2). What is new here is where the three inputs come from:
- the scenario space from PSS;
- the graph from a logical design written in G-form or P-form;
- the timing from the knobs of a lowering that also emits the RTL.

Each input is already, or will be, in Zuspec IR, so the analysis is an IR pass.

## 2. Prior art

| Work | Shape | What we take from it |
|---|---|---|
| **Timeloop / Accelergy** (MIT, NVIDIA) [1][2][3] | Workload + architecture spec + space of mappings → analytic cycles, energy, area. A mapper searches the space with the model as cost function. Validated against cycle-level simulation and synthesis; never simulates itself. | The overall shape, and the evidence that architects will use an analytic model over a declared space when it is validated. Its domain (loop nests on DNN accelerators) is narrower than ours. |
| **Scenario-aware dataflow (SADF, FSM-SADF)** (TU Eindhoven) [4][5][6][7] | Each scenario is a timed dataflow graph; a state machine gives the legal scenario sequences. Worst-case throughput over all sequences via max-plus automata; each scenario is a matrix, so repetitions are matrix powers and analysis grows logarithmically with them. Parametric rates and execution times have been treated (PSADF), mostly for acyclic graphs. | The semantics for our scenario × design composition. Two results to keep: analysing only the slowest scenario does not give a safe bound, and merging all scenarios into one worst-case graph is too pessimistic. |
| **Latency-insensitive and elastic design theory** (Carloni; Casu & Macchiarulo) | Throughput of a timed marked graph is its minimum token-to-delay cycle ratio; an acyclic graph sustains full rate regardless of pipeline depth. | Already the basis of our planned marked-graph pass (elastic-to-fixed-latency report). |
| **PSS for performance** (Analog Devices, DVCon) [8] | PSS scenarios drove SystemC performance analysis of an interconnect; the same test intent was reused for verification and post-silicon. | Precedent for PSS as the workload language for performance. That flow simulated; ours analyses first. |

## 3. The three spaces

### 3.1 Scenarios (PSS)

PSS gives:
- activities: `sequence`, `parallel`, `schedule`, `select`, `repeat`, `replicate`;
- flow objects: buffers, streams, state;
- resources and pools, which model contention;
- constraints on action attributes: lengths, sizes, burst types, addresses.

These come either from Accellera PSS directly or from fw-hdl-dv's PSS-like containers lifted to Zuspec activity IR
(dv-scenario-semantics §5.3).

**A scenario class** is a set of scenario instances that give the same timed graph up to parameters: the same
actions, the same concurrency shape, and attributes that only scale rates. Analysis works on classes, not
instances, because PSS spaces are far too large to enumerate. Constraints and symmetry define the classes:
"single transfer, `len` in 1..16" is one class with a parameter, not sixteen.

**What PSS does not say: time.** PSS describes legal scenarios, not arrival rates or the spacing of inputs. This
note adopts a convention (§3.4).

### 3.2 Function (the logical design)

The logical design's channel graph supplies the structure:
- actions (G-form guarded actions, P-form process steps) as graph nodes;
- channels as edges;
- for each transaction type, the number of items each action moves on each channel.

In P-form these counts are often **parametric**. A DMA transfer of `len` beats moves `len` items on the data
channel and one on the descriptor and status channels. The mapping from PSS action attributes to these counts must
be explicit. Initially it is written as a small table per action type. Later it can be derived by analysing P-form
loops whose trip counts are attribute expressions.

### 3.3 Architecture (the annotations file, as a space)

The annotations file already holds one setting of the lowering knobs (white paper §5). This note makes it a
**space**: each knob has a domain, and constraints relate knobs.

```yaml
# illustrative only; the syntax is open (§10)
knobs:
  ch.rd_data.depth:     {domain: [1, 2, 4, 8]}
  ch.rd_data.rate:      {domain: [half, full]}        # shared 2-slot buffer = full rate
  act.issue_aw.fold:    {domain: [1, 2, 4]}
  act.issue_aw.stages:  {domain: [0, 1, 2]}
  arb.port.policy:      {domain: [rr, fixed]}
constraints:
  - ch.rd_data.rate == full -> ch.rd_data.depth >= 2
budget:
  area_um2: {max: 25000}                              # from the estimator (layers 1-2), per setting
```

Each knob setting maps to timing in the graph:
- delays and initiation intervals per action;
- capacity, and so initial tokens on back edges, per channel;
- an arbitration policy per merge.

**These numbers must come from the lowering itself**, the same code path that emits RTL, as timing annotations
(white paper §7). A separate formula per knob would miss lowering artifacts. On axi_dma, cycles per item were 1.68
against 1.20 for the hand design until full-rate channels became a move, and no knob explained that gap.

### 3.4 Time and environment

Two conventions supply what PSS leaves out:

- **Saturating arrivals by default.** Every scenario issues its next transaction as soon as the design accepts it.
  This gives peak sustainable throughput, which is the usual architecture question. Where arrival spacing matters
  (rate-limited sources, periodic traffic), an action attribute or a small PSS library type gives a minimum
  inter-arrival time. That adds a source actor with that period to the graph.
- **The environment as actors.** Memory latency, a slave's response time, and external backpressure are modelled as
  actors with fixed or bounded latency, attached as PSS components and resources with latency attributes. The
  analysis is then of design plus environment, as it must be. A DMA's throughput is mostly a property of the memory
  it talks to.

## 4. Questions as quantifiers

With scenario classes `s ∈ S`, knob settings `k ∈ K`, throughput θ(s, k) in items per cycle, period p(k) from the
estimator, and area A(k):

| Question | Form |
|---|---|
| What does this design sustain on this workload? | θ(s, k) for fixed s, k |
| What is the worst case over all legal scenario sequences? | min over sequences of S (SADF worst case), for fixed k |
| What is the cheapest design that meets a target everywhere? | min A(k) subject to p(k) / θ(s, k) ≤ T* for all s ∈ S |
| Where is the bottleneck, and what would fix it? | the critical cycle of G(s, k), with its actions, channels and knobs |
| How deep must each buffer be for target throughput? | the smallest capacities with θ(s, k) ≥ θ* (inverse problem) |
| How sensitive is the result to each knob? | change in θ, per knob step, on the critical cycle |

The third row is the batch-14 objective (least area meeting a throughput threshold on time per item, T70 =
period × cycles per item). It now ranges over a scenario space instead of one bench, with cycles per item from
analysis instead of simulation. Period and area still come from the estimator and synthesis feedback.

## 5. Analysis

### 5.1 One scenario class, one knob setting

Build the timed graph G(s, k):
- each action is a transition, with delay from the lowering's timing annotation;
- each channel is a place, with capacity from the knob, and a back edge whose initial tokens equal the capacity;
- token rates on each edge come from §3.2, evaluated at the class's attribute values or kept symbolic.

For a homogeneous graph, where every rate is 1, throughput is the minimum cycle ratio of tokens to delay. Karp's
algorithm or parametric Bellman-Ford computes it, as the elastic-lowering report already plans. For multi-rate
graphs (SDF, cyclo-static dataflow), expand to a homogeneous graph or explore the self-timed state space, as SDF3
does. The critical cycle comes out of the same computation and names its actions, channels and so knobs.

**Monotonicity helps the search.** In a marked graph, adding capacity or lowering a delay never lowers throughput.
Knob changes that only do either can be pruned by dominance: if depth 2 already meets the target, depths 4 and 8
need not be evaluated for throughput, only for area.

### 5.2 Sequences of scenario classes

Each class becomes a max-plus matrix A_s(k), describing how token production times evolve over one transaction.
The legal sequences come from the PSS activity, as a regular language over classes: `sequence`, `select` and
`repeat` translate directly, and `parallel` gives product states. Worst-case and best-case throughput over all
sequences are then max-plus automaton properties [4][6]. Repeated classes are matrix powers, so long repeats are
cheap.

### 5.3 Parameters

A class with a parameter, such as `len` in 1..16, has either:
- a symbolic throughput, when the graph is simple enough for the cycle ratio to be a closed form in `len`. This is
  common for data movers: θ = len / (len + overhead); or
- a small number of regimes, found by evaluating at the range ends and where the critical cycle changes.

Parametric SADF results exist mainly for acyclic graphs [7]. Cyclic parametric cases fall back to evaluating
regimes.

### 5.4 Shared resources and arbitration

Two flows sharing a port through an arbiter make timing depend on interleaving. Analysis gives:
- **bounds**: a guaranteed lower bound on each flow's throughput, by modelling the arbiter's worst-case service
  under its policy (round-robin: at most N-1 competitors served first), in dataflow or network-calculus style;
- **an upper bound**: each flow alone.

The gap between the bounds is the honest answer, and it is often wide. Averages and distributions need the next
tier (§6). PSS resources and pools already say which actions compete, so the analysis knows where these bounds
apply without extra input.

## 6. Where analysis stops: three tiers

| Tier | Method | Speed | Answers | Use |
|---|---|---|---|---|
| **A: analysis** | Max-plus / marked graph over the full scenario × knob space | Milliseconds per point | Exact throughput where timing is fixed; bounds under arbitration | Prune and rank; find bottlenecks; size buffers |
| **B: timed logical simulation** | The logical design with the lowering's per-action latencies attached; PSS scenarios as stimulus | Far faster than RTL | Distributions under contention, memory and data-dependent behaviour | Survivors of tier A where bounds are wide |
| **C: RTL / emulation** | Lowered RTL with the same scenarios | Slow | Ground truth | Finalists; checking tiers A and B |

This mirrors the F2/F3 rule in the exploration work: cheap fidelity to search, expensive fidelity to confirm.

**Not suited to analysis:**
- caches and coherence: CHI home nodes, snoop filters;
- speculation and replay;
- timing that depends on data values beyond what the parameters capture.

For those, tier A gives at most loose bounds, and tier B carries the answer. Be explicit about which tier each
reported number came from.

## 7. Closing the loop with DV

The same PSS scenarios run as tests in simulation and emulation. Each tier-A result becomes a **performance
assertion** for its scenario class:
- "sustains at least θ_lo items per cycle" from the bound;
- "at most θ_hi" from the upper bound;
- "exactly θ" where timing is fixed.

- A measurement outside the bound means either a performance bug in the RTL or a gap in the model (a missing
  knob, an unmodelled environment latency, a lowering artifact without an annotation). Both are worth finding.
- This makes the "performance regression" of white paper §9 precise. Each implementation variant is checked
  against predicted bounds, not against an earlier measurement.
- For the half step (white paper §8), it adds a timing check to the functional one. Fitted knobs predict
  bounds, and the hand RTL's traces must fall inside them.
- Systematic gaps between prediction and measurement are the data for calibrating action latencies, as the
  estimator's layer-4 cache does for delays.

## 8. Where it lives

Everything joins in Zuspec IR, consistent with `AGENTS.md` (prefer an IR pass to bespoke fw-hdl code):

| Input | IR source | Status |
|---|---|---|
| Scenario space | Zuspec activity IR, from Accellera PSS or lifted fw-hdl-dv containers | Lifting planned (dv-scenario-semantics §5.3) |
| Channel graph and token rates | Zuspec IR of the G-form / P-form design | Front end done (batch 8); rate extraction new |
| Knob space and timing annotations | Annotations file + lowering | Knobs exist as `LowerOptions` / `refine_options`; domains, constraints and emitted timing are new |
| Marked-graph analysis | `proc` pass | Planned (elastic-lowering report, step 1) |

New pieces:
1. **The analysis pass:** graph construction from IR, minimum cycle ratio, critical-cycle report.
2. **The scenario-to-class compiler:** activity IR to a regular language over classes, and attributes to rates.
3. **The knob-space format:** domains, constraints, budget.
4. **The timing annotation emitted by lowering.**
5. **The search:** the batch-14 loop, with the analysis as its cycles-per-item oracle.

## 9. Probe plan

Each step has an exit criterion. Stop and reassess if one fails.

| Step | What | Exit criterion |
|---|---|---|
| **S0** | Timing annotation from the axi_dma lowering: per-action latency and initiation interval, per-channel capacity, for the batch 12–14 knob settings | Annotations exist for every knob setting already measured |
| **S1** | Marked-graph pass on axi_dma for one scenario class (back-to-back transfers of fixed `len`) | Predicted cycles per item within 5% of measured RTL for every measured knob setting, and the critical cycle names the knob that batches 12–14 actually changed |
| **S2** | Parameter `len` and a short PSS scenario space (single transfers, `len` in 1..16, two burst types), saturating arrivals, a fixed-latency memory actor | Symbolic or regime-wise θ(len) matches RTL at sampled `len`; the scenario-to-class step is written down |
| **S3** | A mix of short and long transfers as a PSS `select`/`repeat`; SADF-style worst case | The worst case bounds every simulated mix, and is tighter than "slowest class everywhere" |
| **S4** | Two DMA engines sharing a memory port through a round-robin arbiter | Simulated throughput falls within the analytic bounds; record how wide the bounds are against simulated averages. This sizes the role of tier B. |
| **S5** | Search: the cheapest knob setting meeting T* for all classes, with analysis in place of simulation for cycles per item | Same choice as the batch-14 loop at the same T*, in fewer synthesis runs |
| **S6** | Performance assertions from S2–S4 run in the axi_dma DV bench | Assertions pass on the lowered RTL, and a seeded performance bug (a buffer made shallower than its knob says) fails one |

S1 and S4 are the key measurements. S1 shows the analysis matches the lowering. S4 shows how much of the space
analysis can settle on its own.

## 10. Risks and open questions

- **Bounds too loose to be useful.** If arbitration dominates the blocks people care about (interconnects, memory
  controllers), tier A may mostly hand off to tier B. S4 measures this early. Even then, tier A remains useful for
  pruning, bottleneck naming and buffer sizing.
- **Class explosion.** PSS spaces with many interacting attributes may not reduce to few classes. The fallback is
  to sample instances and analyse each one. That is still cheap per point, but loses the "all scenarios" guarantee.
- **Rate extraction from P-form.** Deriving token counts from P-form loop trip counts is new analysis. The S2
  fallback is a hand-written table per action type, checked in tier C.
- **Correlation drift.** If the lowering changes and its timing annotation does not, the analysis is exact about the
  wrong model. The annotation must come from the same code as the RTL, with a regression check.
- **Reordering.** A logical design that allows reordering (white paper §10, requirement 1) makes the order of
  completion a knob or a nondeterministic choice. Analysis must then bound over permitted orders. That reuses the
  arbitration machinery of §5.4.
- **Open: knob-space syntax.** YAML beside the annotations file, PSS itself (knobs as `rand` fields of a
  configuration component with constraints), or Zuspec dataclasses. Using PSS for both spaces would let one solver
  handle scenario and architecture constraints together, which is attractive but untested.
- **Open: the right summary for architects.** Worst-case throughput, a distribution from tier B, or both, per
  scenario class. Ask early users before building reports.

## Sources

1. Timeloop. <https://timeloop.csail.mit.edu/>
2. Parashar et al., "Timeloop: a systematic approach to DNN accelerator evaluation", ISPASS 2019.
   <https://people.csail.mit.edu/anurag_m/papers/2019.timeloop.ispass.pdf>
3. Timeloop/Accelergy tutorial, ISCA 2020.
   <https://accelergy.mit.edu/isca2020/2020_05_29_timeloop_accelergy_tutorial_part1.pdf>
4. Geilen, Stuijk et al., "Worst-case throughput analysis of real-time dynamic streaming applications", TU/e.
   <https://research.tue.nl/en/publications/worst-case-throughput-analysis-of-real-time-dynamic-streaming-app/>
5. Scalable analysis for scenario-aware dataflow, ACM TECS (TU/e).
   <https://pure.tue.nl/ws/files/108165169/scalableAnalysisACMTECS.pdf>
6. Weakly consistent scenario-aware dataflow, J. Signal Processing Systems, 2016.
   <https://link.springer.com/10.1007/s11265-016-1193-7>
7. Skelin & Hendseth, worst-case throughput for parametric SADF, arXiv 1404.0089.
   <https://ar5iv.arxiv.org/html/1404.0089>
8. Analog Devices, "Product life cycle of an interconnect bus: a portable stimulus methodology for performance
   modeling, design verification and post-silicon validation", DVCon.
   <https://dvcon-proceedings.org/wp-content/uploads/product-life-cycle-of-an-interconnect-bus-a-portable-stimulus-methodology-for-performance-modeling-design-verification-and-post-silicon-validation.pdf>
9. Elastic-to-fixed-latency lowering report (this repo), for Carloni, Casu & Macchiarulo, and the marked-graph pass:
   [research/reports/Elastic to fixed latency lowering.md](research/reports/Elastic%20to%20fixed%20latency%20lowering.md).
