"""Fresh snow depth sensitivity estimates, not a calibrated density model."""
import numpy as np

def adjust_snow(snow, temp=None, ratio=None):
    s=np.asarray(snow,dtype=float)
    if ratio is None:
        t=np.asarray(temp,dtype=float)
        # Conservative heuristic, capped at 20:1; surface temperature is only a proxy.
        r=np.interp(t,[-20,-12,-8,-4,0,2],[20,20,17,13,8,5])
        return np.where(s==0,0,s*r/7)
    if not 5<=ratio<=30: raise ValueError('Ratio outside 5–30')
    return s*ratio/7
