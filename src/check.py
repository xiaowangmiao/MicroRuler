"""固定种子的合成条纹回归测试，另用真实图相邻行相位斜率与横向周期作独立核查。"""
from metrology import *
from experiment import names
import json
def test():
    rng=np.random.default_rng(4711)
    y,x=np.mgrid[0:720,0:960]
    checks=[]
    for p,a in ((23.6,15.1),(57.3,-3.2),(89.,2.5),(26.38,62.),(42.5,-81.),(32.,0.),(26.,-90.),(31.,34.85)):
        t=np.radians(a)
        u=(x*np.cos(t)+y*np.sin(t))/p
        z=126+64*np.cos(2*np.pi*u)+20*np.cos(4*np.pi*u)+rng.normal(0,6,x.shape)
        im=Image.fromarray(np.clip(z,0,255).astype(np.uint8))
        r=measure(im)
        rm=measure(im,angle=a)
        checks.append([p,a,r.period,r.angle,rm.period])
        assert abs(normal_angle(a-r.angle))<.05 and abs(p-r.period)<.04 and abs(p-rm.period)<.04,(p,a,r.period,r.angle)
    assert np.allclose(quantities(200,50,10,400),(.05,2.5,400,0))
    try: measure(Image.new('L',(128,128)))
    except ValueError: pass
    else: raise AssertionError('缺少空白图检查')
    return checks

def independent(src,dst):
    # Work on original horizontal strips. No rotation or 2-D peak fitting.
    # Use the 1D Fourier maximum of each row subset, then infer the y component
    # from the slope of the unwrapped phase. Ignore sharp local outliers via medians.
    dst=Path(dst)
    data=json.loads((dst/'计算结果.json').read_text(encoding='utf-8'))
    rows=[['编号','水平间距_px','按原图估算法线角_deg','独立估计法向间距_px','测量软件拟合周期_px','相对差_百分数']]
    for key,(_,f) in names.items():
        g=np.asarray(read_image(Path(src)/f).convert('L'))
        h,w=g.shape
        pos=np.arange(int(h*.18),int(h*.77),12)
        strips=np.array([g[j:j+10,:].mean(axis=0) for j in pos])
        z=(strips-strips.mean(axis=1,keepdims=True))*np.hanning(w)
        m=65536
        mag=np.mean(np.abs(np.fft.rfft(z,n=m,axis=1)),axis=0)
        mag[:int(6*m/w)]=0
        i=mag.argmax()
        l,c,r=mag[i-1:i+2]
        fx=(i+.5*(l-r)/(l-2*c+r))/m
        t=np.unwrap(np.angle(np.sum(z*np.exp(-2j*np.pi*fx*np.arange(w)),axis=1)))
        fy=np.polyfit(pos,t,1)[0]/(2*np.pi)
        pp=1/math.hypot(fx,fy)
        p=data[key]['period']
        rows.append([key,1/fx,np.degrees(np.arctan2(fy,fx)),pp,p,(pp/p-1)*100])
    save_csv(dst/'03_原图横向频谱复核.csv',rows)
    return rows

if __name__=='__main__':
    import sys
    print(test())
    if len(sys.argv)==3:
        print(independent(*sys.argv[1:]))

