"""Record a designer's answer in a draft boundary contract (plan section 5 M5, item 5b).

Interfaces (docs/design/analysis-interfaces.md section 2): a yes appends a fact
`{stmt, by: designer, date, assertion}` to `boundaries[].facts`; a no sets
`negative: {reason, evidence, by: designer}`. Only these two writers touch `facts` or a
designer-authored `negative`; the survey never does.

The assertion is built from the boundary's `kind`:
- channel: `<valid> && !<ready> |=> $stable({data}) && <valid>`, data = the boundary's
  signals other than valid and ready (both named by the caller: a contract does not record
  which signal is which);
- held: `<enable> |-> $stable({signals})`, enable named by the caller (the busy signal).

`label` is left as it is: the fact is the promotion, and the tool never promotes a label.
The file is rewritten in place, keeping its leading comment block, after schema validation.
An identical fact (same stmt and assertion) is a no-op, so re-running a confirm is safe.
"""
from __future__ import annotations

import datetime
from pathlib import Path

import yaml

from fw.hdl.analysis.emit.candidates import _dump


class ConfirmError(ValueError):
    pass


def _read(path: Path) -> tuple[str, dict]:
    text = path.read_text()
    header = []
    for line in text.splitlines(keepends=True):
        if not line.startswith("#"):
            break
        header.append(line)
    return "".join(header), yaml.safe_load(text)


def _write(path: Path, header: str, contract: dict) -> None:
    from fw.hdl.analysis.schemas import validate

    validate("contract", contract)
    path.write_text(header + _dump(contract))


def _boundary(contract: dict, boundary_id: str) -> dict:
    for b in contract["boundaries"]:
        if b["id"] == boundary_id:
            return b
    ids = ", ".join(b["id"] for b in contract["boundaries"])
    raise ConfirmError(f"no boundary {boundary_id!r} in {contract['module']} (have: {ids})")


def _check_by(by: str) -> None:
    if by != "designer":
        raise ConfirmError(f"--by must be 'designer' (got {by!r}): only a designer confirms")


def _bundle(sigs: list[str]) -> str:
    return sigs[0] if len(sigs) == 1 else "{" + ", ".join(sigs) + "}"


def assertion_for(b: dict, *, enable: str | None = None, valid: str | None = None,
                  ready: str | None = None) -> str:
    """SVA text for boundary `b` (see module doc)."""
    sigs = list(b["signals"])
    if b["kind"] == "channel":
        if not valid or not ready:
            raise ConfirmError(f"channel boundary {b['id']} needs --valid and --ready")
        data = [s for s in sigs if s not in (valid, ready)]
        if not data:
            raise ConfirmError(f"channel boundary {b['id']} has no data signals")
        return f"{valid} && !{ready} |=> $stable({_bundle(data)}) && {valid}"
    if b["kind"] == "held":
        if not enable:
            raise ConfirmError(f"held boundary {b['id']} needs --enable (the busy signal)")
        return f"{enable} |-> $stable({_bundle([s for s in sigs if s != enable])})"
    raise ConfirmError(f"boundary {b['id']} is kind {b['kind']!r}: no fact to assert")


def confirm_fact(contract: str | Path, boundary_id: str, stmt: str, by: str, date: str, *,
                 enable: str | None = None, valid: str | None = None,
                 ready: str | None = None) -> bool:
    """Append a designer fact; return False when the identical fact is already there."""
    _check_by(by)
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        raise ConfirmError(f"date {date!r} is not YYYY-MM-DD") from None
    path = Path(contract)
    header, c = _read(path)
    b = _boundary(c, boundary_id)
    if b.get("negative") and b["negative"].get("by") == "designer":
        raise ConfirmError(f"boundary {boundary_id} already has a designer negative")
    fact = {"stmt": stmt, "by": by, "date": date,
            "assertion": assertion_for(b, enable=enable, valid=valid, ready=ready)}
    facts = b.setdefault("facts", [])
    if any(f["stmt"] == stmt and f.get("assertion") == fact["assertion"] for f in facts):
        return False
    facts.append(fact)
    _write(path, header, c)
    return True


def confirm_negative(contract: str | Path, boundary_id: str, reason: str, by: str, *,
                     evidence: str | None = None) -> bool:
    """Set a designer negative; return False when the identical one is already there."""
    _check_by(by)
    path = Path(contract)
    header, c = _read(path)
    b = _boundary(c, boundary_id)
    if b.get("facts"):
        raise ConfirmError(f"boundary {boundary_id} already has designer facts")
    neg = {"reason": reason, "by": by}
    if evidence:
        neg = {"reason": reason, "evidence": evidence, "by": by}
    if b.get("negative") == neg:
        return False
    b["negative"] = neg
    _write(path, header, c)
    return True
