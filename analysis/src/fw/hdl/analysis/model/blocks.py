"""Blocks, clocks, resets and register inference (plan section 5, M1).

Built with `pyslang.analysis.AnalysisManager`, which reports, per always block
and continuous assign, the signals driven (with bit bounds) and read. Facts:
- the manager analyzes one body per unique (module, params); the result is
  stored under that body's instance path, and every `Instance` with the same
  module+params points at it through `Design.body_of`;
- its objects are valid only inside the listener callback (touching them
  later segfaults), so everything is copied into dataclasses there.
Latches and sync resets are found by our own walk of the statement tree. A net declaration
initializer (`wire w = expr;`), which the manager does not report, becomes an `assign` block.

Two-process style (`x_next` computed in `always @*`, `x_reg <= x_next` in the clocked
block): `Block.next_guards` holds a register's guards composed through its `_next` signal
(`_compose_next`), so the hold written in the comb block (`x_next = x_reg`) reads as "not
assigned". Only the handshake detectors use them (`Block.hold_guards`); the other patterns
read `guards`, where such a register is written on every cycle. A sync reset
may be the clocked block's first or last statement.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import pyslang
import pyslang.analysis as _A

from .instances import Src

_SIGNAL_KINDS = {"Net", "Variable"}
_PROC_KIND = {"Always": "always", "AlwaysFF": "always_ff", "AlwaysComb": "always_comb",
              "AlwaysLatch": "always_latch", "Initial": "initial", "Final": "final"}


@dataclass
class Access:
    signal: str          # name relative to the instance (e.g. `q`, `g.r`)
    lo: int | None = None
    hi: int | None = None


@dataclass
class Reset:
    signal: str
    kind: str            # async | sync
    active: str          # low | high


@dataclass
class Block:
    id: str              # <instance>:<line>[.<n>]
    instance: str        # instance path whose body was analyzed
    proc: str            # always | always_ff | always_comb | always_latch | assign | ...
    kind: str            # seq | comb | latch
    writes: list[Access] = field(default_factory=list)
    reads: list[Access] = field(default_factory=list)
    reg_writes: list[str] = field(default_factory=list)
    latch_writes: list[str] = field(default_factory=list)
    clock: str | None = None
    clock_edge: str | None = None     # posedge | negedge
    resets: list[Reset] = field(default_factory=list)
    src: Src | None = None
    # seq blocks: register -> one list per assigning path of the enclosing if-conditions
    # (boolean trees, see `_bexpr`; case items not recorded). Reset paths kept.
    guards: dict[str, list[list]] = field(default_factory=dict)
    # seq blocks: `guards` composed through the comb block that computes a register's next
    # value (`x_reg <= x_next`); only registers loaded that way (see `_compose_next`)
    next_guards: dict[str, list[list]] = field(default_factory=dict)
    # seq blocks: register -> the one signal it is loaded from on every non-reset cycle
    # (`r <= x` unconditionally, reset paths aside)
    loads: dict[str, str] = field(default_factory=dict)
    # seq blocks: register -> signals its assignments read (right-hand sides, lhs indices,
    # enclosing if-conditions and case selectors, resets included)
    reg_reads: dict[str, list[str]] = field(default_factory=dict)
    # seq blocks: the same without the enclosing conditions (right-hand sides and lhs indices)
    reg_data_reads: dict[str, list[str]] = field(default_factory=dict)
    # assigns of one 1-bit signal: the right-hand side as a boolean tree (or None)
    expr: object = None
    # element selects of unpacked arrays (memories): {"mem", "dir": write|read,
    # "addr": [signals in the index], "width", "depth"}
    mem_access: list[dict] = field(default_factory=list)
    # arithmetic binary ops (+ - * / %): {"op", "width" (result bits), "reads": [signals]}
    arith: list[dict] = field(default_factory=list)
    # width-changing ops: {"kind": "shift", "op", "width", "reads", "amount": [signals]}
    # (shift by a variable amount); {"kind": "pack", "width", "parts": [widths of the
    # non-constant operands], "reads"} (concatenation of >= 2 operands, >= 1 a slice); {"kind": "fanout", "width",
    # "src", "bits": [constant bit indices]} (concatenation of >= 2 replications of single
    # bits of one vector, e.g. a byte enable `{{8{be[1]}}, {8{be[0]}}}`)
    reshape: list[dict] = field(default_factory=list)
    # signals read in branch conditions (if / ?: predicates, case selectors):
    # signal -> sorted constant bit indices selected there ([] = whole or variable select)
    cond_reads: dict[str, list[int]] = field(default_factory=dict)
    # comb always blocks: 1-bit signal -> its value at the end of the block as a boolean tree
    # (blocking assignments evaluated in order; see `_comb_exprs`)
    exprs: dict[str, object] = field(default_factory=dict)
    # comb always blocks: signal -> signals its assignments and their conditions read (the
    # comb counterpart of `reg_reads`)
    sig_reads: dict[str, list[str]] = field(default_factory=dict)

    def hold_guards(self) -> dict[str, list[list]]:
        """`guards`, with `next_guards` in place of a register's own where it has them."""
        return {**self.guards, **self.next_guards}


@dataclass
class ClockReset:
    instance: str
    clocks: list[str] = field(default_factory=list)
    resets: list[Reset] = field(default_factory=list)


def _root(sym):
    """What a block's facts are read from: a continuous assign's assignment, a net's
    declaration initializer, a procedure's body."""
    k = sym.kind.name
    return sym.assignment if k == "ContinuousAssign" else sym.initializer if k == "Net" \
        else sym.body


def _owner_path(sym) -> str:
    return str(sym.parentScope.containingInstance.parentInstance.hierarchicalPath)


def _rel(sym, owner: str) -> str:
    p = str(sym.hierarchicalPath)
    return p[len(owner) + 1:] if p.startswith(owner + ".") else p


# ---- statement walking ------------------------------------------------------

def _key(sym) -> str:
    # Python wrappers are new objects on each access, so compare by path.
    return str(sym.hierarchicalPath)


def _lhs_symbols(e, out: list) -> None:
    k = e.kind.name
    if k in ("NamedValue", "HierarchicalValue"):
        out.append(e.symbol)
    elif k in ("ElementSelect", "RangeSelect", "MemberAccess"):
        _lhs_symbols(e.value, out)
    elif k in ("Concatenation",):
        for o in e.operands:
            _lhs_symbols(o, out)
    elif k == "Conversion":
        _lhs_symbols(e.operand, out)


def _assign(st):
    """The Assignment expression of an expression statement, or None."""
    if st.kind.name == "ExpressionStatement" and st.expr.kind.name == "Assignment":
        return st.expr
    return None


def _children(st) -> list:
    k = st.kind.name
    if k == "List":
        return list(st.list)
    if k in ("Block", "Timed", "ForLoop", "WhileLoop", "DoWhileLoop", "ForeverLoop",
             "RepeatLoop", "ForeachLoop"):
        b = getattr(st, "body", None) or getattr(st, "stmt", None)
        return [b] if b is not None else []
    if k == "Conditional":
        return [x for x in (st.ifTrue, st.ifFalse) if x is not None]
    if k == "Case":
        return [i.stmt for i in st.items] + ([st.defaultCase] if st.defaultCase else [])
    return []


def _assigned(st) -> set:
    """Symbol keys assigned anywhere under `st`."""
    out = set()
    a = _assign(st)
    if a is not None:
        syms: list = []
        _lhs_symbols(a.left, syms)
        out.update(_key(s) for s in syms)
    for c in _children(st):
        out |= _assigned(c)
    return out


def _definite(st) -> set:
    """Symbol keys assigned on every path through `st` (whole-signal approximation)."""
    k = st.kind.name
    a = _assign(st)
    if a is not None:
        syms: list = []
        _lhs_symbols(a.left, syms)
        return {_key(s) for s in syms}
    if k == "List":
        out = set()
        for c in st.list:
            out |= _definite(c)
        return out
    if k in ("Block", "Timed"):
        return _definite(_children(st)[0]) if _children(st) else set()
    if k == "Conditional":
        if st.ifFalse is None:
            return set()
        return _definite(st.ifTrue) & _definite(st.ifFalse)
    if k == "Case":
        if st.defaultCase is None:
            return set()
        sets = [_definite(i.stmt) for i in st.items] + [_definite(st.defaultCase)]
        return set.intersection(*sets)
    return set()


def _unwrap(st):
    """Strip Timed / Block / single-element List wrappers."""
    while True:
        k = st.kind.name
        if k in ("Timed", "Block"):
            st = _children(st)[0]
        elif k == "List" and len(st.list) == 1:
            st = st.list[0]
        else:
            return st


def _cond_signal(e):
    """(symbol, active) for `x`, `!x`, `~x`, `x == 0`, `x == 1`; else None."""
    k = e.kind.name
    if k == "Conversion":
        return _cond_signal(e.operand)
    if k == "NamedValue" and e.type.bitWidth == 1:
        return e.symbol, "high"
    if k == "UnaryOp" and e.op.name in ("LogicalNot", "BitwiseNot"):
        r = _cond_signal(e.operand)
        return (r[0], "low" if r[1] == "high" else "high") if r else None
    if k == "BinaryOp" and e.op.name in ("Equality", "CaseEquality"):
        r = _cond_signal(e.left)
        c = e.right.constant
        if r and c is not None:
            return r[0], ("high" if str(c).endswith("1") else "low")
    return None


def _only_constants(st) -> bool:
    a = _assign(st)
    if a is not None:
        return a.right.constant is not None
    ch = _children(st)
    if st.kind.name in ("List", "Block"):
        return all(_only_constants(c) for c in ch)
    return False


_RESET_NAME = re.compile(r"rst|reset", re.I)


def _sync_reset(body, written: set):
    """Top-level `if (rst) <constants> else ...` (constants to every written signal, or to
    some on a reset-named signal). In a statement list, an `if (rst) <constants> [else ...]`
    on a reset-named signal that is the first statement (the datapath follows, not reset)
    or the last without an else (it overrides the assignments before it)."""
    st = _unwrap(body)
    if st.kind.name == "List" and st.list:
        for i in (0, len(st.list) - 1):
            c = _unwrap(st.list[i])
            if c.kind.name != "Conditional" or len(c.conditions) != 1 \
                    or (i and c.ifFalse is not None):
                continue
            r = _cond_signal(c.conditions[0].expr)
            if r is not None and _RESET_NAME.search(r[0].name) \
                    and _only_constants(c.ifTrue):
                return r
        return None
    if st.kind.name != "Conditional" or len(st.conditions) != 1:
        return None
    r = _cond_signal(st.conditions[0].expr)
    if r is None or not _only_constants(st.ifTrue):
        return None
    if _RESET_NAME.search(r[0].name):
        return r
    if not written or not written <= _assigned(st.ifTrue):
        return None
    return r


# ---- guards -----------------------------------------------------------------
# A condition is a small JSON-able boolean tree: "sig" (1-bit signal, relative name),
# true/false, ["not", t], ["and", l, r], ["or", l, r], or null (unknown).

def _bexpr(e, owner: str):
    k = e.kind.name
    if k == "Conversion":
        return _bexpr(e.operand, owner)
    c = e.constant
    if c is not None and e.type.bitWidth == 1:
        return str(c).endswith("1")
    if k == "NamedValue" and e.type.bitWidth == 1 and e.symbol.kind.name in _SIGNAL_KINDS:
        return _rel(e.symbol, owner)
    if k == "UnaryOp" and e.op.name in ("LogicalNot", "BitwiseNot"):
        t = _bexpr(e.operand, owner)
        return None if t is None else ["not", t]
    if k == "BinaryOp":
        op = e.op.name
        if op in ("LogicalAnd", "BinaryAnd", "LogicalOr", "BinaryOr"):
            return ["and" if "And" in op else "or", _bexpr(e.left, owner),
                    _bexpr(e.right, owner)]
        if op in ("Equality", "CaseEquality", "Inequality", "CaseInequality") \
                and e.right.constant is not None and e.left.type.bitWidth == 1:
            t = _bexpr(e.left, owner)
            one = str(e.right.constant).endswith("1") == ("In" not in op)
            return None if t is None else (t if one else ["not", t])
    return None


def _guards(st, conds: list, owner: str, out: dict, srcs: dict | None = None) -> None:
    """out[signal] += [conditions on the path] for each assignment under `st`; with `srcs`,
    also srcs[signal] += (conditions, right-hand signal or None) per assignment."""
    a = _assign(st)
    if a is not None:
        syms: list = []
        _lhs_symbols(a.left, syms)
        rhs = a.right
        while rhs.kind.name == "Conversion":
            rhs = rhs.operand
        src = _rel(rhs.symbol, owner) if rhs.kind.name == "NamedValue" \
            and rhs.symbol.kind.name in _SIGNAL_KINDS else None
        for sym in syms:
            paths = out.setdefault(_rel(sym, owner), [])
            if conds not in paths:
                paths.append(list(conds))
            if srcs is not None:
                srcs.setdefault(_rel(sym, owner), []).append((list(conds), src))
        return
    if st.kind.name == "Conditional":
        c = _bexpr(st.conditions[0].expr, owner) if len(st.conditions) == 1 else None
        _guards(st.ifTrue, conds + [c], owner, out, srcs)
        if st.ifFalse is not None:
            _guards(st.ifFalse, conds + [None if c is None else ["not", c]], owner, out, srcs)
        return
    for ch in _children(st):
        _guards(ch, conds, owner, out, srcs)


_MAX_TREE = 64


def _size(t) -> int:
    return 1 + sum(_size(x) for x in t[1:]) if isinstance(t, list) else 1


def _subst(t, env: dict):
    """`t` with signals assigned earlier in the block replaced by their value."""
    if isinstance(t, str):
        return env[t] if t in env else t
    if isinstance(t, list):
        return [t[0], *(_subst(x, env) for x in t[1:])]
    return t


def _comb_exprs(st, env: dict, owner: str) -> None:
    """Evaluate a comb block's blocking assignments in order: env[1-bit signal] = boolean
    tree of its value (None = unknown). Case and loop bodies make what they assign unknown."""
    a = _assign(st)
    if a is not None:
        syms: list = []
        _lhs_symbols(a.left, syms)
        if a.left.kind.name == "NamedValue" and a.left.type.bitWidth == 1 and syms:
            t = _bexpr(a.right, owner)
            t = None if t is None else _subst(t, env)
            env[_rel(syms[0], owner)] = t if t is None or _size(t) <= _MAX_TREE else None
        else:
            for s in syms:
                env[_rel(s, owner)] = None
        return
    k = st.kind.name
    if k == "Conditional":
        c = _bexpr(st.conditions[0].expr, owner) if len(st.conditions) == 1 else None
        c = None if c is None else _subst(c, env)
        t, f = dict(env), dict(env)
        _comb_exprs(st.ifTrue, t, owner)
        if st.ifFalse is not None:
            _comb_exprs(st.ifFalse, f, owner)
        for x in sorted(set(t) | set(f)):
            tv, fv = t.get(x), f.get(x)
            if tv == fv:
                env[x] = tv
            elif c is None or tv is None or fv is None:
                env[x] = None
            else:
                m = ["or", ["and", c, tv], ["and", ["not", c], fv]]
                env[x] = m if _size(m) <= _MAX_TREE else None
        return
    if k in ("List", "Block", "Timed"):
        for ch in _children(st):
            _comb_exprs(ch, env, owner)
        return
    out: dict = {}
    _guards(st, [], owner, out)
    for x in out:
        env[x] = None


def _loads(b: Block, srcs: dict) -> None:
    """Block.loads: registers copied from one signal on every non-reset cycle."""
    on = [r.signal if r.active == "high" else ["not", r.signal] for r in b.resets]
    off = [["not", r.signal] if r.active == "high" else r.signal for r in b.resets]
    for reg, ps in srcs.items():
        live = [(c, src) for c, src in ps if not any(x in on for x in c)]
        if live and live[0][1] is not None and all(
                src == live[0][1] and all(x in off for x in c) for c, src in live):
            b.loads[reg] = live[0][1]


def _compose_next(blocks: list, seq_srcs: dict, comb_srcs: dict) -> None:
    """Two-process style: Block.next_guards. Where a register is loaded from a signal that exactly one comb
    always block of the instance writes (`x_reg <= x_next`), replace that path by the comb
    block's assigning paths of `x_next`, minus those that copy the register back
    (`x_next = x_reg`, a hold). Resets stay on the register's own paths."""
    nxt: dict = {}
    for b in blocks:
        for sig, ps in comb_srcs.get(b.id, {}).items():
            k = (b.instance, sig)
            nxt[k] = None if k in nxt else ps
    for b in blocks:
        for reg, ps in seq_srcs.get(b.id, {}).items():
            out: list = []
            changed = False
            for conds, src in ps:
                cp = nxt.get((b.instance, src)) if src is not None else None
                if cp is None:
                    cands = [conds]
                else:
                    changed = True
                    cands = [conds + pc for pc, psrc in cp if psrc != reg]
                for c in cands:
                    if c not in out:
                        out.append(c)
            if changed:
                b.next_guards[reg] = out


def _signals(e, owner: str, out: set) -> None:
    def cb(y):
        if getattr(y, "kind", None) is not None and \
                y.kind.name in ("NamedValue", "HierarchicalValue") and \
                y.symbol.kind.name in _SIGNAL_KINDS:
            out.add(_rel(y.symbol, owner))
    e.visit(cb)


def _reg_reads(st, conds: frozenset, owner: str, out: dict, with_conds: bool = True) -> None:
    """out[signal] |= signals read by each assignment under `st` and (`with_conds`) its
    conditions."""
    a = _assign(st)
    if a is not None:
        syms: list = []
        _lhs_symbols(a.left, syms)
        rd: set = set(conds)
        _signals(a.right, owner, rd)
        if a.left.kind.name != "NamedValue":
            idx: set = set()
            _signals(a.left, owner, idx)
            rd |= idx - {_rel(s, owner) for s in syms}
        for sym in syms:
            out.setdefault(_rel(sym, owner), set()).update(rd)
        return
    k = st.kind.name
    if k == "Conditional" and with_conds:
        c: set = set()
        for x in st.conditions:
            _signals(x.expr, owner, c)
        conds = conds | c
    elif k == "Case" and with_conds:
        c = set()
        _signals(st.expr, owner, c)
        conds = conds | c
    for ch in _children(st):
        _reg_reads(ch, conds, owner, out, with_conds)


def _mem_access(sym, mems: dict, owner: str) -> list[dict]:
    """Element selects of the memories `mems` (key -> (width, depth)) in procedure `sym`."""
    lhs_offsets: set = set()

    def mark_lhs(e):
        k = e.kind.name
        if k == "ElementSelect" and e.value.kind.name in ("NamedValue", "HierarchicalValue") \
                and _key(e.value.symbol) in mems:
            lhs_offsets.add(e.sourceRange.start.offset)
        elif k in ("ElementSelect", "RangeSelect", "MemberAccess"):
            mark_lhs(e.value)
        elif k == "Concatenation":
            for o in e.operands:
                mark_lhs(o)
        elif k == "Conversion":
            mark_lhs(e.operand)

    def walk_lhs(st):
        a = _assign(st)
        if a is not None:
            mark_lhs(a.left)
        for c in _children(st):
            walk_lhs(c)

    root = _root(sym)
    if sym.kind.name == "ContinuousAssign":
        mark_lhs(root.left)
    else:
        walk_lhs(root)
    out: list[dict] = []

    def cb(x):
        if getattr(x, "kind", None) is None or x.kind.name != "ElementSelect":
            return
        v = x.value
        if v.kind.name not in ("NamedValue", "HierarchicalValue") or _key(v.symbol) not in mems:
            return
        addr: list[str] = []

        def acb(y):
            if getattr(y, "kind", None) is not None and \
                    y.kind.name in ("NamedValue", "HierarchicalValue") and \
                    y.symbol.kind.name in _SIGNAL_KINDS:
                n = _rel(y.symbol, owner)
                if n not in addr:
                    addr.append(n)
        x.selector.visit(acb)
        w, d = mems[_key(v.symbol)]
        e = {"mem": _rel(v.symbol, owner),
             "dir": "write" if x.sourceRange.start.offset in lhs_offsets else "read",
             "addr": addr, "width": w, "depth": d}
        if e not in out:
            out.append(e)
    root.visit(cb)
    return out


_ARITH = {"Add": "+", "Subtract": "-", "Multiply": "*", "Divide": "/", "Mod": "%"}


def _arith(sym, owner: str) -> list[dict]:
    """Arithmetic binary operations in procedure / continuous assign `sym`."""
    root = _root(sym)
    out: list[dict] = []

    def cb(x):
        if getattr(x, "kind", None) is None or x.kind.name != "BinaryOp" \
                or x.op.name not in _ARITH:
            return
        reads: list[str] = []

        def rcb(y):
            if getattr(y, "kind", None) is not None and \
                    y.kind.name in ("NamedValue", "HierarchicalValue") and \
                    y.symbol.kind.name in _SIGNAL_KINDS:
                n = _rel(y.symbol, owner)
                if n not in reads:
                    reads.append(n)
        x.left.visit(rcb)
        x.right.visit(rcb)
        e = {"op": _ARITH[x.op.name], "width": x.type.bitWidth, "reads": reads}
        if e not in out:
            out.append(e)
    root.visit(cb)
    return out


_SHIFT = {"LogicalShiftLeft": "<<", "LogicalShiftRight": ">>",
          "ArithmeticShiftLeft": "<<<", "ArithmeticShiftRight": ">>>"}


def _reshape(sym, owner: str) -> list[dict]:
    """Width-changing ops (`Block.reshape`) in procedure / continuous assign `sym`."""
    root = _root(sym)
    out: list[dict] = []

    def sigs(e) -> list[str]:
        acc: list[str] = []

        def rcb(y):
            if getattr(y, "kind", None) is not None and \
                    y.kind.name in ("NamedValue", "HierarchicalValue") and \
                    y.symbol.kind.name in _SIGNAL_KINDS:
                n = _rel(y.symbol, owner)
                if n not in acc:
                    acc.append(n)
        e.visit(rcb)
        return acc

    def bit_of(e):
        """(signal, constant bit) if `e` is `v[k]` of a signal, else None."""
        if e.kind.name != "ElementSelect" or \
                e.value.kind.name not in ("NamedValue", "HierarchicalValue") or \
                e.value.symbol.kind.name not in _SIGNAL_KINDS:
            return None
        c = e.selector.constant
        try:
            return _rel(e.value.symbol, owner), int(c.value)
        except (AttributeError, TypeError, ValueError):
            return None

    def cb(x):
        k = getattr(x, "kind", None)
        if k is None:
            return
        k = k.name
        e = None
        if k == "BinaryOp" and x.op.name in _SHIFT:
            amount = sigs(x.right)
            if amount:
                e = {"kind": "shift", "op": _SHIFT[x.op.name], "width": x.type.bitWidth,
                     "reads": sigs(x.left), "amount": amount}
        elif k == "Concatenation" and len(x.operands) >= 2:
            ops = list(x.operands)
            reps = [o for o in ops if o.kind.name == "Replication"]
            if len(reps) == len(ops):
                bits = [bit_of(r.concat.operands[0]) if len(r.concat.operands) == 1 else None
                        for r in reps]
                if all(bits) and len({s for s, _b in bits}) == 1:
                    e = {"kind": "fanout", "width": x.type.bitWidth, "src": bits[0][0],
                         "bits": sorted({b for _s, b in bits})}
            elif any(o.kind.name in ("RangeSelect", "ElementSelect") for o in ops):
                e = {"kind": "pack", "width": x.type.bitWidth,
                     "parts": [o.type.bitWidth for o in ops if sigs(o)], "reads": sigs(x)}
        if e is not None and e not in out:
            out.append(e)
    root.visit(cb)
    return out


def _cond_reads(sym, owner: str) -> dict[str, list[int]]:
    """Signals in the branch conditions of procedure / continuous assign `sym`."""
    root = _root(sym)
    out: dict[str, set] = {}

    def ecb(y):
        k = getattr(y, "kind", None)
        if k is None:
            return
        k = k.name
        if k == "ElementSelect" and y.value.kind.name in ("NamedValue", "HierarchicalValue") \
                and y.value.symbol.kind.name in _SIGNAL_KINDS:
            bits = out.setdefault(_rel(y.value.symbol, owner), set())
            c = y.selector.constant
            if c is not None:
                try:
                    bits.add(int(c.value))
                except (TypeError, ValueError):
                    pass
        elif k in ("NamedValue", "HierarchicalValue") and y.symbol.kind.name in _SIGNAL_KINDS:
            out.setdefault(_rel(y.symbol, owner), set())

    def cb(x):
        k = getattr(x, "kind", None)
        if k is None:
            return
        k = k.name
        if k in ("Conditional", "ConditionalOp"):
            for c in getattr(x, "conditions", []) or []:
                c.expr.visit(ecb)
        elif k == "Case":
            x.expr.visit(ecb)
    root.visit(cb)
    return {s: sorted(b) for s, b in sorted(out.items())}


# ---- events -----------------------------------------------------------------

def _edges(tc) -> list:
    """[(symbol, 'posedge'|'negedge')] from a timing control, or [] if level-sensitive."""
    if tc is None:
        return []
    evs = list(tc.events) if tc.kind.name == "EventList" else [tc]
    out = []
    for e in evs:
        if e.kind.name != "SignalEvent":
            continue
        edge = e.edge.name
        if edge not in ("PosEdge", "NegEdge"):
            continue
        syms: list = []
        _lhs_symbols(e.expr, syms)
        if syms:
            out.append((syms[0], "posedge" if edge == "PosEdge" else "negedge"))
    return out


# ---- driver -----------------------------------------------------------------

def analyze_blocks(loaded) -> tuple[list[Block], list[str]]:
    """Run the slang analysis manager; return (blocks, diagnostics)."""
    comp = loaded.compilation
    comp.getAllDiagnostics()
    comp.freeze()
    am = _A.AnalysisManager()
    blocks: list[Block] = []
    seen_ids: dict[str, int] = {}
    seq_srcs: dict = {}                      # block id -> register -> [(conds, src)]
    comb_srcs: dict = {}                     # block id -> signal -> [(conds, src)]
    scanned: set[str] = set()                # owners whose net initializers are added

    def block_id(owner: str, sym) -> str:
        bid = f"{owner}:{loaded.line_of(sym.location)}"
        n = seen_ids.get(bid, 0)
        seen_ids[bid] = n + 1
        return f"{bid}.{n}" if n else bid

    def facts(b: Block, sym, owner: str) -> None:
        b.arith = _arith(sym, owner)
        b.reshape = _reshape(sym, owner)
        b.cond_reads = _cond_reads(sym, owner)

    def net_inits(scope, owner: str) -> None:
        for m in scope:
            k = m.kind.name
            if k == "Net" and m.initializer is not None:
                rd: set = set()
                _signals(m.initializer, owner, rd)
                b = Block(id=block_id(owner, m), instance=owner, proc="assign", kind="comb",
                          writes=[Access(_rel(m, owner))],
                          reads=[Access(r) for r in sorted(rd)],
                          src=Src(loaded.file_of(m.location), loaded.line_of(m.location)))
                facts(b, m, owner)
                if m.type.bitWidth == 1:
                    b.expr = _bexpr(m.initializer, owner)
                blocks.append(b)
            elif k == "GenerateBlock" and not m.isUninstantiated:
                net_inits(m, owner)
            elif k == "GenerateBlockArray":
                for e in m.entries:
                    net_inits(e, owner)

    def on_proc(p):
        sym = p.analyzedSymbol
        is_assign = sym.kind.name == "ContinuousAssign"
        if not is_assign and sym.kind.name != "ProceduralBlock":
            return                           # functions and tasks: read at their call sites
        owner = _owner_path(sym)
        if owner not in scanned:
            scanned.add(owner)
            net_inits(sym.parentScope.containingInstance, owner)
        line = loaded.line_of(sym.location)
        bid = block_id(owner, sym)
        proc = "assign" if is_assign else _PROC_KIND.get(sym.procedureKind.name,
                                                         sym.procedureKind.name.lower())
        writes = [Access(_rel(d.symbol, owner), *d.bounds) for d in p.drivers
                  if d.symbol.kind.name in _SIGNAL_KINDS]
        reads = [Access(_rel(r.symbol, owner), *r.bitRange) for r in p.readSet
                 if r.symbol.kind.name in _SIGNAL_KINDS]
        b = Block(id=bid, instance=owner, proc=proc, kind="comb", writes=writes, reads=reads,
                  src=Src(loaded.file_of(sym.location), line))
        mems = {}
        for s in [d.symbol for d in p.drivers] + [r.symbol for r in p.readSet]:
            t = s.type
            if s.kind.name in _SIGNAL_KINDS and t.isUnpackedArray:
                mems[_key(s)] = (t.arrayElementType.bitWidth, t.range.width)
        if mems:
            b.mem_access = _mem_access(sym, mems, owner)
        facts(b, sym, owner)
        if not is_assign:
            edges = _edges(p.sensitivityList.timingControl)
            if edges or proc == "always_ff":
                b.kind = "seq"
                read_names = {a.signal for a in reads}
                clocks = [(s, e) for s, e in edges if _rel(s, owner) not in read_names]
                if clocks:
                    b.clock, b.clock_edge = _rel(clocks[0][0], owner), clocks[0][1]
                for s, e in edges:
                    if clocks and _key(s) == _key(clocks[0][0]):
                        continue
                    b.resets.append(Reset(_rel(s, owner), "async",
                                          "low" if e == "negedge" else "high"))
                written_ids = {_key(d.symbol) for d in p.drivers}
                if not b.resets:
                    r = _sync_reset(sym.body, written_ids)
                    if r is not None:
                        b.resets.append(Reset(_rel(r[0], owner), "sync", r[1]))
                b.reg_writes = sorted({a.signal for a in writes})
                _guards(sym.body, [], owner, b.guards, seq_srcs.setdefault(bid, {}))
                rr: dict = {}
                _reg_reads(sym.body, frozenset(), owner, rr)
                b.reg_reads = {r: sorted(v) for r, v in sorted(rr.items())}
                rr = {}
                _reg_reads(sym.body, frozenset(), owner, rr, with_conds=False)
                b.reg_data_reads = {r: sorted(v) for r, v in sorted(rr.items())}
            elif proc in ("always", "always_comb", "always_latch"):
                defs = _definite(sym.body)
                latch = sorted({_rel(d.symbol, owner) for d in p.drivers
                                if d.symbol.kind.name in _SIGNAL_KINDS
                                and _key(d.symbol) not in defs})
                if latch or proc == "always_latch":
                    b.kind = "latch"
                    b.latch_writes = latch
                else:
                    _guards(sym.body, [], owner, {}, comb_srcs.setdefault(bid, {}))
                    rr = {}
                    _reg_reads(sym.body, frozenset(), owner, rr)
                    b.sig_reads = {r: sorted(v) for r, v in sorted(rr.items())}
                    env: dict = {}
                    _comb_exprs(sym.body, env, owner)
                    b.exprs = {k: v for k, v in sorted(env.items()) if v is not None}
        if is_assign and len({a.signal for a in writes}) == 1:
            a = sym.assignment
            if a.left.kind.name == "NamedValue" and a.left.type.bitWidth == 1:
                b.expr = _bexpr(a.right, owner)
        blocks.append(b)

    am.addProcListener(on_proc)
    am.analyze(comp)
    _compose_next(blocks, seq_srcs, comb_srcs)
    for b in blocks:
        if b.id in seq_srcs:
            _loads(b, seq_srcs[b.id])
    diags = [str(d.code) for d in am.getDiagnostics()]
    return blocks, diags


def infer_registers(blocks: list[Block]) -> tuple[dict[str, dict[str, str]], list[str]]:
    """Per instance: signal -> 'reg' | 'wire' | 'latch'. Returns (map, error diagnostics)."""
    kinds: dict[str, dict[str, set]] = {}
    for b in blocks:
        sig = kinds.setdefault(b.instance, {})
        for w in b.writes:
            k = "reg" if b.kind == "seq" else ("latch" if w.signal in b.latch_writes else "wire")
            sig.setdefault(w.signal, set()).add(k)
    out, errs = {}, []
    for inst, sigs in kinds.items():
        out[inst] = {}
        for s, ks in sorted(sigs.items()):
            if "reg" in ks and len(ks) > 1:
                errs.append(f"error: {inst}.{s} written in both edge-triggered and "
                            f"combinational blocks")
            if "reg" in ks:
                out[inst][s] = "reg" if len(ks) == 1 else "mixed"
            else:
                out[inst][s] = "latch" if "latch" in ks else "wire"
    return out, errs


def clock_resets(blocks: list[Block]) -> dict[str, ClockReset]:
    out: dict[str, ClockReset] = {}
    for b in blocks:
        if b.kind != "seq":
            continue
        cr = out.setdefault(b.instance, ClockReset(b.instance))
        if b.clock and b.clock not in cr.clocks:
            cr.clocks.append(b.clock)
        for r in b.resets:
            if r not in cr.resets:
                cr.resets.append(r)
    return out


def build_design(loaded, black_box=(), variant: str | None = None):
    """Instance tree plus blocks, register inference and clocks/resets. `variant`: a model
    variant (`model.variants`), None for the default."""
    from .instances import build_instances
    from .variants import apply
    design = build_instances(loaded, black_box=black_box)
    blocks, diags = analyze_blocks(loaded)
    apply(blocks, variant)
    analyzed = {b.instance for b in blocks}
    reps: dict[tuple, str] = {}
    for path in sorted(analyzed):
        i = design.instances.get(path)
        if i is not None:
            reps.setdefault((i.module, tuple(sorted(i.params.items()))), path)
    for path, i in design.instances.items():
        if path in analyzed:
            design.body_of[path] = path
        else:
            rep = reps.get((i.module, tuple(sorted(i.params.items()))))
            if rep is not None:
                design.body_of[path] = rep
    bb = {p for p, i in design.instances.items() if i.black_box}
    design.blocks = [b for b in blocks if b.instance not in bb]
    design.signals, errs = infer_registers(design.blocks)
    design.clock_resets = clock_resets(design.blocks)
    from .cones import build_cones
    design.cones, cdiags = build_cones(design)
    from .handshakes import find_handshakes
    design.handshakes = find_handshakes(design)
    from .memories import find_memories
    design.memories = find_memories(design)
    design.diagnostics += diags + errs + cdiags
    return design
