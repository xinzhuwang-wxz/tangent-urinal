"""Turn actual Cycles frames and camera projections into README plates. SVG, librsvg and FFmpeg."""
from pathlib import Path
import base64,sys,json,subprocess as sp
from html import escape
work=Path(sys.argv[1]).resolve()
root=Path(__file__).resolve().parents[1]
dst=root/'figures';dst.mkdir(exist_ok=True)
ink='#102e36';sea='#07776f';orange='#dc4c18';soft='#e5f1eb';gray='#516c70'
white='#ffffff'
def start(w,h,color):
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="{color}"/>'
def tx(x,y,t,size,color=ink,bold=500,font='PingFang SC, Noto Sans CJK SC, sans-serif',anc='start'):
    return f'<text x="{x}" y="{y}" text-anchor="{anc}" font-family="{font}" font-weight="{bold}" font-size="{size}" fill="{color}">{escape(str(t))}</text>'
def code(x,y,t,size=16,color=sea):
    return tx(x,y,t,size,color,600,'Menlo,monospace')
def ln(x,y,x2,y2,c,w=1):
    return f'<path d="M{x},{y} L{x2},{y2}" fill="none" stroke="{c}" stroke-width="{w}"/>'
def dot(x,y,r,c):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
def pic(fn,x,y,w,h):
    b=base64.b64encode((work/fn).read_bytes()).decode()
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" xlink:href="data:image/png;base64,{b}" preserveAspectRatio="xMidYMid slice"/>'
def write(svg,out):
    sp.run(['rsvg-convert','-o',str(out)],input=(svg+'</svg>').encode(),check=True)
def animate(prefix,n,rate):
    ff=['ffmpeg','-v','error','-threads','3','-y','-framerate',str(rate),'-start_number','0','-i',str(work/(prefix+'%03d.png'))]
    sp.run(ff+['-vf','format=yuv420p','-vcodec','libx264','-crf','17','-movflags','+faststart',str(dst/(prefix+'.mp4'))],check=True)
    sp.run(ff+['-filter_complex','fps=12,scale=960:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=230:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle','-loop','0',str(dst/(prefix+'.gif'))],check=True)
def liquids():
    for i in range(67):
        t=min(i+1,58)
        s=start(1440,538,ink)
        for k,a in enumerate([30,60]):
            x=720*k
            s+=pic(f'm{a}/fluid{t:03d}.png',x,79,720,396)
            s+=tx(x+28,53,str(a)+'°',41,white,700)+tx(x+123,51,('浅角入射','较陡入射')[k],24,'#cae7df')
        s+=code(28,516,'3D FLIP   /   120 CELLS   /   FRAME %02d'%t,20,'#74ded2')
        s+=tx(885,516,'同速三滴列撞击液膜  ·  局部仿真慢放',23,white)
        s+=ln(720,0,720,475,'#0d2e36',4)
        write(s,work/('impact%03d.png'%i))
    animate('impact',67,14)
if __name__=='__main__':
    liquids()
