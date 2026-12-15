"""配套演示图的批量计算，文件名只用于配对，不用于识别角度或周期。"""
from pathlib import Path
import json
import numpy as np
from metrology import read_image,measure,save_csv,save_profile,quantities,straighten

names={
 'R1': ('标尺·反射明场','刻度尺-反射明场100X.tif'),
 'R2': ('标尺·反射暗场','刻度尺-反射暗场100X.tif'),
 'R3': ('标尺·透射明场','刻度尺-透射明场100X.tif'),
 'G1': ('光栅·反射明场','光栅反射-反射明场100X.tif'),
 'G2': ('光栅·反射暗场','光栅反射-反射暗场100X.tif'),
 'G3': ('光栅·反射 DIC','光栅反射-反射明场 dic 100X.tif'),
 'G4': ('光栅·透射明场','光栅透射-明场100X.tif')
}
pairs={'G1':('R1',300),'G2':('R2',300),'G3':('R1',300),'G4':('R3',830)}
def summary(r):
    return dict(angle=r.angle,period=r.period,sd=r.sd,bands=r.bands.tolist(),
       count=r.count,span=r.span,rms=r.rms,coherence=r.coherence,spectral=r.spectral,
       shape=r.geometry[0],normal_roi=r.box,warning=r.warning)

def batch(src,dst,progress=lambda s:None):
    src=Path(src); dst=Path(dst); dst.mkdir(parents=True,exist_ok=True)
    raw=dst/'法向剖面与定位'
    review=dst/'校正预览'
    review.mkdir(exist_ok=True)
    data={}
    header=['编号','模式','文件名','宽_px','高_px','法线顺时针角_deg','采样宽_px','采样高_px','同相位点数','间隔数','首末点间距_px','拟合周期_px','频谱周期_px','残差RMS_px','五带标准差_px']+[f'第{i}带周期_px' for i in range(1,6)]+['提示']
    rows=[header]
    qrows=[['编号','成像方式','标尺编号','标尺每格_μm','每格_px','标定_μm每px','光栅周期_px','光栅常数_μm','线密度_线每mm','标称_线每mm','标称光栅常数_μm','常数相对偏差_百分数','线密度相对偏差_百分数']]
    for key,(desc,fn) in names.items():
        progress(desc)
        im=read_image(src/fn)
        r=measure(im)
        item=summary(r)
        data[key]=dict(item,name=desc,file=fn)
        rows.append([key,desc,fn,*im.size,r.angle,*r.geometry[0],len(r.centres),r.count,r.span,r.period,r.spectral,r.rms,r.sd,*r.bands,r.warning])
        save_profile(raw,key,r)
        aligned=straighten(im,r.box,r.angle)
        aligned.thumbnail((1550,1000))
        aligned.save(review/(key+'_'+desc+'.jpg'),quality=95,subsampling=0)
        if key.startswith('R'):
            data[key]['scale']=10./r.period
        else:
            ruler,nominal=pairs[key]
            rp=data[ruler]['period']
            k,d,lines,delta=quantities(rp,r.period,10.,nominal)
            data[key].update(cal=ruler,scale=k,d=d,lines=lines,delta=delta,ref=nominal)
            qrows.append([key,desc,ruler,10.,rp,k,r.period,d,lines,nominal,1000./nominal,delta,100*(lines/nominal-1)])
    avg=float(np.mean([data[k]['d'] for k in ('G1','G2','G3')]))
    data['mean']=dict(d=avg,lines=1000/avg,delta=(avg*0.3-1)*100)
    qrows.append(['G1–G3','反射三种成像等权平均','','','','','',avg,1000/avg,300,1000/300,(avg*.3-1)*100,100*(1000/avg/300-1)])
    save_csv(dst/'01_方向与像素周期.csv',rows)
    save_csv(dst/'02_标定与光栅常数.csv',qrows)
    (dst/'计算结果.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    return data

