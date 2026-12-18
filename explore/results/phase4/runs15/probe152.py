import sys, runpy
from zuspec.synth.passes import loans
orig = loans.put_from_state
def pfs(blk, port, cond=False):
    r = orig(blk, port, cond)
    print("FROMSTATE", "0c" if cond else "0s", port, r[0], "->", r[3] or "ACCEPT", file=sys.stderr, flush=True)
    return r
loans.put_from_state = pfs
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
