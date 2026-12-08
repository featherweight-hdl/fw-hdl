"""Candidate annotations and draft boundary contracts, written beside report.json.

Interfaces (docs/design/analysis-interfaces.md sections 1 and 2):
- `fw_hdl_annotations.yaml`: the side-file form of the module annotation, `module -> {role:
  candidate, region, contract}`. The analysis never edits sources; this file is the patch.
- `contracts/<module>.contract.yaml`: one per consumer module of a boundary a finding names
  (`critical_path_at_boundary`). The tool writes only `label`, `kind`, `negative` and
  `evidence`; designer `facts` are left for the confirm skill.
- a port channel a kit recognized (report boundary with `kit`) goes in the top module's
  contract, id `<bus>.<ch>-><top>` (input) or `<top>-><bus>.<ch>` (output), with the kit's
  facts already in (`{stmt, by: protocol:<kit>#<id>, kit_rev, assertion}`, see
  `kit_fact_entry`): the match is the confirmation, the kit rev dates it. The top gets
  no candidate annotation.

Both are built from the canonical report dict (`json.loads(dumps(report))`) and the design, so
the output follows the report's order and is byte-identical across runs.

Which modules get a candidate annotation (first citation wins `region`):
- the instances of `recurrence_on_critical_path` findings and the consumer of each
  `critical_path_at_boundary` finding, in report order;
- then the top `TOP_MATCHES` positive matches whose instances are all one module (matches
  spread over many modules, such as held reads, are boundary questions, not module ones).
Top and black-box modules are skipped.

A draft boundary with no handshake gets `kind: held` and `label` from the report (usually
`unknown`); both are to be confirmed, as the file header says.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

ANNOTATIONS = "fw_hdl_annotations.yaml"
CONTRACTS = "contracts"
TOP_MATCHES = 10
MODULE_FINDINGS = ("recurrence_on_critical_path", "critical_path_at_boundary")

CONTRACT_HEADER = (
    "# Draft boundary contract from fw-hdl-analyze survey (analysis-interfaces.md section 2).\n"
    "# label and kind are the tool's guesses: confirm them with the rtl-confirm skill, which\n"
    "# also writes facts. The tool never promotes a label on its own.\n")
ANNOTATION_HEADER = (
    "# Candidate module annotations from fw-hdl-analyze survey (side-file form,\n"
    "# analysis-interfaces.md section 1). region names the report.json finding or match.\n")


def _module_of(design, path: str) -> str | None:
    i = design.instances.get(path)
    if i is None or i.black_box or path in design.top:
        return None
    return i.module


def _signals(b: dict) -> list[str]:
    return sorted({c for _, c in b["ports"]})


@lru_cache(maxsize=None)
def _kit(name: str) -> dict:
    from fw.hdl.analysis.kits import load_kit

    return load_kit(name)


def kit_fact_entry(kit: str | dict, fact_id: str) -> dict:
    """Contract form of fact `fact_id` of `kit` (a shipped kit's name, or a descriptor).

    `kit_rev` is the kit's source rev, or `v<version>` for a hand-written kit (rv);
    `assertion` is the fact's checker carrier, when it has one.
    """
    k = _kit(kit) if isinstance(kit, str) else kit
    f = next((f for f in k["facts"] if f["id"] == fact_id), None)
    if f is None:
        raise KeyError(f"kit {k['kit']} has no fact {fact_id!r} "
                       f"(have: {', '.join(x['id'] for x in k['facts'])})")
    rev = k["source"]["rev"] if k.get("source") else f"v{k['version']}"
    e = {"stmt": f["stmt"], "by": f"protocol:{k['kit']}#{fact_id}", "kit_rev": rev}
    chk = [c["ref"] for c in f.get("carriers", []) if c["kind"] == "checker"]
    if chk:
        e["assertion"] = chk[0]
    return e


def _kit_contract_boundary(b: dict, n: int, top: str) -> dict:
    ch = b["id"].split(":", 1)[1] or b["handshake"]["valid"]
    bid = f"{ch}->{top}" if b["kit"]["dir"] == "in" else f"{top}->{ch}"
    facts = []
    for f in b["kit"]["facts"]:
        kname, fid = f["by"].removeprefix("protocol:").split("#", 1)
        facts.append(kit_fact_entry(kname, fid))
    return {"id": bid, "signals": _signals(b), "label": b["label"], "kind": "channel",
            "facts": facts, "negative": None,
            "evidence": [{"kind": "structural", "ref": f"report.json#/boundaries/{n}"}]
            + list(b["evidence"])}


def build_contracts(report: dict, design) -> dict[str, dict]:
    """Module -> contract dict: every boundary a finding names (consumer module), and every
    kit port channel (top module)."""
    bidx = {b["id"]: n for n, b in enumerate(report["boundaries"])}
    mods = {}
    for fn, f in enumerate(report["findings"]):
        bid = f.get("boundary")
        if bid is None or bid not in bidx:
            continue
        b = report["boundaries"][bidx[bid]]
        cons = _module_of(design, b["consumer"])
        if cons is None:
            continue
        prod = _module_of(design, b["producer"]) or "top"
        c = mods.setdefault(cons, {"module": cons, "boundaries": {}})
        e = c["boundaries"].get(bid)
        if e is None:
            e = c["boundaries"][bid] = {
                "id": f"{prod}->{cons}", "signals": _signals(b), "label": b["label"],
                "kind": b["kind"] or ("channel" if b.get("handshake") else "held"),
                "negative": None,
                "evidence": [{"kind": "structural", "ref": f"report.json#/boundaries/{bidx[bid]}"}]
                + list(b["evidence"]),
            }
        e["evidence"].append({"kind": "report", "ref": f"report.json#/findings/{fn}"})
    for n, b in enumerate(report["boundaries"]):
        if not b.get("kit"):
            continue
        top = design.instances[b["producer"]].module
        c = mods.setdefault(top, {"module": top, "boundaries": {}})
        c["boundaries"][b["id"]] = _kit_contract_boundary(b, n, top)
    return {m: {"module": m, "boundaries": list(c["boundaries"].values())}
            for m, c in mods.items()}


def build_annotations(report: dict, design, contracts: dict | None = None) -> dict[str, dict]:
    """Module -> candidate annotation (side-file form)."""
    if contracts is None:
        contracts = build_contracts(report, design)
    out: dict[str, dict] = {}

    def add(path: str, region: str):
        m = _module_of(design, path)
        if m is None or m in out:
            return
        a = {"role": "candidate", "region": region}
        if m in contracts:
            a["contract"] = f"{CONTRACTS}/{m}.contract.yaml"
        out[m] = a

    for f in report["findings"]:
        if f["kind"] == "recurrence_on_critical_path":
            for p in f["instances"]:
                add(p, f["id"])
        elif f["kind"] == "critical_path_at_boundary" and f["instances"]:
            add(f["instances"][-1], f["id"])
    pos = [m for m in report["matches"] if m["group"] == "positive"][:TOP_MATCHES]
    for m in pos:
        insts = m["match"]["instances"]
        if insts and len({_module_of(design, p) for p in insts}) == 1:
            add(insts[0], m["key"])
    tops = {design.instances[t].module for t in design.top}
    for m in contracts:                       # a contract without a finding module (unlikely)
        if m not in tops:                     # kit port channels: the top is no candidate
            out.setdefault(m, {"role": "candidate", "contract": f"{CONTRACTS}/{m}.contract.yaml"})
    return out


def _dump(obj) -> str:
    return yaml.safe_dump(obj, sort_keys=False, default_flow_style=False, width=100)


def write_candidates(report: dict, design, outdir: str | Path, *,
                     validate: bool = True) -> list[Path]:
    """Write the annotation side-file and contracts under `outdir`; return paths written."""
    contracts = build_contracts(report, design)
    annots = build_annotations(report, design, contracts)
    if validate:
        from fw.hdl.analysis.schemas import validate as _v
        _v("annotation", annots)
        for c in contracts.values():
            _v("contract", c)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    p = out / ANNOTATIONS
    p.write_text(ANNOTATION_HEADER + (_dump(annots) if annots else "{}\n"))
    paths.append(p)
    for m in sorted(contracts):
        p = out / CONTRACTS / f"{m}.contract.yaml"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(CONTRACT_HEADER + _dump(contracts[m]))
        paths.append(p)
    return paths
