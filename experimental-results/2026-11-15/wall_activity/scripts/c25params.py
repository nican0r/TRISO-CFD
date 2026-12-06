import numpy as np
runs=['MS04','MS05','MS06','IS04','IS05','IS06','OS04','OS05','OS06']
def params(v, band, dt=0.025):
    T=len(v)*dt; out={}
    out['mean']=v.mean(); out['max']=v.max()
    dead=np.abs(v)<band; neg=v<-band
    def runs_of(m):
        d=np.diff(np.r_[0,m.astype(int),0]); return (np.where(d==-1)[0]-np.where(d==1)[0])*dt
    out['dead_pct']=100*dead.mean(); dr=runs_of(dead); out['dead_mean_ms']=1000*dr.mean() if len(dr) else 0
    out['neg_pct']=100*neg.mean(); nr=runs_of(neg); out['neg_mean_ms']=1000*nr.mean() if len(nr) else 0
    # peaks: local maxima of v above band (positive) / minima below -band (negative)
    i=np.arange(1,len(v)-1)
    pp=i[(v[i]>v[i-1])&(v[i]>=v[i+1])&(v[i]>band)]; pn=i[(v[i]<v[i-1])&(v[i]<=v[i+1])&(v[i]<-band)]
    big=pp[v[pp]>0.25*v.max()] if len(pp) else pp
    out['pulse_hz']=len(big)/T
    out['PN']=v[pp].sum()/max(1e-9,-v[pn].sum()) if len(pn) else np.inf
    return out
if __name__=='__main__':
    sig={r:1.4826*np.median(np.abs(np.load(f'S_{r}.npz')['v6']-np.median(np.load(f'S_{r}.npz')['v6']))) for r in ['MS05','OS06']}
    print('noise sigma (25 ms) from stalled runs, mm/s:', {k:round(v,3) for k,v in sig.items()})
    for band,name in [(2.0,'C25 band +-2 mm/s'),(0.5,'our band +-0.5 mm/s')]:
        print(f'\n== {name}')
        print('run   len_s  mean  max   dead%  dead_ms  neg%  neg_ms  pulse_Hz  P/N')
        for r in runs:
            z=np.load(f'S_{r}.npz'); v=z['v6']; p=params(v,band)
            print(f"{r} {len(v)*0.025:6.1f} {p['mean']:5.2f} {p['max']:5.1f} {p['dead_pct']:6.1f} {p['dead_mean_ms']:7.0f} {p['neg_pct']:5.1f} {p['neg_mean_ms']:6.0f} {p['pulse_hz']:8.2f} {p['PN']:6.1f}")
    print('\nS timelines (|v| per 2.5 s, mm/s, 25 ms samples) ')
    for r in runs:
        z=np.load(f'S_{r}.npz'); v=z['v6']; n=len(v)//100
        print(f"{r} t0={z['t6'][0]:.1f}: "+" ".join(f"{v[k*100:(k+1)*100].mean():.1f}" for k in range(n)))
