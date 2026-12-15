import React,{useState,useRef,useEffect,useLayoutEffect} from 'react'
import {Minus,Plus,Maximize,Move,Crop,Ruler,RotateCcw,Eye,LoaderCircle} from 'lucide-react'
import {GlassTabs} from './components/liquid-glass/glass-tabs'
import {GlassButton} from './components/liquid-glass/glass-button'
const tools=[
 {value:'pan',icon:<Move/>,label:'平移'},
 {value:'roi',icon:<Crop/>,label:'框选'},
 {value:'measure',icon:<Ruler/>,label:'两点测距'}
]

export const fmt=(x,n=3)=>Number.isFinite(x)?x.toFixed(n):'—'
const rad=a=>Math.PI*a/180
export const clip=(x,a,b)=>Math.min(b,Math.max(a,x))
export function metric(j){
 if(!j)return {}
 const p=j.points||[]
 if(p.length<2)return {pitch:j.period,count:j.count,span:j.span,manual:false}
 const a=rad(j.angle),v=p[1][0]-p[0][0],w=p[1][1]-p[0][1],span=Math.abs(v*Math.cos(a)+w*Math.sin(a))
 return {span,count:j.num,pitch:j.num>=1&&Number.isInteger(+j.num)&&span>=1?span/j.num:undefined,manual:true}
}
function region(j,a){
 const [l,t,r,b]=j.box,w=r-l,h=b-t,c=Math.cos(rad(a)),s=Math.sin(rad(a))
 const u=Math.max(1e-8,Math.abs(c)),v=Math.max(1e-8,Math.abs(s))
 let nx=.95*Math.min(w/u,h/v),ny=.58*Math.min(h/u,w/v)
 const q=Math.min(1,(w-3)/(nx*u+ny*v),(h-3)/(nx*v+ny*u))
 nx=Math.floor(nx*q);ny=Math.floor(ny*q)
 return {x:(l+r)/2,y:(t+b)/2,c,s,nx,ny}
}
function prepare(cv){
 const dpr=window.devicePixelRatio||1,W=cv.clientWidth,H=cv.clientHeight
 if(!W||!H)return null
 if(cv.width!==Math.round(W*dpr))cv.width=Math.round(W*dpr)
 if(cv.height!==Math.round(H*dpr))cv.height=Math.round(H*dpr)
 let ctx=cv.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H)
 return {ctx,W,H}
}
function useSize(ref){
 const [n,bump]=useState(0)
 useEffect(()=>{const ob=new ResizeObserver(()=>bump(t=>t+1));ob.observe(ref.current);return ()=>ob.disconnect()},[])
 return n
}
export function Viewer({j,angle,aligned,setAligned,setBox,setPoints,loading,scale,disabled}){
 const cv=useRef(),drag=useRef(null),data=useRef({}),size=useSize(cv)
 const [im,setIm]=useState(),[tool,setTool]=useState('pan'),[over,setOver]=useState(true),[pan,P]=useState([1,0,0]),[rect,rectSet]=useState(null)
 const reset=()=>P([1,0,0])
 const [loaded,setLoaded]=useState(null)
 useEffect(()=>{
  if(!j){setIm(null);setLoaded(null);return}
  let a=new Image()
  a.onload=()=>{setIm(a);setLoaded(j.id)}
  a.src=j.src
  return()=>{a.onload=null}
 },[j?.id])
 useEffect(()=>{setTool('pan')},[j?.id])
 useEffect(()=>{reset();rectSet(null);drag.current=null;if(aligned)setTool(t=>t==='roi'?'pan':t)},[j?.id,aligned])
 const waiting=loading||(j&&j.id!==loaded?'正在载入图像':'')
 const geom=j?region(j,angle):null
 function pointer(e){
  const b=cv.current.getBoundingClientRect()
  return [(e.clientX-b.left)*cv.current.clientWidth/b.width,(e.clientY-b.top)*cv.current.clientHeight/b.height]
 }
 function begin(e){
  if(!im||disabled||waiting||e.button!==0)return
  const [x,y]=pointer(e);const pp=data.current.inv(x,y)
  cv.current.setPointerCapture(e.pointerId)
  if(tool==='measure'){
   if(pp[0]<0||pp[1]<0||pp[0]>=j.w||pp[1]>=j.h)return
   setPoints((j.points||[]).length===1?[j.points[0],pp]:[pp]);return
  }
  drag.current={x,y,prev:pan,pp}
 }
 function move(e){
  let g=drag.current;if(!g)return
  let [x,y]=pointer(e)
  if(tool==='pan')P([g.prev[0],g.prev[1]+x-g.x,g.prev[2]+y-g.y])
  if(tool==='roi')rectSet([g.x,g.y,x-g.x,y-g.y])
 }
 function finish(e){
  let g=drag.current;drag.current=null;rectSet(null)
  if(!g||tool!=='roi')return
  let [x,y]=data.current.inv(...pointer(e))
  let box=[Math.min(g.pp[0],x),Math.min(g.pp[1],y),Math.max(g.pp[0],x),Math.max(g.pp[1],y)].map((v,i)=>clip(Math.round(v),0,i%2?j.h:j.w))
  setTool('pan');reset();setOver(true)
  if(box[2]-box[0]>=64&&box[3]-box[1]>=64)setBox(box)
  else setBox(null)
 }
 function zoom(f,x=0,y=0){
  P(([z,dx,dy])=>{let next=clip(z*f,1,24);return next===1?[1,0,0]:[next,x+(dx-x)*next/z,y+(dy-y)*next/z]})
 }
 useEffect(()=>{
  const el=cv.current
  const fn=e=>{e.preventDefault();let [x,y]=pointer(e);zoom(e.deltaY<0?1.2:1/1.2,x-el.clientWidth/2,y-el.clientHeight/2)}
  el.addEventListener('wheel',fn,{passive:false});return()=>el.removeEventListener('wheel',fn)
 },[])
 useLayoutEffect(()=>{
  if(j&&j.id!==loaded)return
  let a=prepare(cv.current);if(!a||!im||!j)return
  const {ctx:c,W,H}=a,{x,y,nx,ny,c:cs,s:sn}=geom
  let f=Math.min(W/(aligned?nx:j.w),H/(aligned?ny:j.h))*pan[0]
  const ox=W/2+pan[1],oy=H/2+pan[2]
  const pos=(u,v)=>aligned?[ox+f*((u-x)*cs+(v-y)*sn),oy+f*((v-y)*cs-(u-x)*sn)]:[ox+f*(u-j.w/2),oy+f*(v-j.h/2)]
  data.current={inv:(u,v)=>aligned?[x+((u-ox)*cs-(v-oy)*sn)/f,y+((v-oy)*cs+(u-ox)*sn)/f]:[(u-ox)/f+j.w/2,(v-oy)/f+j.h/2]}
  const xy=(i,k)=>pos(x+cs*i-sn*k,y+sn*i+cs*k)
  function path(pts,stroke,width,fill=null){
   c.beginPath();pts.forEach(([u,v],i)=>i?c.lineTo(u,v):c.moveTo(u,v));c.strokeStyle=stroke;c.lineWidth=width;c.stroke()
   if(fill){c.fillStyle=fill;c.fill()}
  }
  function dot([u,v],r,col){
   c.beginPath();c.arc(u,v,r,0,2*Math.PI);c.fillStyle=col;c.fill()
   c.strokeStyle='rgba(0,20,42,.70)';c.lineWidth=1;c.stroke()
  }
  c.save();c.translate(ox,oy);c.scale(f,f)
  if(aligned){c.beginPath();c.rect(-nx/2,-ny/2,nx,ny);c.clip();c.rotate(-rad(angle))}
  c.imageSmoothingEnabled=f<2.8;c.imageSmoothingQuality='high'
  c.drawImage(im,aligned?-x:-j.w/2,aligned?-y:-j.h/2);c.restore()
  if(over){
   const box=[xy(-nx/2,-ny/2),xy(nx/2,-ny/2),xy(nx/2,ny/2),xy(-nx/2,ny/2),xy(-nx/2,-ny/2)]
   if(!aligned){path(box,'#0b355e91',3);path(box,'#aafaff',1.4)}
   if(Math.abs(angle-j.angle)<.0001&&j.centres?.length){
    const axis=[xy(-nx/2,0),xy(nx/2,0)]
    path(axis,'#021d37a8',3);path(axis,'#aafaff',1.4)
    j.centres.forEach((v,i)=>dot(xy(v+.5-nx/2,0),i===0||i===j.centres.length-1?4:Math.min(3,f*j.period*.23),'#fdfaf1'))
   }
  }
  const pts=(j.points||[]).map(p=>pos(...p))
  if(pts.length===2){
   path(pts,'#171e2a',4);path(pts,'#ffa644',2)
   const [u,v]=j.points,[i,k]=j.points[1]
   const d=(i-u[0])*cs+(k-u[1])*sn
   let end=pos(u[0]+cs*d,u[1]+sn*d)
   c.setLineDash([6,4]);path([pts[0],end,pts[1]],'#ffffff',2);c.setLineDash([])
  }
  pts.forEach((p,i)=>{dot(p,5,'#ff984d');c.fillStyle='#fff';c.font='bold 14px Segoe UI';c.shadowColor='#0a1720';c.shadowBlur=4;c.fillText(i?'B':'A',p[0]+8,p[1]-8);c.shadowBlur=0})
  if(rect){c.strokeStyle='white';c.lineWidth=1.5;c.fillStyle='#4dc3fc33';c.fillRect(...rect);c.strokeRect(...rect)}
  if(scale>0&&Number.isFinite(scale)){
   const wish=100*scale/f,order=10**Math.floor(Math.log10(wish)),unit=[1,2,5,10].reduce((best,t)=>Math.abs(t-wish/order)<Math.abs(best-wish/order)?t:best)*order
   const len=unit*f/scale
   c.save();c.shadowColor='#050c14';c.shadowBlur=4;c.fillStyle='white';c.textAlign='right';c.font='600 13px Segoe UI';c.fillText(+unit.toPrecision(4)+' μm',W-19,H-26);c.fillRect(W-19-len,H-18,len,3);c.restore()
  }
 },[im,loaded,j,angle,aligned,pan,over,rect,size,scale])
 return <>
 <div className="viewport" aria-busy={!!waiting}>
  <canvas ref={cv} id="stage" style={{cursor:tool==='pan'?'grab':'crosshair'}} onPointerDown={begin} onPointerMove={move} onPointerUp={finish} onPointerCancel={()=>{drag.current=null;rectSet(null)}}/>
  {!im&&!waiting&&<div className="empty">打开一张本地显微图像</div>}
  {waiting&&<div className="image-loading" role="status"><span><LoaderCircle className="spin"/>{waiting}</span></div>}
  {im&&<><div className="zoom"><button title="缩小" onClick={()=>zoom(.8)}><Minus/></button><button onClick={reset}>{fmt(pan[0],1)}×</button><button title="放大" onClick={()=>zoom(1.25)}><Plus/></button><i/><button title="适合窗口" onClick={reset}><Maximize/></button></div>
  <div className="overlay"><button title="显示或隐藏取样线" className={over?'active':''} onClick={()=>setOver(!over)}><Eye/></button></div></>}
 </div>
 <div className="tools" data-glass-feedback="">
  <div inert={!!(!j||disabled)}>
   <GlassTabs options={tools} value={tool} onValueChange={v=>{if(v==='roi')setAligned(false);setTool(v)}}
    aria-label="图像工具" highlightClassName="tool-glow" size="md" />
  </div>
  <GlassButton className="reset-tool" size="sm" icon={<RotateCcw/>} iconPosition="start" disabled={!j||disabled} title="清除选区和手动点，重新识别整张图" onClick={()=>{setBox([0,0,j.w,j.h]);reset();setTool('pan')}}>重置</GlassButton>
  <span className="tip">{tool==='roi'?'在原图上拖出一个矩形':tool==='measure'?((j?.points?.length===1)?'选择终点 B':'选同类刻线，填写间隔数'):'滚轮缩放，拖动平移'}</span>
 </div></>
}
export function Plot({j}){
 const cv=useRef(),size=useSize(cv)
 const [x,set]=useState(null)
 useLayoutEffect(()=>{
  const a=prepare(cv.current)
  if(!a||!j?.profile?.length)return
  const {ctx:c,W,H}=a,raw=j.profile,n=raw.length
  const lo=Math.floor(Math.min(...raw)/5)*5,hi=Math.max(lo+5,Math.ceil(Math.max(...raw)/5)*5)
  const tx=i=>38+(W-64)*i/(n-1),ty=v=>10+(H-34)*(hi-v)/(hi-lo)
  c.lineWidth=1;c.font='11px Segoe UI';c.fillStyle='#5f7289'
  for(let i=0;i<=2;i++){
   let v=lo+(hi-lo)*i/2
   c.strokeStyle='#9cb6c444';c.beginPath();c.moveTo(38,ty(v));c.lineTo(W-26,ty(v));c.stroke()
   c.textAlign='right';c.fillText(+fmt(v,1),30,ty(v)+4)
  }
  c.textAlign='center'
  for(let k=0;k<=5;k++){const i=Math.round((n-1)*k/5);c.fillText(i,tx(i),H-5)}
  c.beginPath();raw.forEach((v,i)=>i?c.lineTo(tx(i),ty(v)):c.moveTo(tx(i),ty(v)))
  c.strokeStyle='#0876b7';c.lineWidth=1.55;c.stroke()
  const g=c.createLinearGradient(0,0,0,H);g.addColorStop(0,'#2cbcf03b');g.addColorStop(1,'#2cbcf001')
  c.lineTo(tx(n-1),H-24);c.lineTo(tx(0),H-24);c.fillStyle=g;c.fill()
  c.fillStyle='#df703b'
  for(let v of j.centres){c.beginPath();c.arc(tx(v),ty(raw[Math.round(v)]),Math.min(3.4,W/n*j.period*.21),0,Math.PI*2);c.fill()}
  if(x!=null){
   let i=clip(Math.round((x-38)*(n-1)/(W-64)),0,n-1),xx=tx(i)
   c.strokeStyle='#193e57';c.beginPath();c.moveTo(xx,6);c.lineTo(xx,H-22);c.stroke()
   const u=clip(xx+10,38,W-145)
   c.fillStyle='#163552';c.beginPath();c.roundRect(u,0,135,22,8);c.fill()
   c.fillStyle='white';c.fillText(i+' px   灰度 '+fmt(raw[i],1),u+67,15)
  }
 },[j,size,x])
 return <div className="graph"><canvas ref={cv} onPointerMove={e=>set(e.nativeEvent.offsetX)} onPointerLeave={()=>set(null)}/>{!j?.profile?.length&&<div className="empty">暂无可用的周期曲线</div>}</div>
}
