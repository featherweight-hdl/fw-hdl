import json
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import Design, build_design

FIX = Path(__file__).parent.parent / "fixtures" / "sv"


@pytest.fixture(scope="module")
def mem():
    return build_design(load([FIX / "memory.sv"], top="memtop"))


def test_memory_two_writers(mem):
    assert list(mem.memories) == ["memtop.m.mem"]
    m = mem.memories["memtop.m.mem"]
    # parameter override W=12 (default 8) changes the memory width
    assert (m.module, m.width, m.depth) == ("mem2w", 12, 16)
    assert [(p.block, p.kind, p.addr, p.enable) for p in m.write_ports] == [
        ("memtop.m:12", "seq", ["addr_a"], [["we_a"]]),
        ("memtop.m:13", "seq", ["addr_b"], [["we_b"]])]
    assert [(p.block, p.kind, p.addr) for p in m.read_ports] == [
        ("memtop.m:14", "comb", ["raddr"]), ("memtop.m:15", "seq", ["raddr"])]
    assert m.writer_modules == ["mem2w"]
    assert mem.cones["memtop.m.dout_s"].leaves == ["memtop.m.mem", "memtop.ra"]


def test_black_box(mem):
    assert mem.instances["memtop.b"].black_box
    assert mem.black_boxes() == {"bbox": {
        "instances": ["memtop.b"],
        "ports": [{"name": "clk", "dir": "in", "width": 1},
                  {"name": "d", "dir": "in", "width": 8},
                  {"name": "q", "dir": "out", "width": 8}]}}
    assert not mem.blocks_of("memtop.b")


def test_round_trip(mem):
    d2 = Design.from_dict(json.loads(json.dumps(mem.to_dict())))
    assert d2.memories == mem.memories
    assert d2.to_dict() == mem.to_dict()
