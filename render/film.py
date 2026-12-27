"""Silent supplementary film. Render the paired figures and the orbit sequence first."""
from compose import *
def ff(*args):
    sp.run(['ffmpeg','-loglevel','error','-y',*map(str,args)],check=True)
def film(en):
    target=dst/'en' if en else dst
    base=work/('film-en' if en else 'film-zh')
    base.mkdir(exist_ok=True)
    shots=[
        (work/'orbit.mp4',0,'Tangent Arc   /   一体式小便池数字样机','Tangent Arc   /   One-piece urinal model'),
        (target/'turn.mp4',0,'配对轨迹 09    ·    同一入流与方向样本，最多五次转向','Paired path 09    ·    Matched launch and direction index, up to five redirects'),
        (target/'sections.png',5,'相同外包尺寸    ·    后壁偏离竖直 25.64°，前缘冠顶偏移 2.4 mm','Matched envelope    ·    Back tilted 25.64° from vertical, crest shifted 2.4 mm'),
        (dst/'field.png',4.5,'二维 APIC    ·    虚线为观测高度，颜色表示速度和入射速度的比值','2D APIC    ·    Dashed line marks the gate. Color indicates normalized speed.'),
        (target/'impact.mp4',0,'三维 FLIP    ·    三滴等速入射，局部自由表面慢放','3D FLIP    ·    Equal incident speeds, reconstructed surface in slow motion'),
        (target/'contacts.png',5,'高速组 180 个窄站姿    ·    首次人体接触的空间分布','Fast fan, 180 narrow stances    ·    Spatial distribution of first body contacts'),
        (target/'result.png',6,'360 组配对仿真    ·    全身接触指数降低 39.5% 和 41.8%，未实测外溅质量','360 paired poses    ·    Body index down 39.5% and 41.8%. Splash mass unmeasured.'),
        (dst/'arc-assembly.mp4',0,'48 件装配示意    ·    github.com/xinzhuwang-wxz/tangent-urinal','48-part assembly    ·    github.com/xinzhuwang-wxz/tangent-urinal')]
    clips=[]
    for i,(source,duration,zh,us) in enumerate(shots):
        foil=base/f'{i}.png';movie=base/f'{i}.mp4'
        s=start(1600,1000,'none')
        s+=ln(32,916,1568,916,'#365064',1)
        s+=code(38,967,'%02d / 08'%(i+1),24,'#6ae0c7')
        s+=tx(231,966,us if en else zh,27,white)
        write(s,foil)
        opts=['-loop','1','-framerate','24'] if duration else []
        filters='[0:v]fps=24,scale=1600:900:force_original_aspect_ratio=decrease:flags=lanczos,pad=1600:1000:(1600-iw)/2:(900-ih)/2:color=0x081621,setsar=1[v];[v][1:v]overlay=0:0,format=yuv420p'
        ff(*opts,'-i',source,'-i',foil,'-filter_complex',filters,'-an','-threads',4,'-c:v','libx264','-crf',16,'-preset','veryfast',*(['-t',duration] if duration else []),movie)
        clips.append(movie)
    listing=base/'clips.txt'
    listing.write_text(''.join("file '"+p.name+"'\n" for p in clips))
    ff('-f','concat','-safe',0,'-i',listing,'-c','copy','-movflags','+faststart',target/'Tangent-Arc.mp4')
if __name__=='__main__':
    ff('-framerate',20,'-i',work/'orbit%03d.png','-an','-threads',3,'-c:v','libx264','-pix_fmt','yuv420p','-crf',15,work/'orbit.mp4')
    film(False);film(True)
