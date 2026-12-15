import React,{useEffect,useRef,useState} from 'react'
import {Minus,Square,Copy,X} from 'lucide-react'
import {GlassButton} from './components/liquid-glass/glass-button'

const bridge=()=>window.pywebview?.api
const draggable=e=>!e.target.closest('button,input,[role=radio],[data-glass-host],.actions,.windowkeys,.samples')
export function useTitleActions(){
 const start=useRef(null)
 return {
  onDoubleClick:e=>{if(draggable(e))void bridge()?.frame('toggle')},
  onPointerDown:e=>{if(e.button===0&&draggable(e))start.current=[e.clientX,e.clientY]},
  onPointerUp:()=>{start.current=null},
  onPointerCancel:()=>{start.current=null},
  onPointerMove:e=>{
   const pos=start.current
   if(!pos||!(e.buttons&1))return
   if(Math.hypot(e.clientX-pos[0],e.clientY-pos[1])>3){
    start.current=null
    void bridge()?.frame('drag')
   }
  }
 }
}
export function WindowKeys(){
 const [max,setMax]=useState(false)
 async function act(cmd){
  const api=bridge()
  if(!api)return
  const state=await api.frame(cmd)
  if(state&&!state.minimized)setMax(!!state.maximized)
 }
 useEffect(()=>{
  let timer
  const sync=()=>{clearTimeout(timer);timer=setTimeout(()=>act('state'),100)}
  const init=()=>act('init')
  if(bridge())init()
  else window.addEventListener('pywebviewready',init,{once:true})
  window.addEventListener('resize',sync)
  return()=>{window.removeEventListener('pywebviewready',init);window.removeEventListener('resize',sync);clearTimeout(timer)}
 },[])
 const key=(name,desc,icon)=><GlassButton id={'window-'+name} className="framekey" pull={false}
  title={desc} aria-label={desc} size="sm" onClick={()=>act(name)}>{icon}</GlassButton>
 return <div className="windowkeys" data-max={max}>
  {key('minimize','最小化',<Minus/>)}
  {key('toggle',max?'还原':'最大化',max?<Copy/>:<Square/>)}
  {key('close','关闭',<X/>)}
 </div>
}
export function ResizeEdges(){
 const drag=useRef(null)
 async function apply(d){
  if(d.running||!d.bounds)return
  d.running=true
  try{
   while(d.next){
    const [dx,dy]=d.next
    d.next=null
    await bridge().resize_edge(d.edge,d.bounds,dx,dy)
   }
  }finally{d.running=false}
 }
 async function start(e,edge){
  if(e.button!==0||!bridge())return
  e.preventDefault()
  e.currentTarget.setPointerCapture(e.pointerId)
  const d={x:e.screenX,y:e.screenY,edge,scale:devicePixelRatio}
  drag.current=d
  const state=await bridge().frame('state')
  if(!state.maximized){d.bounds=state.bounds;void apply(d)}
 }
 function move(e){
  const d=drag.current
  if(d){d.next=[Math.round((e.screenX-d.x)*d.scale),Math.round((e.screenY-d.y)*d.scale)];void apply(d)}
 }
 return <>{['n','e','w','s','ne','se','sw','nw'].map(edge=><div key={edge} className={'grip '+edge}
  style={{cursor:edge+'-resize'}} onPointerDown={e=>start(e,edge)} onPointerMove={move}
  onPointerUp={e=>{move(e);drag.current=null}} onLostPointerCapture={()=>{drag.current=null}}/>)}</>
}

