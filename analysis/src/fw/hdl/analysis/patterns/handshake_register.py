"""`handshake_register`: a registered valid/ready stage (plan section 5, M3).

Structural test, on one instance's ports (names only adjust confidence):
- `v_out` (1-bit out) is driven, through local comb logic, by exactly one register `Vr`
  of the instance, and `Vr`'s next state reads `v_in` (1-bit in);
- a wider output `d_out` is driven by a register `Dr` whose next state reads a wider
  input `d_in`;
- `Vr` or `Dr` reads `r_out` (1-bit in), and both hold under stall: with `r_out` = 0 and
  `Vr` = 1 no assigning path of either is active (3-valued, `model.handshakes._may_assign`,
  resets inactive), while with `r_out` = 1 one may be (for `Dr`, or with `Vr` = 0: a
  half-rate buffer loads only when empty);
- `r_in` (1-bit out) is driven only by `r_out` and/or registers of the instance; when only
  by registers (ready registered), one of them reads `r_out` or `Vr` (in a multi-channel
  instance, not another channel's ready).

Several port pairings can pass (a registered ready looks like a registered valid); per
`d_out` the one whose ports have valid/ready names is kept, else the first. A pairing whose
names contradict the roles is dropped (a `*valid` port as a ready, a `*ready` port as a
valid): structurally, a 1-bit payload register loaded on the input handshake (`arlock`
with `arvalid` as the "ready") passes every check above.
`ready` is `registered` when `r_in` does not read `r_out` combinationally.
`stages(design)` returns every such stage; `skid_buffer` uses it too. A stage whose `r_in`
is registered and that has a second data register (the skid: its value is loaded from
`d_in` and `Dr`'s value reads it, `Block.reg_data_reads` through local comb logic) is left
to `skid_buffer`.
"Local" means the walk stays inside the instance (`<path>.` prefix) and stops at its
registers and input ports. "Reads" (`Vr`'s next state reads `v_in` ...) are per register
(`own_view`): its own assignments and their conditions, through comb logic per signal.

Params: `v_in, r_in, d_in, v_out, r_out, d_out` (port names), `width` (d_out bits),
`ready` (comb | registered). Confidence 0.6, 0.7 with valid/ready names.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..model.cones import _graph
from ..model.handshakes import _may_assign
from . import Match, name_hint

NAME = "handshake_register"
_VALID = ("valid", "vld", "req", "stb")
_READY = ("ready", "rdy", "ack", "gnt")
_HINT = _VALID + _READY


@dataclass
class Stage:
    path: str
    v_in: str
    r_in: str
    d_in: str
    v_out: str
    r_out: str
    d_out: str
    width: int
    vreg: str
    dreg: str
    ready_regs: list           # registers driving r_in when r_out does not ([] = comb)
    skid: str | None           # second data register feeding dreg, fed by d_in


def _miscast(sig: str, role, other) -> bool:
    """`sig`'s name says `other` and not `role` (e.g. a valid used as a ready)."""
    return name_hint(sig, other) and not name_hint(sig, role)


def local_view(design, drivers, storage, path: str):
    """(regs, local, nxt) for one instance: its registers, a local-leaf fn, reg -> leaves."""
    pre = path + "."
    in_ports = {pre + p.name for p in design.instances[path].ports if p.dir == "in"}
    regs: set[str] = set()
    nxt: dict[str, set] = {}
    memo: dict[str, frozenset] = {}

    def local(n: str) -> frozenset:
        if n in memo:
            return memo[n]
        out, seen, todo = set(), set(), [n]
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x)
            if (x in storage and x != n) or x in in_ports:
                out.add(x)
                continue
            if x in storage:            # n itself is a register
                out.add(x)
                continue
            for srcs, _w in drivers.get(x, []):
                todo.extend(s for s in srcs if s.startswith(pre))
        memo[n] = frozenset(out)
        return memo[n]

    for b in design.blocks_of(path):
        if b.kind != "seq":
            continue
        cr = {b.clock} | {r.signal for r in b.resets}
        lv: set[str] = set()
        for a in b.reads:
            if a.signal not in cr:
                s = pre + a.signal
                lv |= local(s) if s not in storage else {s}
        for r in b.reg_writes:
            regs.add(pre + r)
            nxt.setdefault(pre + r, set()).update(lv)
    return regs, local, nxt


def own_view(design, drivers, storage, path: str, data: bool = False) -> dict[str, set]:
    """Register -> the registers and input ports its own assignments and their conditions
    read (`Block.reg_reads`; with `data`, without its own conditions: `reg_data_reads`),
    through comb logic followed per signal (`Block.sig_reads`, assign reads; other drivers
    block-wide). Unlike `local_view`'s `nxt`, one big comb or clocked block does not make
    every register it writes read every input."""
    pre = path + "."
    in_ports = {pre + p.name for p in design.instances[path].ports if p.dir == "in"}
    sig: dict[str, set] = {}
    seq: list = []
    for b in design.blocks_of(path):
        if b.kind == "seq":
            seq.append(b)
        elif b.proc == "assign":
            for w in b.writes:
                sig.setdefault(pre + w.signal, set()).update(pre + a.signal for a in b.reads)
        elif b.kind == "comb":
            for w, rd in b.sig_reads.items():
                sig.setdefault(pre + w, set()).update(pre + x for x in rd)
    memo: dict[str, frozenset] = {}

    def leaves(n: str) -> frozenset:
        if n in memo:
            return memo[n]
        out, seen, todo = set(), set(), [n]
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x)
            if x in storage or x in in_ports:
                out.add(x)
                continue
            if x in sig:
                todo.extend(sig[x])
            else:
                for srcs, _w in drivers.get(x, []):
                    todo.extend(s for s in srcs if s.startswith(pre))
        memo[n] = frozenset(out)
        return memo[n]

    own: dict[str, set] = {}
    for b in seq:
        cr = {b.clock} | {r.signal for r in b.resets}
        for r in b.reg_writes:
            acc = own.setdefault(pre + r, set())
            for x in (b.reg_data_reads if data else b.reg_reads).get(r, []):
                if x not in cr:
                    acc |= leaves(pre + x)
    return own


def stages(design) -> list[Stage]:
    drivers, storage = _graph(design)
    out: list[Stage] = []
    for path, inst in design.instances.items():
        if inst.black_box:
            continue
        pre = path + "."
        ins1 = [pre + p.name for p in inst.ports if p.dir == "in" and p.width == 1]
        outs1 = [pre + p.name for p in inst.ports if p.dir == "out" and p.width == 1]
        insw = [pre + p.name for p in inst.ports if p.dir == "in" and p.width > 1]
        outsw = {pre + p.name: p.width for p in inst.ports if p.dir == "out" and p.width > 1}
        if not (ins1 and outs1 and insw and outsw):
            continue
        regs, local, _nxt = local_view(design, drivers, storage, path)
        nxt = own_view(design, drivers, storage, path)
        blocks = design.blocks_of(path)
        wires = design.wire_exprs(path)
        inactive: dict = {}
        gp: dict[str, list] = {}             # register (relative) -> guard paths
        dread = own_view(design, drivers, storage, path, data=True)   # values read
        for b in blocks:
            if b.kind == "seq":
                inactive.update({r.signal: r.active == "low" for r in b.resets})
                for sig, paths in b.hold_guards().items():
                    gp.setdefault(sig, []).extend(paths)

        def holds(reg: str, env: dict, empty: dict | None = None) -> bool:
            # held when stalled (env), may load once r_out fires (or, given `empty`, when
            # the stage is empty: a half-rate buffer loads only then)
            paths = gp.get(reg[len(pre):], [[]])
            return (not _may_assign(paths, {**inactive, **env}, wires)
                    and (_may_assign(paths, {**inactive, **{**env, r_rel: True}}, wires)
                         or (empty is not None
                             and _may_assign(paths, {**inactive, **empty}, wires))))

        best: dict[str, tuple] = {}          # d_out -> (score, Stage)
        for v_out in outs1:
            lv = local(v_out)
            if len(lv) != 1 or not lv <= regs:
                continue
            [vr] = lv
            for d_out, w in outsw.items():
                for dr in sorted(local(d_out) & regs):
                    d_ins = sorted((d for d in insw if d in nxt.get(dr, ())),
                                   key=lambda d: d not in dread.get(dr, ()))  # loaded first
                    if not d_ins:
                        continue
                    for v_in in ins1:
                        if v_in not in nxt[vr]:
                            continue
                        for r_out in ins1:
                            if r_out == v_in or r_out not in nxt[vr] | nxt[dr]:
                                continue
                            r_rel = r_out[len(pre):]
                            stall = {r_rel: False, vr[len(pre):]: True, v_out[len(pre):]: True}
                            empty = {vr[len(pre):]: False, v_out[len(pre):]: False}
                            if not (holds(vr, stall) and holds(dr, stall, empty)):
                                continue
                            for r_in in outs1:
                                rl = local(r_in)
                                if r_in == v_out or not rl or not rl <= regs | {r_out}:
                                    continue
                                rr = [] if r_out in rl else sorted(rl)
                                if rr and not any(r_out in nxt.get(x, ()) or vr in nxt.get(x, ())
                                                  for x in rr):
                                    continue         # another channel's registered ready
                                skid = next((s for s in sorted(dread.get(dr, ()) & regs)
                                             if s not in (dr, vr)
                                             and d_ins[0] in dread.get(s, ())), None)
                                if any(_miscast(v, _VALID, _READY) for v in (v_in, v_out)) or \
                                        any(_miscast(r, _READY, _VALID) for r in (r_in, r_out)):
                                    continue
                                st = Stage(path, v_in, r_in, d_ins[0], v_out, r_out, d_out,
                                           w, vr, dr, rr, skid)
                                score = sum(name_hint(getattr(st, k), ws) for k, ws in (
                                    ("v_in", _VALID), ("v_out", _VALID), ("r_in", _READY),
                                    ("r_out", _READY)))
                                if d_out not in best or score > best[d_out][0]:
                                    best[d_out] = (score, st)
        out.extend(st for _s, st in best.values())
    return out


def _short(s: str) -> str:
    return s.rpartition(".")[2]


def stage_params(st: Stage) -> dict:
    return {k: _short(getattr(st, k)) for k in ("v_in", "r_in", "d_in", "v_out", "r_out",
                                                 "d_out")} | {
        "width": st.width, "ready": "registered" if st.ready_regs else "comb"}


def _kit_channels(design, path: str) -> dict[str, tuple[str, frozenset]]:
    """Kit channels at instance `path`'s ports: valid pin -> (channel label, payload pins)."""
    from ..kits import match_kits

    out = {}
    for c, _kit, info in match_kits(design.instances[path].ports):
        lbl = f"{info['kit']}:{info['bus']}.{info['channel']}" if "bus" in info \
            else f"{info['kit']}:{info['channel']}"
        out[c.valid] = (lbl, frozenset(c.payload))
    return out


def fold(design, sts: list[Stage]) -> list[list[Stage]]:
    """Stages grouped one per kit channel (plan K6 item 1): stages of one instance that
    share their handshake (v_in r_in v_out r_out) fold when the input valid and the output
    valid are each a kit channel's valid at the instance's ports and every stage's d_in
    and d_out is payload of that channel (an AXI AW slice: 9 stages, one per field, give
    one group). Other stages stay alone. Groups keep the stages' order.
    """
    kc: dict[str, dict] = {}
    groups: dict[tuple, list[Stage]] = {}
    for i, st in enumerate(sts):
        if st.path not in kc:
            kc[st.path] = _kit_channels(design, st.path)
        ch = kc[st.path]
        ci, co = ch.get(_short(st.v_in)), ch.get(_short(st.v_out))
        if ci and co and _short(st.d_in) in ci[1] and _short(st.d_out) in co[1]:
            key = (st.path, st.v_in, st.r_in, st.v_out, st.r_out)
        else:
            key = (i,)
        groups.setdefault(key, []).append(st)
    return list(groups.values())


def fold_params(design, grp: list[Stage]) -> dict:
    """`stage_params` of a group's first stage; a folded group adds its kit channels,
    the field count and the summed width."""
    p = stage_params(grp[0])
    if len(grp) > 1:
        ch = _kit_channels(design, grp[0].path)
        p |= {"width": sum(s.width for s in grp), "fields": len(grp),
              "kit_in": ch[_short(grp[0].v_in)][0], "kit_out": ch[_short(grp[0].v_out)][0]}
    return p


def _uniq(xs) -> list:
    return list(dict.fromkeys(xs))


def match(design) -> list[Match]:
    out = []
    for grp in fold(design, [st for st in stages(design) if not (st.ready_regs and st.skid)]):
        st = grp[0]                      # (skid stages: skid_buffer)
        hint = name_hint(st.v_out, _HINT) or name_hint(st.r_in, _HINT)
        d_outs = ", ".join(_short(s.d_out) for s in grp)
        dregs = ", ".join(_short(s.dreg) for s in grp)
        out.append(Match(
            pattern=NAME, instances=[st.path],
            signals=_uniq([st.v_in, st.r_in, *(s.d_in for s in grp), st.v_out, st.r_out,
                           *(s.d_out for s in grp), st.vreg, *(s.dreg for s in grp)]),
            params=fold_params(design, grp), confidence=0.7 if hint else 0.6,
            evidence=[{"kind": "structural",
                       "ref": f"{_short(st.v_out)} from register {_short(st.vreg)} (reads "
                              f"{_short(st.v_in)}), {d_outs} from {dregs}, "
                              f"stall on {_short(st.r_out)}"}]))
    return out
