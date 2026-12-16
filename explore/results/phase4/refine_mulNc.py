"""9.1a: refinement loop v0 on mulNc (W16 pipelined multiplier, explicit cuts).

Second design for the loop (fw-des has no explicit cut knob; see phase4.md 9.1).
Starts from the 3.4a model cuts and the fixed rule (explore/results/phase3/mulN_cuts.json).

  direnv exec . python3 explore/results/phase4/refine_mulNc.py <node> <ppg_red_final_S> ...
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import refine_macN as rm
from zuspec.synth.explore import refine as rf
from zuspec.synth.explore.db import ExploreDB

FLOW = rm.FLOW
PER = {'sky130hd': 1500, 'asap7': 300}


def al_of(final):
    pw, lg = 32, 5
    return {'ripple': pw - 1, 'bk': 2 * lg - 1}.get(final, lg)


def boundary_of(NL, T):
    def f(name):
        b = rf.reg_base(name)
        m = re.search(r'\babnd\[(\d+)\]', b)
        if m:
            return NL + int(m.group(1))
        m = re.search(r'\bbnd\[(\d+)\]', b)
        if m:
            return int(m.group(1))
        if re.match(r'(a_q|b_q)$', b):
            return -1
        return T + 1
    return f


class Runner(rm.Runner):
    def __init__(self, pdk, cfg, S, db):
        self.ppg, self.red, self.final = cfg
        super().__init__('mulNc', pdk, 0, S, db)
        self.per = PER[pdk]

    def choices(self, cuts):
        a, b = rm.rf_mask(cuts)
        return {'WIDTH': 16, 'PPG': self.ppg, 'RED': self.red, 'FINAL': self.final,
                'STAGES': self.S, 'CUTA': a, 'CUTB': b}

    def check(self, cuts):
        import subprocess, tempfile
        name = self.emit(cuts)
        d = f'{FLOW}/designs/{name}'
        with tempfile.TemporaryDirectory() as t:
            r = subprocess.run(['iverilog', '-g2012', f'-DDUT={name}', '-o', f'{t}/sim', f'{d}/tb/tb.v',
                                f'{d}/{name}.v'], capture_output=True, text=True)
            if r.returncode:
                return 'ELAB ' + r.stderr[-200:].replace('\n', ' ')
            r = subprocess.run(['vvp', '-n', f'{t}/sim'], capture_output=True, text=True)
            ln = [x for x in r.stdout.splitlines() if x.startswith(('PASS', 'FAIL'))]
            return ln[-1][:40] if ln else 'NOOUT'

    def evaluate(self, cuts):
        rm.PER[self.pdk] = self.per
        return super().evaluate(cuts)


def main():
    v1 = '--v1' in sys.argv            # 10.3 loop v1: cut_noise 0.005, lookahead 2
    av = [a for a in sys.argv[1:] if a != '--v1']
    pdk = av[0]
    keys = av[1:]
    opts = dict(cut_noise=0.005, lookahead=2) if v1 else {}
    mc = json.load(open('explore/results/phase3/mulN_cuts.json'))[pdk]
    out_p = 'explore/results/phase4/refine_mulNc.json'
    out = json.load(open(out_p)) if os.path.isfile(out_p) else {}
    with ExploreDB('explore/db/explore.sqlite') as db:
        for k in keys:
            e = mc[k]
            ppg, red, final, S = e['cfg']
            T = e['T']
            NL = T - al_of(final)
            run = Runner(pdk, (ppg, red, final), S, db)
            rec = {'T': T, 'model_cuts': e['cuts'], 'model_pred': e['pred_ps'],
                   'fixed_cuts': e['fixed_cuts'], 'fixed_pred': e['fixed_pred_ps'], 'runs': {}}
            for start, c0 in (('model', e['cuts']), ('fixed', e['fixed_cuts'])):
                print(f'\n### mulNc {pdk} @{PER[pdk]} {k} T {T} NL {NL}: start {start} {list(c0)}', flush=True)
                res = rf.refine(run.evaluate, boundary_of(NL, T), c0, T, check=run.check,
                                noise=0.03, max_iter=8 if v1 else 6, **opts, log=lambda s: print('  ' + s, flush=True))
                print(res.table(), flush=True)
                rec['runs'][start] = {'best': res.best, 'best_period': res.best_period,
                                      'evals': sum(1 for s in res.history if s.period is not None),
                                      'table': res.table()}
            out[f'mulNc/{pdk}/{k}' + ('/v1' if v1 else '')] = rec
            json.dump(out, open(out_p, 'w'), indent=1)


if __name__ == '__main__':
    main()
