"""fw-hdl SV skeleton for the module of one survey finding (plan section 5 "M7").

`scaffold(loaded, design, report, finding, outdir)` writes two files for the module of the
finding's first instance, following the `fw-hdl` skill and AGENTS.md's SV style:
- `<module>_fw_pkg.sv`: the package; includes `fw_hdl_macros.svh` before it and the class file;
- `<module>_fw.svh`: one component class, `<module>_fw`.

The class has a `fw_input`/`fw_output` per RTL port except the clocks and resets (those come
from domains, inherited from the parent), a `fw_signal` per register, and `step()`, `comb()`
and `reset_state()` whose bodies are `TODO`s with the original RTL blocks quoted as comments.
Each boundary of the instance is listed as a comment with its label. A channel boundary (the
report found its valid/ready handshake, or its contract in `contracts/<module>.contract.yaml`
is confirmed `kind: channel` by the designer) becomes one `fw_rv_if` bundle in place of its
valid, ready and data ports: `fw_bundle` on the producer side, `fw_mirror` on the consumer
side, `T` the data width. Other boundaries stay ports with a TODO. Child instances are listed,
not modelled. No behavior is expected; the check is that `fw.hdl.fe.sv.scan` accepts the files.

A third file, `fw_hdl_annotations.yaml`, is the side-file patch (analysis-interfaces.md
section 1) marking the RTL module `role: reference` with the skeleton as its `src`.

`finding` is a match key (`recurrence:wb_dma_top.u2.adr0_cnt`) or a finding id
(`critical_path_at_boundary:0`) from report.json.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from fw.hdl.analysis.model.instances import _child_instances


class ScaffoldError(ValueError):
    pass


def resolve_finding(report: dict, finding: str) -> tuple[list[str], list[str]]:
    """(instance paths, signal ids) of a match key or finding id."""
    for m in report.get("matches", []):
        if m.get("key") == finding:
            return list(m["match"].get("instances", [])), list(m["match"].get("signals", []))
    for f in report.get("findings", []):
        if f.get("id") == finding:
            return list(f.get("instances", [])), list(f.get("signals", []))
    raise ScaffoldError(f"no match key or finding id {finding!r} in the report")


def _find_instance(loaded, path: str):
    todo = list(loaded.root.topInstances)
    while todo:
        sym = todo.pop()
        p = str(sym.hierarchicalPath)
        if p == path:
            return sym
        if path.startswith(p + "."):
            todo.extend(_child_instances(sym.body))
    raise ScaffoldError(f"instance {path} not found in the RTL")


def _ident(name: str) -> str:
    return re.sub(r"\W", "_", name)


def _ty(width: int) -> str:
    return "bit" if width == 1 else f"bit [{width - 1}:0]"


def _quote(text: str, indent: str) -> list[str]:
    return [f"{indent}// | {ln.rstrip()}" if ln.strip() else f"{indent}// |"
            for ln in text.strip("\n").splitlines()]


_START = re.compile(r"\s*(always|assign|initial|final)\b")


_VALID = re.compile(r"(^|_)(valid|vld)$")
_READY = ("ready", "rdy")


def _confirmed(contracts: Path | None, design, b: dict) -> bool:
    """The boundary's contract records a designer fact and no negative, as a channel."""
    if contracts is None:
        return False
    cons = design.instances.get(b["consumer"])
    prod = design.instances.get(b["producer"])
    if cons is None or prod is None:
        return False
    f = Path(contracts) / f"{cons.module}.contract.yaml"
    if not f.is_file():
        return False
    pm = "top" if b["producer"] in design.top else prod.module
    for cb in (yaml.safe_load(f.read_text()) or {}).get("boundaries", []):
        if cb.get("id") == f"{pm}->{cons.module}":
            return cb.get("kind") == "channel" and bool(cb.get("facts")) \
                and cb.get("negative") is None
    return False


def _channel(b: dict, path: str, inst, design, contracts) -> dict | None:
    """{valid, ready, data, role, how} for this instance's side of a channel boundary."""
    own = 0 if b["producer"] == path else 1
    pnames = {p.name: p for p in inst.ports}
    h = b.get("handshake")
    if h:
        hs = 0 if h["side"] == "producer" else 1
        valid = next((p[own] for p in b["ports"] if p[hs] == h["valid"]), None)
        ready = h["ready_ports"][1 - own]           # [consumer port, producer port]
        how = "handshake found"
    elif _confirmed(contracts, design, b):
        valid = next((p[own] for p in b["ports"] if _VALID.search(p[own])), None)
        pre = _VALID.sub(r"\1", valid) if valid else ""
        ready = next((pre + r for r in _READY if pre + r in pnames), None)
        how = "designer-confirmed contract"
    else:
        return None
    data = [p[own] for p in b["ports"] if p[own] != valid]
    # a parent's side is a net, not a port: only a child's own ports become a bundle
    if valid is None or ready is None or not all(n in pnames for n in [valid, ready, *data]):
        return None
    return {"valid": valid, "ready": ready, "data": data, "how": how,
            "role": "fw_bundle" if own == 0 else "fw_mirror",
            "width": sum(pnames[n].width for n in data) or 1}


def _rtl_blocks(body, loaded) -> list[tuple[str, int, str]]:
    """(kind, line, source text) of each process and continuous assign, in source order."""
    out = []
    for m in body:
        k = m.kind.name
        if k not in ("ProceduralBlock", "ContinuousAssign") or m.syntax is None:
            continue
        line = loaded.line_of(m.location)
        if k == "ContinuousAssign":
            kind = "comb"
        else:
            pk = m.procedureKind.name
            kind = "comb" if pk in ("AlwaysComb", "AlwaysLatch") else "init" \
                if pk in ("Initial", "Final") else "seq" if pk == "AlwaysFF" else None
            if kind is None:   # plain always: by its timing control
                kind = "seq" if "edge" in str(m.syntax).split(")")[0] else "comb"
        text = str(m.syntax).splitlines()
        if k == "ContinuousAssign":   # the syntax is the assignment alone
            text = ["assign " + str(m.syntax).strip() + ";"]
        first = next((i for i, ln in enumerate(text) if _START.match(ln)), 0)
        out.append((kind, line, "\n".join(text[first:])))
    return out


def render(loaded, design, report: dict, finding: str,
           contracts: str | Path | None = None) -> dict[str, str]:
    """File name -> text. `contracts`: the survey's contracts/ directory (optional)."""
    insts, signals = resolve_finding(report, finding)
    if not insts:
        raise ScaffoldError(f"{finding} names no instance")
    path = insts[0]
    inst = design.instances[path]
    if inst.black_box:
        raise ScaffoldError(f"{path} ({inst.module}) is a black box")
    sym = _find_instance(loaded, path)
    body = sym.body
    bpath = design.body_of.get(path, path)
    cr = design.clock_resets.get(bpath)
    domain_pins = set(cr.clocks) | {r.signal for r in cr.resets} if cr else set()
    pnames = {p.name for p in inst.ports}
    # an output port written in a clocked block is the register itself
    regs = [s for s, k in design.signals.get(bpath, {}).items()
            if k in ("reg", "mixed") and s.split(".")[0].split("[")[0] not in pnames]
    widths = {}
    for s in regs:
        v = body.lookupName(s.split(".")[0].split("[")[0])
        widths[s] = int(v.type.bitWidth) if v is not None else 1
    bnds = [b for b in report.get("boundaries", [])
            if path in (b.get("producer"), b.get("consumer"))]
    chans = {b["id"]: c for b in bnds
             if (c := _channel(b, path, inst, design, contracts)) is not None}
    in_chan = {n for c in chans.values() for n in [c["valid"], c["ready"], *c["data"]]}
    ports = [p for p in inst.ports if p.name not in domain_pins and p.name not in in_chan]
    taken = {_ident(p.name) for p in ports}
    for c in chans.values():
        n = _ident(_VALID.sub("", c["valid"])) or "ch"
        while n in taken:
            n += "_ch"
        c["name"] = n
        taken.add(n)
    reg_ids = {}
    for s in regs:
        n = _ident(s)
        reg_ids[s] = n if n not in taken else n + "_r"
        taken.add(reg_ids[s])

    cls, pkg = f"{inst.module}_fw", f"{inst.module}_fw_pkg"
    src = f"{Path(inst.module_src.file).name}:{inst.module_src.line}" if inst.module_src else "?"
    blocks = _rtl_blocks(body, loaded)
    has = {k: any(b[0] == k for b in blocks) for k in ("seq", "comb")}
    impl = ["fw_reset_state_if", "fw_step_if"] if has["seq"] else []
    impl += ["fw_comb_if"] if has["comb"] else []

    L = [f"// fw-hdl skeleton of {inst.module} ({src}), instance {path}.",
         f"// Generated by fw-hdl-analyze scaffold for {finding}. Edit freely: the TODOs",
         "// hold the original RTL; nothing here is expected to behave like it yet.",
         f"// Clocks and resets ({', '.join(sorted(domain_pins)) or 'none'}) are domains,"
         " inherited from the parent.",
         "//"]
    if signals:
        L.append(f"// Finding signals: {', '.join(signals)}")
    for b in bnds:
        other = b["consumer"] if b["producer"] == path else b["producer"]
        side = "out to" if b["producer"] == path else "in from"
        sigs = ", ".join(p[0] if b["producer"] == path else p[1] for p in b.get("ports", []))
        L.append(f"// Boundary {b['id']} ({side} {other}, label {b.get('label')}): {sigs}")
        c = chans.get(b["id"])
        if c is not None:
            L.append(f"//   channel ({c['how']}): {c['role']} {c['name']}, valid {c['valid']},"
                     f" ready {c['ready']}, data {{{', '.join(c['data'])}}}")
    if len(chans) < len(bnds):
        L.append("//   TODO: at each other boundary that tolerates latency, replace its ports"
                 " with a channel (fw_rv_if bundle).")
    kids = [design.instances[c] for c in inst.children if c in design.instances]
    for k in kids:
        L.append(f"// Child {k.path.rsplit('.', 1)[-1]} ({k.module}): TODO model or wrap"
                 " (fw_extern_if); its logic is not below.")
    L.append(f"class {cls} extends fw_component"
             + (" implements " + ", ".join(impl) if impl else "") + ";")
    L.append(f"    `fw_component_utils({cls})")
    L.append("")
    for p in ports:
        d = {"in": "fw_input", "out": "fw_output"}.get(p.dir, "fw_inout")
        L.append(f"    {d} #({_ty(p.width)}) {_ident(p.name)};")
    for c in chans.values():
        L.append(f"    {c['role']} #(fw_rv_if #({_ty(c['width'])})) {c['name']};")
    for s in regs:
        L.append(f"    fw_signal #({_ty(widths[s])}) {reg_ids[s]};   // RTL reg {s}")
    L.append("")
    L.append("    virtual function void build();")
    for p in ports:
        d = {"in": "fw_input", "out": "fw_output"}.get(p.dir, "fw_inout")
        n = _ident(p.name)
        L.append(f'        {n} = {d} #({_ty(p.width)})::create("{n}", this);')
    for c in chans.values():
        t = f"{c['role']} #(fw_rv_if #({_ty(c['width'])}))"
        L.append(f'        {c["name"]} = {t}::create("{c["name"]}", this);')
    for s in regs:
        n = reg_ids[s]
        L.append(f'        {n} = fw_signal #({_ty(widths[s])})::create("{n}", this);')
    L.append("    endfunction")
    if has["seq"]:
        L += ["", "    virtual function void reset_state();",
              "        // TODO: reset values (the reset branches of the blocks in step())",
              "    endfunction"]
    for kind, fn in (("seq", "step"), ("comb", "comb")):
        if not has[kind]:
            continue
        L += ["", f"    virtual function void {fn}();",
              f"        // TODO: {'registers' if kind == 'seq' else 'combinational logic'}"
              f" of {inst.module}; original RTL:"]
        for k2, line, text in blocks:
            if k2 == kind:
                L.append(f"        // {Path(inst.module_src.file).name if inst.module_src else ''}"
                         f":{line}")
                L += _quote(text, "        ")
        L.append("    endfunction")
    L += ["endclass", ""]
    pkg_text = "\n".join([
        f"// fw-hdl package of the {inst.module} skeleton (fw-hdl-analyze scaffold, {finding}).",
        '`include "fw_hdl_macros.svh"',
        f"package {pkg};",
        "    import fw_hdl_pkg::*;",
        "    import fw_hdl_std_pkg::*;",
        "",
        f'    `include "{cls}.svh"',
        f"endpackage : {pkg}", ""])
    ann = {"role": "reference", "src": f"{pkg}.sv::{cls}"}
    if contracts is not None and (Path(contracts) / f"{inst.module}.contract.yaml").is_file():
        ann["contract"] = f"{Path(contracts).name}/{inst.module}.contract.yaml"
    ann_text = ("# fw-hdl-analyze scaffold: side-file patch (analysis-interfaces.md section 1).\n"
                "# Merge into the filelist directory's fw_hdl_annotations.yaml.\n"
                + yaml.safe_dump({inst.module: ann}, sort_keys=False))
    return {f"{pkg}.sv": pkg_text, f"{cls}.svh": "\n".join(L),
            "fw_hdl_annotations.yaml": ann_text}


def write_scaffold(loaded, design, report: dict, finding: str,
                   outdir: str | Path, contracts: str | Path | None = None) -> list[Path]:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, text in render(loaded, design, report, finding, contracts).items():
        (out / name).write_text(text)
        paths.append(out / name)
    return paths
