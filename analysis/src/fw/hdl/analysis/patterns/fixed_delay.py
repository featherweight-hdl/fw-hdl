"""`fixed_delay`: a negative marker (plan section 5, M3 "Negative").

Structural test: a valid-less register chain whose last stage a consumer samples N cycles
after the head changed.

- A *stage* is a register whose assignments read exactly one signal besides its clock and
  resets (`Block.reg_reads`; the whole seq block's reads when not recorded) (a copy; no enable, so no valid gates it). Its predecessor is that signal's comb
  fan-in when that is one leaf (wiring, inversion), else the signal itself.
- A chain is stages s1..sN, each the predecessor of the next, N >= `MIN_STAGES`, from a head
  that is not a stage.
- *Valid-less*: every stage but the last feeds only the next stage (no taps). A valid
  pipeline's valid gates each stage's data, so its stages have other readers.
- The last stage has a consumer (some register's next state reads it).
- A head that is a top-level input is skipped: a 2-flop synchronizer, not a delay.
- So is a head register clocked from another clock than the chain (`crosses_clock`): a
  synchronizer of a clock-domain crossing. Where that instance carries kit channels, the
  `cdc_channel` pattern reports it instead (plan K6 item 2).
- A chain made only of `valid_pipeline` data-lane registers is skipped (ungated data
  with a valid copied alongside).

Not checked yet (guess): the "consumer counter or constant-delay compare" form.

Params: `head`, `stages` (register ids, head side first), `N`. Confidence 0.5.
"""
from __future__ import annotations

from ..model.cones import _graph
from . import Match

NAME = "fixed_delay"
MIN_STAGES = 2


def seq_fanin(design, clocks: dict | None = None):
    """(nxt, leaves, clk_rst): register -> nodes its seq block reads; comb-leaf function.
    When given, `clocks` is filled: register -> its block's clock node."""
    drivers, storage = _graph(design)
    nxt: dict[str, set] = {}
    clk_rst: set[str] = set()
    for path in design.instances:
        for b in design.blocks_of(path):
            if b.kind != "seq":
                continue
            cr = {b.clock} | {r.signal for r in b.resets}
            clk_rst.update(f"{path}.{s}" for s in cr if s)
            srcs = {f"{path}.{a.signal}" for a in b.reads if a.signal not in cr}
            for r in b.reg_writes:
                if clocks is not None and b.clock:
                    clocks[f"{path}.{r}"] = f"{path}.{b.clock}"
                own = b.reg_reads.get(r)          # per register when recorded
                rs = srcs if own is None else {f"{path}.{x}" for x in own if x not in cr}
                nxt.setdefault(f"{path}.{r}", set()).update(rs)
    memo: dict[str, frozenset] = {}

    def leaves(n: str, active: set | None = None) -> frozenset:
        if n in memo:
            return memo[n]
        if n in storage or n not in drivers:
            return frozenset([n])
        active = active if active is not None else set()
        if n in active:
            return frozenset()
        active.add(n)
        acc: set[str] = set()
        for srcs, _w in drivers[n]:
            for s in srcs:
                acc |= leaves(s, active)
        active.discard(n)
        memo[n] = frozenset(acc)
        return memo[n]

    return nxt, leaves, clk_rst


def crosses_clock(clocks: dict, leaves, head: str, chain: list[str]) -> bool:
    """True if register `head` and the chain's stages are clocked from different clocks
    (each clock traced to its comb leaves, so a port-connected clock is one clock)."""
    if head not in clocks or chain[0] not in clocks:
        return False
    return leaves(clocks[head]) != leaves(clocks[chain[0]])


def chains(design) -> list[dict]:
    """Every valid-less register chain: {head, stages, users, cdc}; `cdc` when the head
    is a register on another clock (a synchronizer)."""
    if not design.top:
        return []
    top = design.top[0]
    top_in = {f"{top}.{p.name}" for p in design.instances[top].ports if p.dir == "in"}
    clocks: dict[str, str] = {}
    nxt, leaves, _cr = seq_fanin(design, clocks)
    users: dict[str, set] = {}               # node -> registers whose next state reads it
    pred: dict[str, str] = {}                # stage -> the node it copies
    for r, srcs in nxt.items():
        lv: set[str] = set()
        for s in srcs:
            lv |= leaves(s)
        for x in lv:
            users.setdefault(x, set()).add(r)
        if len(srcs) == 1:
            [x] = lv if len(lv) == 1 else srcs    # a comb signal can head a chain
            if x != r:
                pred[r] = x
    from .valid_pipeline import pipelines
    in_vpipe = {d for p in pipelines(design) for lane in p["lanes"] for d in lane}
    out = []
    for tail in sorted(pred):
        # walk back from a tail (a stage that is no stage's predecessor through a clean link)
        chain = [tail]
        while chain[0] in pred and pred[chain[0]] in pred and pred[chain[0]] not in chain:
            p = pred[chain[0]]
            if users.get(p, set()) != {chain[0]}:
                break                        # a tap: p is read elsewhere (a valid)
            chain.insert(0, p)
        if any(pred.get(t) == tail and users.get(tail, set()) == {t} for t in pred):
            continue                         # not the last stage of its chain
        head = pred[chain[0]]
        if len(chain) < MIN_STAGES or head in top_in or not users.get(tail) \
                or set(chain) <= in_vpipe:
            continue                         # (a valid travels with it: valid_pipeline)
        out.append({"head": head, "stages": chain, "users": sorted(users[tail]),
                    "cdc": crosses_clock(clocks, leaves, head, chain)})
    return out


def match(design) -> list[Match]:
    out = []
    for c in chains(design):
        if c["cdc"]:
            continue                         # a synchronizer (cdc_channel)
        head, chain = c["head"], c["stages"]
        out.append(Match(
            pattern=NAME, instances=sorted({s.rpartition(".")[0] for s in chain}),
            signals=[head] + chain,
            params={"head": head, "stages": chain, "N": len(chain)},
            confidence=0.5,
            evidence=[{"kind": "structural",
                       "ref": f"{head} copied through {len(chain)} registers, no taps, "
                              f"sampled by {', '.join(c['users'][:3])}"}]))
    return out
