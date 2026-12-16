"""9.1a: refinement loop v0 (zuspec.synth.explore.refine) on macN / macNcs.

For each (design, node, FOLD, STAGES): start from the model-only placement
(phase-3 stage model, min-max over boundaries 0..T) and from the fixed RTL rule;
run the loop (F2 at the node's aggressive period, worst path -> boundary ->
move a cut); every candidate passes the self-checking tb before F2.
Writes refine_macN.json and prints the per-iteration tables.

Run from the repo root:
  direnv exec . python3 explore/results/phase4/refine_macN.py [design] [node] [FOLD:STAGES ...]
"""
import itertools, json, os, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'phase3'))
import macN_model as mn
import mulN_model as mm
from zuspec.synth.proc.delay import DelayModel
from zuspec.synth.explore import refine as rf
from zuspec.synth.explore.db import ExploreDB
from zuspec.synth.explore.evaluate import evaluate
from zuspec.synth.explore.space import Space, emit_variant

FLOW = 'examples/explore/rungs'
PER = {'sky130hd': 4000, 'asap7': 500}
RPT = '/tmp/b9/refine'


def T_of(S):
    return len(mm.structure(*mn.CFG, S, segs_only=True)) - 2


NL = mn.nlev(mn.W)


def boundary_of(T):
    def f(name):
        b = rf.reg_base(name)
        m = re.search(r'\babnd\[(\d+)\]', b)
        if m:
            return NL + int(m.group(1))
        m = re.search(r'\bbnd\[(\d+)\]', b)
        if m:
            return int(m.group(1))
        if re.match(r'(op_a|op_b|cnt|k)$', b) or 'kpipe' in b:
            return -1
        return T + 1                 # accumulator / read-add / output regs
    return f


def model_cuts(m, c, fold, S):
    s = mn.segs(fold, S, False)      # macNcs: the loop tail is a 3:2 (cheap)
    T = T_of(S)
    best, bp = None, float('inf')
    for cuts in itertools.combinations(range(T + 1), S):
        v = mn.pred(m, c, mn.group(s, set(cuts)))
        if v < bp - 1e-9:
            best, bp = cuts, v
    return tuple(best), bp


class Runner:
    def __init__(self, design, pdk, fold, S, db):
        self.design, self.pdk, self.fold, self.S, self.db = design, pdk, fold, S, db
        self.sp = Space.load(FLOW, design)
        for n in ('CUTA', 'CUTB'):
            self.sp.params.setdefault(n, {'domain': [], 'kind': 'implementation'})
        os.makedirs(RPT, exist_ok=True)

    def choices(self, cuts):
        a, b = rf_mask(cuts)
        return {'WIDTH': 32, 'FOLD': self.fold, 'STAGES': self.S, 'CUTA': a, 'CUTB': b}

    def emit(self, cuts):
        return emit_variant(FLOW, self.design, self.choices(cuts), space=self.sp)

    def check(self, cuts):
        name = self.emit(cuts)
        d = f'{FLOW}/designs/{name}'
        with tempfile.TemporaryDirectory() as t:
            r = subprocess.run(['iverilog', '-g2012', f'-DDUT={name}', '-o', f'{t}/sim', f'{d}/tb/tb.v',
                                f'{d}/{name}.v', f'{d}/mulN_core.v'], capture_output=True, text=True)
            if r.returncode:
                return 'ELAB ' + r.stderr[-200:].replace('\n', ' ')
            r = subprocess.run(['vvp', '-n', f'{t}/sim'], capture_output=True, text=True)
            ln = [x for x in r.stdout.splitlines() if x.startswith(('PASS', 'FAIL', 'MISMATCH'))]
            return ln[-1][:40] if ln else 'NOOUT'

    def evaluate(self, cuts):
        name = self.emit(cuts)
        rp = f'{RPT}/{name}.{self.pdk}.{PER[self.pdk]}.rpt'
        ev, hit = evaluate(self.db, FLOW, name, 'F2', self.pdk, PER[self.pdk],
                           rerun=False)
        if hit and not os.path.isfile(rp):
            ev, hit = evaluate(self.db, FLOW, name, 'F2', self.pdk, PER[self.pdk], rerun=True)
        if not hit:
            shutil.copy(f'{FLOW}/rundir/rungs.f2/1_report.log', rp)
        q = ev.get('qor', ev)
        per = q.get('achieved_period_ps') or (PER[self.pdk] - q.get('wns_ps', 0))
        return {'period': float(per), 'area': q.get('cell_area_um2') or q.get('area_um2'),
                'report': open(rp).read()}


def rf_mask(cuts):
    a = sum(1 << b for b in cuts if b < 31)
    b = sum(1 << (x - 31) for x in cuts if x >= 31)
    return a, b


def main():
    design = sys.argv[1] if len(sys.argv) > 1 else 'macNcs'
    pdk = sys.argv[2] if len(sys.argv) > 2 else 'asap7'
    cfgs = [tuple(int(x) for x in a.split(':')) for a in sys.argv[3:]] or [(1, 2), (1, 3)]
    coef = json.load(open('explore/results/phase3/mulN_model.json'))[pdk]['coef']['scale+fanout']
    m = DelayModel.load(mn.NODEF2[pdk])
    out_p = 'explore/results/phase4/refine_macN.json'
    out = json.load(open(out_p)) if os.path.isfile(out_p) else {}
    with ExploreDB('explore/db/explore.sqlite') as db:
        for fold, S in cfgs:
            T = T_of(S)
            mc, mp = model_cuts(m, coef, fold, S)
            fc = tuple(mn.fixed(fold, S))
            run = Runner(design, pdk, fold, S, db)
            rec = {'T': T, 'model_cuts': mc, 'model_pred': mp, 'fixed_cuts': fc, 'runs': {}}
            for start, c0 in (('model', mc), ('fixed', fc)):
                print(f'\n### {design} {pdk} @{PER[pdk]} FOLD {fold} S {S} T {T}: start {start} {list(c0)}',
                      flush=True)
                res = rf.refine(run.evaluate, boundary_of(T), c0, T, check=run.check,
                                noise=0.03, max_iter=6, log=lambda s: print('  ' + s, flush=True))
                print(res.table(), flush=True)
                rec['runs'][start] = {'best': res.best, 'best_period': res.best_period,
                                      'evals': sum(1 for s in res.history if s.period is not None),
                                      'table': res.table()}
            out[f'{design}/{pdk}/F{fold}S{S}'] = rec
            json.dump(out, open(out_p, 'w'), indent=1)


if __name__ == '__main__':
    main()
