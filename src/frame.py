"""WinForms actions for the integrated title bar. No global mouse hooks or system changes."""
import ctypes
from ctypes import wintypes

def _on_form(win,callback):
    from System import Action
    form=win.native
    response={}
    def perform():
        response.update(callback(form) or {})
    if form.InvokeRequired: form.Invoke(Action(perform))
    else: perform()
    return response

def _state(form):
    from System.Windows.Forms import FormWindowState as Mode
    b=form.Bounds
    return dict(maximized=form.WindowState==Mode.Maximized,minimized=form.WindowState==Mode.Minimized,
                bounds=[b.X,b.Y,b.Width,b.Height])

def command(win,action):
    if action=='close':
        win.destroy()
        return {}
    def apply(form):
        from System.Windows.Forms import FormWindowState as Mode, Screen, Cursor
        from System.Drawing import Rectangle
        from System.Reflection import BindingFlags
        screen=Screen.FromControl(form)
        wa=screen.WorkingArea
        if action=='init':
            # Clamp first launch to the current screen even at high scaling.
            if form.WindowState==Mode.Normal and not wa.Contains(form.Bounds):
                w=min(form.Width,wa.Width)
                h=min(form.Height,wa.Height)
                form.SetBounds(wa.Left+(wa.Width-w)//2,wa.Top+(wa.Height-h)//2,w,h)
        elif action=='minimize':
            form.WindowState=Mode.Minimized
        elif action=='restore':
            form.WindowState=Mode.Normal
        elif action=='toggle':
            if form.WindowState==Mode.Maximized:
                form.WindowState=Mode.Normal
            else:
                # A frameless WinForms window would otherwise cover the taskbar.
                prop=form.GetType().GetProperty('MaximizedBounds',BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public)
                if prop is not None:
                    r=Rectangle(wa.Left-screen.Bounds.Left,wa.Top-screen.Bounds.Top,wa.Width,wa.Height)
                    prop.SetValue(form,r,None)
                form.WindowState=Mode.Maximized
        elif action=='drag':
            user=ctypes.windll.user32
            if user.GetAsyncKeyState(1)&0x8000:
                if form.WindowState==Mode.Maximized:
                    point=Cursor.Position
                    fraction=(point.X-form.Left)/max(1,form.Width)
                    off=point.Y-form.Top
                    form.WindowState=Mode.Normal
                    form.SetBounds(int(point.X-form.Width*fraction),point.Y-off,form.Width,form.Height)
                handle=wintypes.HWND(form.Handle.ToInt64())
                user.ReleaseCapture()
                # Delegate the actual drag loop to Windows, including snapping.
                user.PostMessageW(handle,0x0112,0xF012,0)
        return _state(form)
    return _on_form(win,apply)

def resize(win,edge,origin,dx,dy):
    if edge not in ('n','ne','e','se','s','sw','w','nw'):raise ValueError('无效窗口边缘')
    def apply(form):
        from System.Windows.Forms import FormWindowState as Mode
        if form.WindowState!=Mode.Normal:return _state(form)
        x,y,w,h=map(int,origin)
        dw=int(dx)*(int('e' in edge)-int('w' in edge))
        dh=int(dy)*(int('s' in edge)-int('n' in edge))
        width=max(form.MinimumSize.Width,min(24000,w+dw))
        height=max(form.MinimumSize.Height,min(24000,h+dh))
        form.SetBounds(x+(w-width if 'w' in edge else 0),y+(h-height if 'n' in edge else 0),width,height)
        return _state(form)
    return _on_form(win,apply)

