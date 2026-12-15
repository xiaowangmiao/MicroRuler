"""从周期纹理独立估计法线与间距。所有距离以输入图像的原始像素为单位。
坐标 x 向右，y 向下；角度为法线从 x 正向顺时针旋转的角度。
除像素本身外，标尺分度和标称线密度均不参与识别。"""
from dataclasses import dataclass
from pathlib import Path
import math, csv
import numpy as np
from PIL import Image, ImageOps

def read_image(path, frame=0):
    with Image.open(path) as im:
        im.seek(frame)
        return ImageOps.exif_transpose(im).convert('RGB')

def normal_angle(a):
    return (a + 90) % 180 - 90

def spectrum_seed(gray):
    # A Hann window suppresses the edge of the camera frame. Estimate the
    # wavevector on a surrogate image, scaling x and y frequencies separately.
    w,h=gray.size
    s=min(1,1850/max(w,h))
    m,n=round(w*s),round(h*s)
    if min(m,n)<64: raise ValueError('选区过小，请保留至少 64 × 64 像素。')
    a=np.asarray(gray.resize((m,n),Image.Resampling.LANCZOS),float)
    if a.std()<0.4: raise ValueError('对比度过低，无法识别。')
    z=(a-a.mean())*np.hanning(n)[:,None]*np.hanning(m)
    f=np.abs(np.fft.fft2(z))
    y=np.fft.fftfreq(n)*n/h
    x=np.fft.fftfreq(m)*m/w
    radius=np.hypot(y[:,None],x[None,:])
    f[(radius<4/max(w,h)) | (radius>0.44*s)]=0
    j,i=np.unravel_index(np.argmax(f),f.shape)
    if f[j,i]<1e-6: raise ValueError('没有足够的周期纹理。')
    def delta(l,c,r):
        a,b,d=np.log(np.maximum([l,c,r],1e-10))
        return float(np.clip((a-d)/(2*(a-2*b+d)+1e-18),-.5,.5))
    fx=x[i]+delta(f[j,i-1],f[j,i],f[j,(i+1)%m])/w
    fy=y[j]+delta(f[j-1,i],f[j,i],f[(j+1)%n,i])/h
    return normal_angle(math.degrees(math.atan2(fy,fx))),1/math.hypot(fx,fy)

def rectification(box,deg):
    # All four corners must lie inside the source. No black wedges or changes in scale.
    left,top,right,bottom=box
    x=(left+right)/2; y=(top+bottom)/2
    w=right-left; h=bottom-top
    a=math.radians(deg); c=math.cos(a); s=math.sin(a)
    u,v=abs(c),abs(s)
    span=0.95*min(w/max(1e-8,u),h/max(1e-8,v))
    depth=0.58*min(h/max(1e-8,u),w/max(1e-8,v))
    q=min(1,(w-3)/(span*u+depth*v),(h-3)/(span*v+depth*u))
    nx,ny=int(span*q),int(depth*q)
    # Offset in pixel-boundary coordinates for Pillow's inverse map.
    return (nx,ny),(c,-s,x-c*nx/2+s*ny/2,s,c,y-s*nx/2-c*ny/2)

def straighten(im,box,deg):
    size,M=rectification(box,deg)
    return im.transform(size,Image.Transform.AFFINE,M,Image.Resampling.BILINEAR)

def map_xy(M,x,y):
    a,b,c,d,e,f=M
    return a*x+b*y+c,d*x+e*y+f

def refine_angle(gray,box,deg,p):
    # Phase drift of a Fourier component along the grooves estimates residual tilt.
    for _ in range(2):
        a=np.asarray(straighten(gray,box,deg))
        ny,nx=a.shape
        nb=min(32,ny//4)
        bands=np.array([b.mean(axis=0) for b in np.array_split(a,nb)])
        u=np.arange(nx)
        carrier=np.hanning(nx)*np.exp(-2j*math.pi*u/p)
        z=((bands-bands.mean(axis=1,keepdims=True))*carrier).sum(axis=1)
        phase=np.unwrap(np.angle(z))
        yy=np.array([b.mean() for b in np.array_split(np.arange(ny),nb)])
        if abs(z).max()<1e-6: break
        k=np.polyfit(yy,phase,1,w=abs(z))[0]
        deg=normal_angle(deg+math.degrees(math.atan(k*p/(2*math.pi))))
    return deg

def pitch_seed(profile,guess):
    prof=np.asarray(profile,dtype=float)
    n=len(prof); nfft=1<<int(math.ceil(math.log2(16*n)))
    power=np.abs(np.fft.rfft((prof-prof.mean())*np.hanning(n),nfft))
    lo=max(2,round(.78*nfft/guess)); hi=min(len(power)-2,round(1.25*nfft/guess))
    if hi<=lo: raise ValueError('周期超出采样范围。')
    i=lo+int(np.argmax(power[lo:hi+1]))
    l,c,r=power[i-1:i+2]
    return nfft/(i+float(np.clip((l-r)/(2*(l+r-2*c)+1e-18),-.5,.5)))

def fit_centres(profile,p,polarity=0):
    # Phase positions, not single brightest pixels. A dark tick can have two bright edges.
    y=profile-np.mean(profile); x=np.arange(len(y),dtype=float)
    if polarity==0: polarity=1 if np.mean(y**3)>=0 else -1
    z=np.sum(polarity*y*np.exp(-2j*np.pi*x/p)*np.hanning(len(y)))
    first=(-np.angle(z)/(2*np.pi)*p) % p
    ref=np.arange(first,len(y),p)
    ref=ref[(ref>=p/2)&(ref<=len(y)-1-p/2)]
    if len(ref)<4: raise ValueError('可用的完整周期不足 4 个，请扩大选区或检查角度。')
    t=np.arange(128)/128-0.5
    windows=np.interp(ref[:,None]+p*t,x,polarity*y)
    comp=np.mean(windows*np.exp(-2j*np.pi*t),axis=1)
    centres=ref-p*np.angle(comp)/(2*np.pi)
    idx=np.arange(len(centres))
    step,offset=np.polyfit(idx,centres,1)
    residual=centres-(offset+idx*step)
    return float(step),centres,residual,polarity

@dataclass
class Measurement:
    box: tuple
    angle: float
    period: float
    spectral: float
    profile: np.ndarray
    centres: np.ndarray
    residuals: np.ndarray
    bands: np.ndarray
    polarity: int
    coherence: float
    @property
    def span(self): return float(self.centres[-1]-self.centres[0])
    @property
    def count(self): return len(self.centres)-1
    @property
    def rms(self): return float(np.sqrt(np.mean(self.residuals**2)))
    @property
    def sd(self): return float(np.std(self.bands,ddof=1))
    @property
    def geometry(self): return rectification(self.box,self.angle)
    @property
    def warning(self):
        if self.coherence<.32 or self.rms/self.period>0.11 or self.sd/self.period>0.025:
            return '周期一致性低，请检查选区、方向和是否误取倍频。'
        return ''

def measure(im,box=None,angle=None):
    box=tuple(box or (0,0,*im.size))
    if box[2]-box[0]<64 or box[3]-box[1]<64:
        raise ValueError('选区过小，请重新框选。')
    if angle is not None and not math.isfinite(angle): raise ValueError('请输入有效角度。')
    gray=im.convert('L')
    theta,estimate=spectrum_seed(gray.crop(box))
    theta=refine_angle(gray,box,theta,estimate) if angle is None else normal_angle(angle)
    a=np.asarray(straighten(gray,box,theta))
    profile=a.mean(axis=0)
    guess=pitch_seed(profile,estimate)
    p,centres,resid,pol=fit_centres(profile,guess)
    bands=np.array([fit_centres(b.mean(axis=0),guess,pol)[0] for b in np.array_split(a,5)])
    y=profile-profile.mean()
    coh=math.sqrt(2)*abs(np.mean(y*np.exp(-2j*np.pi*np.arange(len(y))/p)))/(y.std()+1e-10)
    return Measurement(box,float(theta),p,guess,profile,centres,resid,bands,pol,float(coh))

def quantities(scale_px,target_px,division=10.,reference=None):
    if not all(math.isfinite(a) and a>0 for a in (scale_px,target_px,division)):
        raise ValueError('像素数和分度值须为正数。')
    s=division/scale_px
    d=s*target_px
    line=1000/d
    delta=None
    if reference is not None:
        if not math.isfinite(reference) or reference<=0: raise ValueError('标称线密度须为正数。')
        delta=100*(d*reference/1000-1)
    return s,d,line,delta

def save_csv(path,rows):
    with open(path,'w',newline='',encoding='utf-8-sig') as stream:
        csv.writer(stream).writerows(rows)

def save_profile(folder,name,result):
    folder=Path(folder); folder.mkdir(exist_ok=True,parents=True)
    (w,h),M=result.geometry
    save_csv(folder/(name+'_法向灰度.csv'),[['法向位置_px','平均灰度_0至255']]+[[i,round(float(v),6)] for i,v in enumerate(result.profile)])
    points=[['序号','法向位置_px','原图X_px','原图Y_px','拟合残差_px']]
    for i,(c,e) in enumerate(zip(result.centres,result.residuals)):
        x,y=map_xy(M,c+.5,h/2)
        points.append([i,round(c,6),round(x-.5,6),round(y-.5,6),round(e,6)])
    save_csv(folder/(name+'_相位点.csv'),points)

