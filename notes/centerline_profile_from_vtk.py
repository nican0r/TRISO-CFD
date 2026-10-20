"""Time-averaged centerline v_g / EP_G profile from MFiX BACKGROUND_*.vtu frames,
compared against the S1 Fig. 1 measured points (numpy VTK reader; no pyvista).

    .venv/bin/python notes/centerline_profile_from_vtk.py <run_dir> <out.csv>

run_dir must hold BACKGROUND.pvd and every frame it lists (for a restart, link
the parent run's frames in). Averages r < 1.5 mm, 1 mm height bins, over
t = [0.33, 0.505] s (written) and [0.20, 0.305] s (printed for comparison).
"""
import sys, numpy as np, pandas as pd
from pathlib import Path
sys.path.insert(0,'.claude/skills/mfix-smoke-validate')
from check_smoke import read_vtk_xml, cell_centers, read_pvd
S=Path(sys.argv[1]); out=sys.argv[2]
fb=read_pvd(S/'BACKGROUND.pvd')
exp=pd.read_csv('data/digitized/s1_fig1_centerline_vg_exp.csv',comment='#')
cc=None; rows=[]
ys=np.arange(0.5,80,1.0)*1e-3
for win in [(0.33,0.505),(0.20,0.305)]:
    acc=[];eacc=[];racc=[]
    sel=[(t,f) for t,f in fb if win[0]<=t<=win[1]]
    for t,f in sel:
        b=read_vtk_xml(S/f)
        if cc is None:
            cc=cell_centers(b); r=np.hypot(cc[:,0],cc[:,2]); yb=np.digitize(cc[:,1],np.r_[ys-0.5e-3,ys[-1]+0.5e-3])-1
            m=(r<1.5e-3)&(yb>=0)&(yb<len(ys))
        vy=b['Gas_Velocity'][:,1]; ep=b['EP_G']
        acc.append(np.bincount(yb[m],vy[m],len(ys))/np.bincount(yb[m],None,len(ys)))
        eacc.append(np.bincount(yb[m],ep[m],len(ys))/np.bincount(yb[m],None,len(ys)))
    v=np.nanmean(acc,0); e=np.nanmean(eacc,0); vs=np.nanstd(acc,0)
    print(f"window t=[{sel[0][0]:.2f},{sel[-1][0]:.2f}] s, {len(sel)} frames, r<1.5 mm")
    vi=np.interp(exp.y_m,ys,v)
    for z,ve,vm in zip(exp.y_m,exp.v_g_m_s,vi): print(f"  z={z*1e3:5.1f} mm  exp {ve:5.1f}  sim {vm:5.1f}  ratio {vm/ve:4.2f}")
    print("  axis EP_G at y=5,15,25,35,45,60 mm:", np.round(np.interp([5e-3,15e-3,25e-3,35e-3,45e-3,60e-3],ys,e),3))
    if win[0]==0.33: pd.DataFrame({'y_m':ys,'v_g_m_s':v,'v_g_std_frames':vs,'EP_G':e}).to_csv(out,index=False,float_format='%.5g')
