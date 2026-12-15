import json, os, statistics as st
D='explore/results/noise/'
des=['gcd','add32_ripple','add32_ks','mul16','crc32_8','skid32']
def rank(v):
    idx=sorted(range(len(v)),key=lambda i:v[i]); r=[0]*len(v); i=0
    while i<len(v):
        j=i
        while j+1<len(v) and v[idx[j+1]]==v[idx[i]]: j+=1
        for k in range(i,j+1): r[idx[k]]=(i+j)/2+1
        i=j+1
    return r
def rho(a,b):
    ra,rb=rank(a),rank(b); ma,mb=st.mean(ra),st.mean(rb)
    num=sum((x-ma)*(y-mb) for x,y in zip(ra,rb))
    den=(sum((x-ma)**2 for x in ra)*sum((y-mb)**2 for y in rb))**.5
    return None if den==0 else num/den
def load(d,pdk):
    out={}
    f=D+f'{d}_{pdk}_k10.json'
    for x in json.load(open(f)): out[x['rung']]={r['seed']:r for r in x['rows']}
    f2=D+f'{d}_{pdk}_k10_f3e10.json'
    if os.path.exists(f2):
        for x in json.load(open(f2)):
            if x['rung']=='F3': out['F3']={r['seed']:r for r in x['rows']}
    return out
data={(d,p):load(d,p) for d in des for p in ['sky130','asap7']}
def med(d,p,rung,key):
    v=[r[key] for r in data[(d,p)][rung].values() if r.get(key) is not None]
    return st.median(v) if v else None
print('medians')
for p in ['sky130','asap7']:
    for d in des:
        print(p,d,{rg:(med(d,p,rg,'min_period_ps'),med(d,p,rg,'area_um2'),med(d,p,rg,'depth')) for rg in data[(d,p)]})
def across(p,ra,ka,rb,kb,pb=None):
    a=[med(d,p,ra,ka) for d in des]; b=[med(d,pb or p,rb,kb) for d in des]
    return rho(a,b)
for p in ['sky130','asap7']:
    f1 = 'sky130'  # F1 depth only on sky130 (tech-independent)
    print(p,'F1depth~F3per',round(across(f1,'F1','depth','F3','min_period_ps',p),3))
    print(p,'F1cells~F3area',round(across(f1,'F1','cells','F3','area_um2',p),3))
    print(p,'F2per~F3per',round(across(p,'F2','min_period_ps','F3','min_period_ps'),3))
    print(p,'F2area~F3area',round(across(p,'F2','area_um2','F3','area_um2'),3))
print('sky F3per~asap F3per',round(across('sky130','F3','min_period_ps','F3','min_period_ps','asap7'),3))
print('sky F3area~asap F3area',round(across('sky130','F3','area_um2','F3','area_um2','asap7'),3))
print('sky F2per~asap F2per',round(across('sky130','F2','min_period_ps','F2','min_period_ps','asap7'),3))
print('within')
for p in ['sky130','asap7']:
    for d in des:
        F2=data[(d,p)]['F2'];F3=data[(d,p)]['F3'];s=sorted(set(F2)&set(F3))
        a=[F2[k]['min_period_ps'] for k in s]; b=[F3[k]['min_period_ps'] for k in s]
        aa=[F2[k]['area_um2'] for k in s]; ba=[F3[k]['area_um2'] for k in s]
        r=rho(a,b); ra=rho(aa,ba)
        print(p,d,len(s),'F2 distinct',len(set(a)),'per rho',None if r is None else round(r,3),'area rho',None if ra is None else round(ra,3))
