"""Bilinear interpolation of regular geographic samples, north-up RGBA raster."""
import numpy as np

def raster(ys,xs,values,size=240):
    ys,xs,values=map(np.asarray,(ys,xs,values))
    if values.shape!=(len(ys),len(xs)) or not np.isfinite(values).all():
        raise ValueError('Invalid precipitation grid')
    x=np.linspace(xs[0],xs[-1],size)
    y=np.linspace(ys[0],ys[-1],size)
    rows=np.array([np.interp(x,xs,row) for row in values])
    z=np.array([np.interp(y,ys,col) for col in rows.T]).T[::-1]
    vmax=max(float(values.max()),0.01)
    palette=np.array([[68,1,84],[59,82,139],[33,145,140],[94,201,98],[253,231,37]])/255
    rgb=np.stack([np.interp(np.clip(z/vmax,0,1),np.linspace(0,1,5),palette[:,i]) for i in range(3)],axis=-1)
    return np.concatenate([rgb,np.clip(z/vmax*8,0,1)[...,None]],axis=-1),vmax
