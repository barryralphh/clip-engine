
import sys,os,glob,subprocess as sp
import numpy as np,cv2,torch,torch.nn as nn,torch.nn.functional as F
N=10
def run(*a): sp.run(a,check=True)
class Net(nn.Module):
    def __init__(s):
        super().__init__()
        b=[nn.Conv2d(3,64,3,1,1),nn.PReLU(64)]
        for _ in range(32): b+=[nn.Conv2d(64,64,3,1,1),nn.PReLU(64)]
        b.append(nn.Conv2d(64,48,3,1,1)); s.body=nn.ModuleList(b)
    def forward(s,x):
        y=x
        for l in s.body: y=l(y)
        return F.pixel_shuffle(y,4)+F.interpolate(x,scale_factor=4,mode="nearest")
def prep():
    run("yt-dlp","-q","-f","best[height<=1080]","--download-sections","*17338-17371","--force-keyframes-at-cuts","-o","src.mp4","https://www.twitch.tv/videos/2944718982")
    run("ffmpeg","-loglevel","error","-i","src.mp4","-vf","fps=30","frames/%05d.png")
    run("ffmpeg","-loglevel","error","-i","src.mp4","-vn","-c:a","aac","audio.m4a")
def up(i):
    n=Net(); sd=torch.load("m.pth",map_location="cpu"); n.load_state_dict(sd.get("params",sd.get("params_ema"))); n.eval()
    def sr(im,size):
        x=torch.from_numpy(im[:,:,::-1].copy()).permute(2,0,1)[None].float()/255
        with torch.inference_mode(): y=n(x).clamp(0,1)[0].permute(1,2,0).numpy()
        return cv2.resize((y[:,:,::-1]*255).round().astype(np.uint8),size,interpolation=cv2.INTER_LANCZOS4)
    for f in sorted(glob.glob("frames/*.png"))[i::N]:
        im=cv2.imread(f); H,W=im.shape[:2]; assert (W,H)==(1280,720)
        top=sr(im[188:385,1033:1280],(1080,860))
        bot=sr(im[0:626,321:959],(1080,1060))
        cv2.imwrite("done/"+os.path.basename(f),np.vstack([top,bot]))
def join():
    from faster_whisper import WhisperModel
    seg,_=WhisperModel("small.en",compute_type="int8").transcribe("audio.m4a",word_timestamps=True)
    w=[x for s in seg for x in s.words]
    t=lambda s:"%d:%02d:%05.2f"%(s//3600,s%3600//60,s%60)
    a="[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: C,Anton,100,&H0000FFFF,&H00000000,&H00000000,0,1,9,3,5,60,60,0\n\n[Events]\nFormat: Layer,Start,End,Style,Text\n"
    q=[w[i:i+2] for i in range(0,len(w),2)]
    for i,c in enumerate(q):
        s=c[0].start; e=min(c[-1].end+0.2,q[i+1][0].start if i+1<len(q) else c[-1].end+0.4)
        a+=f"Dialogue: 0,{t(s)},{t(max(e,s+0.1))},C,{{\\pos(540,942)}}{' '.join(z.word.strip() for z in c).upper()}\n"
    open("c.ass","w").write(a); os.makedirs("out",exist_ok=True)
    run("ffmpeg","-loglevel","error","-framerate","30","-i","done/%05d.png","-i","audio.m4a","-vf","ass=c.ass:fontsdir=fonts","-c:v","libx264","-crf","17","-preset","slow","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5","-ar","48000","-c:a","aac","-shortest","out/ghost_joke_hd.mp4")
    run("ffmpeg","-loglevel","error","-ss","8","-i","out/ghost_joke_hd.mp4","-frames:v","1","out/ghost_joke_hd.jpg")
os.makedirs("frames",exist_ok=True); os.makedirs("done",exist_ok=True)
m=sys.argv[1]
if m=="prep": prep()
elif m=="up": up(int(sys.argv[2]))
else: join()
