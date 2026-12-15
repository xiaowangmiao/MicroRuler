"""对实拍七图的空间域盲复核。绕过频谱、旋转、基频相位和相位点拟合。
在未旋转的图像上取一系列窄横带，用空间自相关定位第一个正峰；
跟踪相邻横带的图样平移，得到斜率，最后做余弦校正。"""
import numpy as np, math, json
from pathlib import Path
from PIL import Image
from experiment import names,pairs
from metrology import save_csv

def rolling_mean(lines,r):
    x=np.pad(lines,((0,0),(r,r)),mode='reflect')
    c=np.pad(np.cumsum(x,axis=1),((0,0),(1,0)))
    return (c[:,2*r+1:]-c[:,:-(2*r+1)])/(2*r+1)

def match(a,b,lags):
    def val(k):
        x=a[:,max(0,-k):a.shape[1]-max(0,k)]
        y=b[:,max(0,k):b.shape[1]-max(0,-k)]
        # Independent row normalization, then median across the horizontal strips.
        dot=lambda u,v:np.einsum('ij,ij->i',u,v)
        return float(np.median(dot(x,y)/np.sqrt(np.maximum(dot(x,x)*dot(y,y),1e-14))))
    return np.array([val(k) for k in lags])

def peak(c,i):
    a,b,d=c[i-1:i+2]
    return i+.5*(a-d)/(a-2*b+d+1.e-14)

def spatial(file):
    with Image.open(file) as im: a=np.asarray(im.convert('L'))
    h,w=a.shape
    step=20
    rows=np.arange(int(h*.18),int(h*.76),step)
    strips=np.array([a[y-6:y+7,60:-60].mean(axis=0) for y in rows])
    v=strips-rolling_mean(strips,130)
    z=match(v,v,range(261))
    peaks=np.where((z[1:-1]>z[:-2])&(z[1:-1]>=z[2:])&(z[1:-1]>.55))[0]+1
    if not len(peaks):raise ValueError('自相关无显著峰')
    p0=peak(z,peaks[0])
    # Estimate a multi-period baseline in the spatial domain; no nominal pitch used.
    count=max(2,math.floor(.65*v.shape[1]/p0))
    half=int(p0*.38)
    mid=round(count*p0);start=mid-half
    cc=match(v,v,range(start,mid+half+1))
    best=cc.argmax()
    if not 0<best<len(cc)-1:raise ValueError('跨距峰落在搜索边缘')
    horizontal=(start+peak(cc,best))/count
    # This series has grooves close to vertical. Adjacent strips are separated
    # by 20 pixels, with the search limited to less than half a period.
    span=max(3,math.floor(.48*p0))
    cc=match(v[:-1],v[1:],range(-span,span+1))
    k=cc.argmax()
    if k==0 or k==len(cc)-1:raise ValueError('横带间位移过大')
    slope=(peak(cc,k)-span)/step
    theta=-math.atan(slope)
    return count,horizontal,math.degrees(theta),horizontal*math.cos(theta)

def spatial_check(src,dst):
    dst=Path(dst)
    data=json.loads((dst/'计算结果.json').read_text(encoding='utf-8'))
    rows=[['编号','自相关跨距周期数','原图横向周期_px','法线角_deg','空间法周期_px','相位法周期_px','周期相对差_百分数','空间法光栅常数_μm','相位法光栅常数_μm','光栅常数相对差_百分数']]
    periods={}
    for k,(_,f) in names.items():
        count,px,angle,pt=spatial(Path(src)/f)
        periods[k]=pt;main=data[k]['period']
        row=[k,count,px,angle,pt,main,100*(pt/main-1)]
        if k in pairs:
            d=10*pt/periods[pairs[k][0]]
            row.extend([d,data[k]['d'],100*(d/data[k]['d']-1)])
        rows.append(row)
    save_csv(dst/'05_原图空间自相关复核.csv',rows)
    return rows
if __name__=='__main__':
    import sys
    for r in spatial_check(*sys.argv[1:]): print(r)

