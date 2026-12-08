"""K2: the generic valid/ready kit (`rv`): descriptor, port recognition, port channels."""
from pathlib import Path

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.kits import list_kits, load_kit, match_ports
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.patterns import match_all
from fw.hdl.analysis.rank.boundaries import boundaries, kit_boundaries
from fw.hdl.analysis.schemas import validate

FIX = Path(__file__).parent.parent / "fixtures"


def test_rv_descriptor_valid():
    assert "rv" in list_kits()
    kit = load_kit("rv")
    assert kit["pin_fmt"] == ["{ch}{field}", "{ch}_{field}"]
    assert kit["channels"][0]["fields"] is None
    assert {f["id"] for f in kit["facts"]} == {"rv_hold", "rv_no_wait", "rv_reset_low", "rv_no_x"}
    assert "source" not in kit                      # hand-written


def test_axi4_example_valid():
    validate("kit", load_kit(FIX / "interfaces" / "axi4.kit.json"))


def test_match_ports_partial():
    ports = [("a_valid", "input"), ("a_ready", "output"), ("a_data", "input"),
             ("avalid", "output"), ("aready", "output"),           # same direction
             ("st_valid", "output"), ("st_tag", "output"),         # no ready
             ("x_ready", "input")]                                 # no valid
    chans, partial = match_ports(ports, load_kit("rv"))
    assert [(c.name, c.role, c.ready, c.variant, c.payload) for c in chans] == [
        ("a", "sink", "a_ready", "rv", ["a_data"]),
        ("st", "source", None, "valid_only", ["st_tag"])]
    reasons = {m.prefix: (m.reason, m.pins) for m in partial}
    assert reasons == {"a": ("valid and ready both output", ["avalid", "aready"]),
                       "x_": ("ready without valid", ["x_ready"])}


def _flat():
    return build_design(load([FIX / "sv" / "kits" / "rv_flat.sv"], top="rv_flat"))


def test_flat_module_port_channels():
    d = _flat()
    kb = {b.id: b for b in kit_boundaries(d)}
    assert set(kb) == {".:s_desc", ".:m_data_t", ".:m_status"}
    st = kb[".:m_status"]          # valid without ready: the receiver is always ready
    assert st.kit["variant"] == "valid_only" and st.kit["role"] == "source"
    assert st.handshake["ready"] is None and st.handshake["ready_ports"] == []
    s = kb[".:s_desc"]
    assert s.kit["role"] == "sink" and s.kit["dir"] == "in"
    assert s.handshake["data"] == ["s_desc_addr", "s_desc_len"]
    assert s.width == 41
    assert kb[".:m_data_t"].kit["role"] == "source"
    assert all(f["by"] == "protocol:rv" for f in s.kit["facts"])
    # the full boundary list carries them, typed and labelled from structure
    full = {b.id: b for b in boundaries(d)}
    assert full[".:s_desc"].kind == "channel"
    assert {"kind": "kit", "ref": "protocol:rv"} in full[".:s_desc"].evidence


def test_kit_ports_never_pin_interface():
    d = _flat()
    names = {p for b in kit_boundaries(d) for p, _ in b.ports}
    for m in match_all(d, ["pin_interface"]):
        assert not names & {p.lstrip(".") for p in m.params["ports"]}
