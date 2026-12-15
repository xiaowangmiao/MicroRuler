import React,{useState,useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {GlassTabs} from './components/liquid-glass/glass-tabs'
import {GlassButton} from './components/liquid-glass/glass-button'
import {RangeSlider} from './components/liquid-glass/controls/RangeSlider'
import {Download,FolderOpen,ArrowUpRight,ArrowLeftRight,Layers,HelpCircle,ScanLine,CheckCircle2,SlidersHorizontal,ChartSpline,Plus,Minus,X,Ruler,LoaderCircle,RefreshCw,Microscope,ChevronRight,ShieldCheck,Undo2,RotateCcw} from 'lucide-react'
import {Viewer,Plot,fmt,metric,clip} from './plots'
import {WindowKeys,ResizeEdges,useTitleActions} from './window'
const option=(value,label)=>({value,label})
const sampleNames=['反射明场','反射暗场','反射 DIC','透射明场']
const opts=sampleNames.map((s,i)=>option('G'+(i+1),s))
const modes=[option('0','刻度尺'),option('1','光栅')]
const views=[option('raw','原图'),option('aligned','校正图')]
const enrich=r=>({...r,points:[],num:1})
const api=()=>window.pywebview.api
function AngleBox({angle,tweak,j}){
 const [v,set]=useState(null)
 useEffect(()=>set(null),[j?.id,angle])
 return <input type="number" aria-label="法线角度" id="angle" min="-90" max="90" step="0.01" disabled={!j} value={v??fmt(angle,4)}
  onFocus={e=>e.target.select()} onChange={e=>set(e.target.value)}
  onBlur={()=>{if(v!==null&&v!==''&&Number.isFinite(+v))tweak(+v);set(null)}}
  onKeyDown={e=>{if(e.key==='Enter')e.target.blur();if(e.key==='Escape')set(null)}}/>
}
function App(){
 const [jobs,J]=useState([null,null]),[idx,I]=useState(1),[key,K]=useState(null),[available,A]=useState(false)
 const [division,D]=useState('10'),[ref,R]=useState(''),[busy,B]=useState('正在读取本地数据'),[msg,M]=useState(''),[dialog,L]=useState(null),[align,V]=useState(false)
 const [draft,F]=useState(null),[pending,Q]=useState(false),[loadingKey,target]=useState(null)
 const title=useTitleActions(),choices=useRef({next:null,running:false})
 const timer=useRef(),serial=useRef(0),j=jobs[idx],metric0=metric(jobs[0]),metric1=metric(jobs[1]),active=metric(j)
 const angle=draft===null?(j?.angle||0):+draft
 const s=division>0?division/metric0.pitch:NaN,d=s*metric1.pitch,n=1000/d,err=ref>0?(d*ref/1000-1)*100:NaN
 const incomplete=jobs.some(it=>it?.points?.length===1)
 const valid=Number.isFinite(n)&&n>0&&!incomplete&&(ref===''||Number(ref)>0)
 const ready=valid&&!busy&&!pending
 const change=(obj,role=idx)=>J(old=>old.map((r,i)=>role===i?{...r,...obj}:r))
 const invalid=()=>{clearTimeout(timer.current);++serial.current;Q(false);F(null)}
 const work=async(label,fn)=>{
  B(label);M('')
  try{await fn()}catch(e){M(e.message||String(e))}
  finally{B('')}
 }
 const sample=async k=>{
  if(pending||!k)return
  const q=choices.current
  q.next=k;target(k)
  if(q.running)return
  q.running=true;invalid()
  try{
   await work('正在载入图像',async()=>{
    while(q.next){
     const next=q.next;q.next=null
     let r,g,t
     try{[r,g,t]=await api().example(next)}catch(e){if(q.next)continue;throw e}
     if(!q.next){J([enrich(r),enrich(g)]);K(next);D('10');R(''+t);I(1);V(false)}
    }
   })
  }finally{q.running=false;target(null)}
 }
 useEffect(()=>{
  const boot=async()=>{try{if(await api().available()){A(true);await sample('G4')}else{B('');I(0)}}catch(e){B('');M(String(e))}}
  if(window.pywebview?.api)boot()
  else window.addEventListener('pywebviewready',boot,{once:true})
  return()=>window.removeEventListener('pywebviewready',boot)
 },[])
 const choose=role=>{invalid();return work('选择原始图像',async()=>{
  let obj=await api().choose(role)
  if(obj){change(enrich(obj),role);I(role);V(false);K(null);if(role===1)R('')}
 })}
 const run=(ang,box=j.box,delay=0,reset=false)=>{
  clearTimeout(timer.current)
  const id=++serial.current
  Q(true);M('');F(ang)
  timer.current=setTimeout(async()=>{try{
   let out=await api().compute(idx,j.id,box,ang)
   if(id===serial.current)change(reset?enrich(out):out)
  }catch(e){if(id===serial.current)M(e.message||String(e))}
  finally{if(id===serial.current){F(null);Q(false)}}},delay)
 }
 const tweak=v=>{if(j&&!busy&&Number.isFinite(+v)){V(true);run(clip(+v,-90,90),j.box,235)}}
 const setRole=r=>{if(!pending&&!busy){I(+r);F(null);M('')}}
 const save=()=>work('正在保存数据与校正图像',async()=>{
  const out=await api().export({items:jobs.map(t=>({id:t.id,points:t.points,count:+t.num})),division,ref})
  if(out)L(['已导出本组测量','光栅常数 '+fmt(out.d,5)+' μm','CSV 结果、相位点、灰度剖面和两张校正图已保存到',out.path])
 })
 const all=()=>work('重算 7 张图并独立复核，请稍候',async()=>{
  const out=await api().all_samples()
  if(out)L(['整组复算完成','反射平均 '+fmt(out.reflection,4)+' μm　透射 '+fmt(out.transmission,4)+' μm','空间自相关复核得到 '+fmt(out.spatialReflection,4)+' μm 和 '+fmt(out.spatialTransmission,4)+' μm。','7 张图的周期最大相对差　横向频谱 '+fmt(out.different,4)+'%，空间自相关 '+fmt(out.spatial,4)+'%。合成图周期最大相对误差 '+fmt(out.synthetic,4)+'%。',out.path])
 })
 const validate=()=>work('正在生成已知间距的条纹并验证',async()=>{
  const r=await api().validate()
  L(['软件自测通过',r.n+' 组合成条纹，周期 23.6 至 89 px。','最大周期相对误差 '+fmt(r.period,5)+'%，最大角度误差 '+fmt(r.angle,5)+'°。','自测限值为周期绝对误差 0.04 px 和角度误差 0.05°。该测试只覆盖算法，不能代替实物标尺校准。'])
 })
 const help=()=>L(['测量方法','① 选择一组实验样例，或分别打开同一物镜、同一相机采样设置下的刻度尺和光栅。更换物镜后重新标定。','② 在原图框选连续、清晰的条纹。青框表示实际取样范围。法线由水平向右顺时针计角，校正图按此值逆时针转动。白点标示基频的同相位位置。','③ 若误选倍频，可在校正图上点两条同类刻线，输入它们之间的格数或周期数。程序自动计算两点在法线上的投影。点选只替换本图读数。','④ 分度值和标称密度可改。导出本组保留当前改动，整组复算会按 10 μm/格重新分析原始七图。读入多帧 TIFF 时使用首帧。'])
 const locked=!!busy||pending
 const openSlot=role=><GlassButton disabled={locked} size="sm" onClick={()=>choose(role)} className="open" iconPosition="start" icon={<FolderOpen/>}>{j?'更换图像':role?'打开光栅':'打开刻度尺'}</GlassButton>
 return <div className="app">
  <header data-glass-feedback="" {...title}>
   <div className="brand"><span><Microscope/></span><div>微尺<small>显微图像测量</small></div></div>
   {available&&<div className="samples" inert={!!(pending||busy&&!loadingKey)}><GlassTabs options={opts} value={loadingKey||key} onValueChange={sample} size="md" aria-label="载入实验样例"/></div>}
   <div className="actions">
    <GlassButton size="sm" className="circle" onClick={help} title="使用说明" aria-label="使用说明"><HelpCircle/></GlassButton>
    {available&&<GlassButton size="sm" className="batch" onClick={all} disabled={locked} title="按原始 10 μm 分度复算全部四种模式" iconPosition="start" icon={<Layers/>}>整组复算</GlassButton>}
    <GlassButton material="tinted" className="bg-[#087aea] text-white" size="md" disabled={!ready} id="save" onClick={save} iconPosition="start" icon={<Download/>}>导出本组</GlassButton>
   </div>
   <WindowKeys/>
  </header>
  <ResizeEdges/>
  <main>
  <div className="left">
   <section className="glass scene">
    <div className="row bar" data-glass-feedback="">
     <div inert={locked}><GlassTabs value={String(idx)} options={modes} onValueChange={setRole} aria-label="当前图像"/></div>
     <div className="filename"><strong title={j?.name}>{j?.name||'未选择图像'}</strong><span>{j?j.w+' × '+j.h+' px':'TIFF / PNG / JPEG'}</span></div>
     {openSlot(idx)}
     <GlassTabs value={align?'aligned':'raw'} options={views} onValueChange={s=>V(s==='aligned')} aria-label="图像视图" size="sm"/>
    </div>
    <Viewer j={j} angle={angle} aligned={align} setAligned={V} scale={s} disabled={locked} loading={busy}
     setBox={box=>box?run(null,box,0,true):M('选区太小。请框选至少 64 × 64 像素。')} setPoints={points=>change({points})}/>
   </section>
   <section className="glass chart">
    <div className="row chartTitle"><h3><ChartSpline/>法向灰度剖面</h3><small>横轴为像素位置</small><span className="grow"/><span className="legend"><i/>平均灰度<b/>同相位点</span></div>
    <Plot j={j}/>
   </section>
  </div>
  <aside inert={!!busy}>
   <section className="glass result">
    <div className="row"><h3>光栅常数</h3><span className="grow"/><span className="local"><i/>本地计算</span></div>
    <div className="hero"><strong id="dval">{valid?fmt(d,4):'—'}</strong><span>μm</span></div>
    <div className="values"><div><label>线密度 / (线/mm)</label><b>{valid?fmt(n,2):'—'}</b></div>
     <div><label>常数相对偏差</label><b>{valid&&isFinite(err)?(err>0?'+':'')+fmt(err,3)+'%':'—'}</b></div>
    </div>
   </section>
   <section className="glass adjust">
    <div className="row"><h3><SlidersHorizontal/>{idx?'光栅':'刻度尺'}方向</h3><span className="grow"/><button className="link" id="auto" disabled={!j||locked} onClick={()=>run(null)}><ScanLine/>自动识别</button></div>
    <div className="row angleRow"><button disabled={!j} onClick={()=>tweak(angle-.05)} title="减 0.05°"><Minus/></button>
     <AngleBox angle={angle} j={j} tweak={tweak}/><span>°</span>
     <button disabled={!j} onClick={()=>tweak(angle+.05)} title="加 0.05°"><Plus/></button>
    </div>
    <div className="slide" inert={!j}><RangeSlider value={angle} onChange={v=>tweak(+v.toFixed(2))} theme="light" label="" showValue={false} min={-90} max={90} step={.01} color="#147cf0" size="compact" lensScale={.80} restFrost={.73} pressSpeed={20} pressBounce={.22} /></div>
    <div className="row axis"><span>−90°</span><span>{pending?'正在更新…':'法线顺时针为正'}</span><span>+90°</span></div>
    <div className="info">
    {j?.points?.length?<div className="row manual"><label>间隔数</label><input id="interval" type="number" min={1} step={1} value={j.num} onChange={e=>change({num:e.target.value})}/><small>{active.manual?fmt(active.span,1)+' px':'等待终点'}</small><button className="link" onClick={()=>change({points:[],num:1})}><Undo2/>清除</button></div>:
      <div className="row"><span>{active.count?active.count+' 个间隔':'未识别周期'}</span><span className="grow"/><span title="相位点对拟合直线的残差均方根">拟合残差 {fmt(j?.rms,2)} px</span></div>}
    </div>
   </section>
   <section className="glass settings">
    <div className="row"><h3><Ruler/>像素标定</h3><span className="grow"/><span className="scale">{fmt(s,6)} μm/px</span></div>
    {[metric0,metric1].map((v,i)=><button className={'record '+(idx===i?'sel':'')} key={i} onClick={()=>jobs[i]?setRole(i):choose(i)} disabled={locked}><i/>{i?'光栅周期':'每格像素'}<small>{v.manual?'两点':jobs[i]?fmt(jobs[i].angle,2)+'°':''}</small><span className="grow"/><b>{jobs[i]?fmt(v.pitch,3)+' px':'选择图像'}</b><ChevronRight/></button>)}
    <div className="fields"><label>分度 / (μm/格)<input id="division" type="number" min="0" value={division} onChange={e=>D(e.target.value)}/></label>
    <label>标称 / (线/mm)<input type="number" placeholder="选填" min="0" value={ref} onChange={e=>R(e.target.value)}/></label></div>
   </section>
   <div className="foot"><span>{key?'100× 物镜　·　'+sampleNames[+key[1]-1]:'请确认相机采样一致'}</span><button id="validate" onClick={validate} disabled={locked}><ShieldCheck/>软件自测</button></div>
  </aside>
  </main>
  {(msg||j?.warning&&!active.manual||jobs[0]&&jobs[1]&&(jobs[0].w!==jobs[1].w||jobs[0].h!==jobs[1].h))&&<div className="notice" onClick={()=>M('')}>{msg||j?.warning||'两张图像尺寸不同，请先确认未缩放或合并像素。'}{msg&&<X/>}</div>}
  {dialog&&<div className="mask" onClick={()=>L(null)}><article className="glass" onClick={e=>e.stopPropagation()}><h2>{dialog[0]}</h2>{dialog.slice(1).map((s,i)=><p key={i}>{s}</p>)}<div className="end"><GlassButton material="tinted" className="bg-[#087aea] text-white" onClick={()=>L(null)}>知道了</GlassButton></div></article></div>}
 </div>
}
createRoot(document.getElementById('root')).render(<App/>)

