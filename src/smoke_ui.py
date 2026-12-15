"""在独立、隐藏的本地窗口运行导出回归测试。仅测试本程序，截图来自本窗口 WebView2。"""
from pathlib import Path
import time,json,traceback
def inspect_ui(win,api,dst):
    dst=Path(dst);dst.mkdir(parents=True,exist_ok=True)
    def record(x):
        with (dst/'events.log').open('a',encoding='utf8') as f:f.write(str(x)+'\n')
    try:
        win.events.loaded.wait(25)
        js=win.evaluate_js
        def wait(s,limit=20):
            end=time.monotonic()+limit
            while time.monotonic()<end:
                if js('Boolean('+s+')'):return
                time.sleep(.18)
            raise RuntimeError(s)
        def render(name):
            from System import Action
            from System.IO import MemoryStream
            from Microsoft.Web.WebView2.Core import CoreWebView2CapturePreviewImageFormat as Format
            stream=MemoryStream()
            tasks=[]
            def post():
                tasks.append(win.native.webview.CoreWebView2.CapturePreviewAsync(Format.Png,stream))
            win.native.Invoke(Action(post))
            if tasks[0].Wait(10000):
                (dst/name).write_bytes(bytes(stream.ToArray()))
            stream.Dispose()
        def press(t):
            js("(()=>{let b=[...document.querySelectorAll('button,[role=radio]')].find(x=>x.textContent.trim()==="+json.dumps(t)+");if(b)b.click();return !!b})()")
            time.sleep(.4)
        def report():
            record(js("({v:document.querySelector('#dval')?.textContent,err:window.faults,w:innerWidth,h:innerHeight,gl:!!document.createElement('canvas').getContext('webgl2'),cons:document.querySelectorAll('canvas').length,side:document.querySelector('aside')?.scrollHeight,slider:!!document.getElementById('angle-track'),bodyWidth:document.body.scrollWidth,mode:document.querySelector('.samples [aria-checked=true]')?.textContent,tool:document.querySelector('.tools [aria-checked=true]')?.textContent})"))
        record('bridge')
        wait("document.querySelector('#dval') && document.querySelector('#dval').innerText==='1.2060'")
        time.sleep(1.2);report();render('home.png')
        record(('window',str(win.native.FormBorderStyle),api.frame('state')))
        assert str(win.native.FormBorderStyle)=='None'
        assert js("document.querySelectorAll('.windowkeys button[data-glass-host]').length===3")
        js("""window.loadingChecks=[];new MutationObserver(()=>{
            let el=document.querySelector('.image-loading')
            if(!el)return
            let a=el.getBoundingClientRect(),b=document.querySelector('.viewport').getBoundingClientRect()
            window.loadingChecks.push([a.x===b.x&&a.y===b.y&&a.width===b.width&&a.height===b.height,!document.querySelector('.mask'),document.querySelector('#dval').innerText])
          }).observe(document.querySelector('.viewport'),{childList:true,subtree:true})""")
        press('校正图')
        time.sleep(.8);render('aligned.png')
        js("document.querySelector('.angleRow button:last-child').click()")
        time.sleep(1);report()
        assert abs(float(js("document.querySelector('#angle').value"))-15.147)<.001
        js("document.querySelector('#auto').click()");time.sleep(.75)
        press('刻度尺')
        time.sleep(.35);report()
        assert abs(float(js("document.querySelector('#angle').value"))-2.563)<.001
        render('ruler.png')
        press('反射暗场')
        wait("document.querySelector('#dval')?.innerText==='3.3440'")
        time.sleep(.6);report()
        render('dark.png')
        record(('load',js("window.loadingChecks.slice(0,4)")))
        assert js('window.loadingChecks.some(x=>x[0]&&x[1])')
        press('两点测距')
        for xx in [.35,.64]:
            js("""(()=>{let s=document.querySelector('#stage'),r=s.getBoundingClientRect(), x=%s;
              s.dispatchEvent(new PointerEvent('pointerdown',{clientX:r.left+r.width*x,clientY:r.top+r.height*.48,pointerId:1,button:0,bubbles:true}))})()"""%xx)
            time.sleep(.20)
        time.sleep(.3);report()
        assert js("!!document.querySelector('#interval') && !document.body.innerText.includes('等待终点')")
        expected=js("""(()=>{const s=document.querySelector('#stage');return .29*s.clientWidth/Math.min(s.clientWidth/3296,s.clientHeight/2472)*Math.cos(3.15818*Math.PI/180)})()""")
        read=float(js("document.querySelector('.manual small').innerText.split(' ')[0]"))
        record(('two points',expected,read))
        assert abs(expected-read)<12
        press('清除')
        press('框选')
        for event,xy in [('pointerdown',(.30,.17)),('pointermove',(.72,.65)),('pointerup',(.72,.65))]:
            js("""(()=>{let s=document.querySelector('#stage'),r=s.getBoundingClientRect();
             s.dispatchEvent(new PointerEvent('%s',{clientX:r.left+r.width*%s,clientY:r.top+r.height*%s,pointerId:1,button:0,bubbles:true}))})()"""%(event,*xy))
            time.sleep(.16)
        time.sleep(.75);report()
        area=api._jobs[1][4]['box']
        record(('crop',area,api._jobs[1][4]['angle']))
        assert 0<area[0]<area[2]<api._jobs[1][2].width and 0<area[1]<area[3]<api._jobs[1][2].height
        press('重置')
        wait("document.querySelector('#dval')?.innerText==='3.3440'")
        assert js('window.faults.length===0')
        ids=[api._jobs[i][0] for i in [0,1]]
        out=api._export(dst,{'division':10,'ref':300,'items':[{'id':i} for i in ids]})
        record(out)
        assert abs(out['d']-3.34396912)<1e-5
        for mode,value,filename in [('反射 DIC','3.3370','dic.png'),('反射明场','3.3334','bright.png')]:
            press(mode)
            wait("document.querySelector('#dval')?.innerText==='"+value+"'")
            time.sleep(1.15);render(filename)
        assert js('window.faults.length===0')
        record('OK')
    except Exception:
        record(traceback.format_exc())
        try:report()
        except Exception: pass
    finally:win.destroy()

