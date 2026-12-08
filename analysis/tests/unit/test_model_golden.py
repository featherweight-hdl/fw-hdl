"""Golden summary of wb_dma's design model (plan section 5, M1 tests)."""
import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design

from test_frontend_load import WB_DMA, WB_DMA_PARAMS


def summary(d) -> dict:
    blocks: dict[str, dict[str, int]] = {}
    for b in d.blocks:
        per = blocks.setdefault(d.instances[b.instance].module, {})
        per[b.kind] = per.get(b.kind, 0) + 1
    return {
        "instances": len(d.instances),
        "bodies": len({b.instance for b in d.blocks}),
        "blocks": len(d.blocks),
        "blocks_by_module": dict(sorted(blocks.items())),
        "registers": len(d.cones),
        "max_depth": max(c.depth for c in d.cones.values()),
        "handshakes": len(d.handshakes),
        "memories": len(d.memories),
        "black_boxes": sorted(d.black_boxes()),
        "clocks": sorted({c for cr in d.clock_resets.values() for c in cr.clocks}),
        "errors": [x for x in d.diagnostics if x.startswith("error")],
    }


# 83 real instances (root.visit's 84th is an uninstantiated placeholder); 42 analyzed
# bodies. The "latch" blocks are comb always blocks without a full else/default. Net
# declaration initializers are assign blocks: wb_dma_top.v:339, wb_dma_de.v:245-248.
GOLDEN = {
    "instances": 83,
    "bodies": 42,
    "blocks": 2372,
    "blocks_by_module": {
        "wb_dma_ch_arb": {"comb": 2, "seq": 1},
        "wb_dma_ch_pri_enc": {"comb": 1, "seq": 3, "latch": 1},
        "wb_dma_ch_rf": {"comb": 930, "seq": 837},
        "wb_dma_ch_sel": {"comb": 382, "seq": 37, "latch": 11},
        "wb_dma_de": {"seq": 20, "comb": 89},
        "wb_dma_inc30r": {"seq": 1, "comb": 2},
        "wb_dma_pri_enc_sub": {"comb": 8, "latch": 2},
        "wb_dma_rf": {"comb": 10, "seq": 6},
        "wb_dma_top": {"comb": 11},
        "wb_dma_wb_mast": {"comb": 4, "seq": 5},
        "wb_dma_wb_slv": {"comb": 4, "seq": 5},
    },
    "registers": 656,
    "max_depth": 5,
    "handshakes": 5,
    "memories": 0,          # wb_dma has no unpacked arrays (register files are flat regs)
    "black_boxes": [],
    "clocks": ["clk"],
    "errors": [],
}


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
def test_wb_dma_golden():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    ld = load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
              keyword_shim="1364-2001")
    assert summary(build_design(ld)) == GOLDEN
