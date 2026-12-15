"""微尺 MicroRuler。配套样例位于程序同级的 samples 文件夹。"""
import os,sys,math,io,base64,json,time,tempfile,threading,traceback
from pathlib import Path
from datetime import datetime
from experiment import names,pairs,summary,batch
from metrology import read_image,measure,straighten,save_csv,save_profile,quantities,Image,normal_angle
from check import test,independent
from spatial import spatial_check
HERE=Path(__file__).resolve().parent
BASE=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else HERE.parent
SAMPLES=BASE/'samples'
def verify(src,dst):
    dst=Path(dst);dst.mkdir(parents=True,exist_ok=True)
    truth=test()
    out=[['真实周期_px','真实角_deg','估计周期_px','估计角_deg','手动给定角度周期_px','周期相对误差_百分数','角度误差_deg']]
    for p,a,q,b,m in truth: out.append([p,a,q,b,m,(q/p-1)*100,normal_angle(b-a)])
    save_csv(dst/'04_已知真值测试.csv',out)
    raw=independent(src,dst)
    spatial=spatial_check(src,dst)
    reflection=sum(row[7] for row in spatial[4:7])/3
    return dict(synthetic=max(abs(t[-2]) for t in out[1:]),angle=max(abs(t[-1]) for t in out[1:]),
                different=max(abs(t[-1]) for t in raw[1:]), spatial=max(abs(t[6]) for t in spatial[1:]),
                spatialReflection=reflection,spatialTransmission=spatial[-1][7])
def preview(im):
    out=io.BytesIO()
    im.save(out,'JPEG',quality=93,subsampling=0)
    return 'data:image/jpeg;base64,'+base64.b64encode(out.getvalue()).decode()
def process(im,box,angle):
    box=tuple(map(int,box or (0,0,*im.size)))
    if not (0<=box[0]<box[2]<=im.width and 0<=box[1]<box[3]<=im.height):raise ValueError('选区超出了原图。')
    if angle is not None:angle=float(angle)
    try:
        r=measure(im,box,angle)
    except ValueError as err:
        return None,dict(box=box,angle=angle or 0,warning=str(err)+' 可改用两点测距。',profile=[],centres=[])
    meta=summary(r)
    meta.update(box=box,centres=r.centres.round(4).tolist(),profile=r.profile.round(3).tolist())
    return r,meta
class Bridge:
    def __init__(self):
        self._jobs={}
        self._lock=threading.RLock()
        self._counter=0
    def frame(self,action):
        """Only operate on this application's window, on its WinForms thread."""
        from frame import command
        return command(self._window,action)
    def resize_edge(self,edge,origin,dx,dy):
        from frame import resize
        return resize(self._window,edge,origin,dx,dy)
    def available(self):
        return all((SAMPLES/it[1]).is_file() for it in names.values())
    def _load(self,role,p):
        im=read_image(p)
        r,meta=process(im,None,None)
        self._counter+=1
        job=self._counter
        self._jobs[role]=(job,p,im,r,meta)
        return dict(id=job,name=p.name,w=im.width,h=im.height,src=preview(im),**meta)
    def example(self,key):
        with self._lock:
            k,ref=pairs[key]
            old=self._jobs.copy()
            try:
                return [self._load(0,SAMPLES/names[k][1]),self._load(1,SAMPLES/names[key][1]),ref]
            except Exception:
                self._jobs=old
                raise
    def choose(self,role):
        import webview
        path=self._window.create_file_dialog(webview.FileDialog.OPEN,allow_multiple=False,file_types=('显微图像 (*.tif;*.tiff;*.png;*.jpg;*.jpeg;*.bmp)',))
        if not path:return None
        with self._lock: return self._load(int(role),Path(path[0]))
    def compute(self,role,jid,box,angle):
        with self._lock:
            n,p,im,r,meta=self._jobs[role]
            if n!=jid:raise ValueError('图像已更换，请重算。')
            r,meta=process(im,box,angle)
            self._jobs[role]=n,p,im,r,meta
            return meta
    def _folder(self):
        import webview
        top=self._window.create_file_dialog(webview.FileDialog.FOLDER)
        if not top:return None
        folder=Path(top[0])/('显微测量_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        folder.mkdir()
        return folder
    def _export(self,dst,settings):
        rows=[['类别','文件','原图宽_px','原图高_px','测量方式','法线角_deg','选区xyxy','间隔数','沿法线跨距_px','采用周期_px','自动拟合周期_px','原图手动起终点_xy','拟合提示']]
        periods=[]
        for index,key in enumerate(('刻度尺','光栅')):
            n,p,im,r,meta=self._jobs[index]
            spec=settings['items'][index]
            if spec['id']!=n:raise ValueError('图像已更换，请重算。')
            angle=meta['angle']; box=meta['box']; pts=spec.get('points',[])
            if len(pts)==2:
                cnt=int(spec['count'])
                theta=math.radians(angle)
                span=abs((pts[1][0]-pts[0][0])*math.cos(theta)+(pts[1][1]-pts[0][1])*math.sin(theta))
                if cnt<1 or span<1:raise ValueError('请核对区间数和点选位置。')
                pitch=span/cnt
            elif r is not None:
                cnt=r.count;span=r.span;pitch=r.period
            else: raise ValueError('当前图像缺少测量数据。')
            periods.append(pitch)
            rows.append([key,p.name,*im.size,'两点投影' if len(pts)==2 else '相位拟合',angle,str(box),cnt,span,pitch,r.period if r else '',str(pts),meta['warning']])
            if r:save_profile(dst,key,r)
            straighten(im,box,angle).save(dst/(key+'_校正区域.png'))
        div=float(settings['division'])
        ref=float(settings['ref']) if settings.get('ref') else None
        s,d,lines,err=quantities(*periods,div,ref)
        rows.extend([[],['每格_μm','μm每px','光栅常数_μm','线密度_线每mm','标称_线每mm','常数相对偏差_百分数'],[div,s,d,lines,ref,err]])
        save_csv(dst/'测量结果.csv',rows)
        return dict(path=str(dst),d=d)
    def export(self,settings):
        with self._lock:
            out=self._folder()
            if out:return self._export(out,settings)
    def all_samples(self):
        out=self._folder()
        if out:
            data=batch(SAMPLES,out)
            quality=verify(SAMPLES,out)
            return dict(path=str(out),reflection=data['mean']['d'],transmission=data['G4']['d'],**quality)
    def validate(self):
        truth=test()
        return {'period':max(abs(q/p-1)*100 for p,a,q,b,m in truth),
                'angle':max(abs(normal_angle(a-b)) for p,a,q,b,m in truth),'n':len(truth)}

def start():
    import webview
    checkui=len(sys.argv)>2 and sys.argv[1]=='--test-ui'
    api=Bridge()
    webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER']=False
    html=(HERE/'index.html').read_text(encoding='utf8')
    win=webview.create_window('微尺  ·  显微图像测量',html=html,js_api=api,width=1330,height=865,
        min_size=(940,660),background_color='#EAF2F7',hidden=checkui,frameless=True,
        easy_drag=False,shadow=True,resizable=True)
    api._window=win
    if checkui:
        from smoke_ui import inspect_ui
        webview.start(inspect_ui,(win,api,Path(sys.argv[2]).resolve()),gui='edgechromium',private_mode=True)
    else:
        webview.start(gui='edgechromium',private_mode=True)
if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--batch':
        src=Path(sys.argv[2]);dst=Path(sys.argv[3])
        data=batch(src,dst)
        quality=verify(src,dst)
        (dst/'软件核验.json').write_text(json.dumps(quality,ensure_ascii=False,indent=2),encoding='utf8')
    else:
        start()

