
import json,subprocess as sp,os
import cv2,numpy as np
U="https://www.twitch.tv/videos/2944718982"
P=[("ghost_joke",17338,17371),("egg_steal",18210,18249),("transported_to_asia",18652,18678),("default_skin",15777,15809)]
def run(*a): sp.run(a,check=True)
from faster_whisper import WhisperModel
m=WhisperModel("small.en",compute_type="int8")
os.makedirs("out",exist_ok=True); rep=[]
for name,a,b in P:
    f=name+"_src.mp4"
    run("yt-dlp","-q","-f","best[height<=1080]","--download-sections",f"*{a}-{b}","--force-keyframes-at-cuts","-o",f,U)
    cap=cv2.VideoCapture(f); W=int(cap.get(3)); H=int(cap.get(4)); N=int(cap.get(7))
    det=cv2.FaceDetectorYN.create("yunet.onnx","",(W,H),0.7)
    cl=[]
    for i in range(30):
        cap.set(1,int(i*N/30)); ok,fr=cap.read()
        if not ok: continue
        _,fs=det.detect(fr)
        for x in (fs if fs is not None else []):
            bx=x[:4]; c=bx[:2]+bx[2:]/2
            for g in cl:
                if np.linalg.norm(c-g[0])<W*0.05: g[1].append(bx); break
            else: cl.append([c,[bx]])
    if not cl: rep.append(dict(name=name,error="no face")); continue
    g=max(cl,key=lambda g:len(g[1])*np.median([x[2] for x in g[1]])**0.5)
    x,y,w,h=np.median(np.array(g[1]),axis=0)
    cw=min(max(w*3.0,h*2.4*1080/768),W); ch=cw*768/1080
    if ch>H: ch=H; cw=ch*1080/768
    cx=int(min(max(x+w/2-cw/2,0),W-cw)); cy=int(min(max(y+h*0.55-ch/2,0),H-ch)); cw=int(cw); ch=int(ch)
    seg,_=m.transcribe(f,word_timestamps=True)
    words=[w_ for s in seg for w_ in s.words]
    def t(s): return "%d:%02d:%05.2f"%(s//3600,s%3600//60,s%60)
    ass="[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: C,Anton,100,&H0000FFFF,&H00000000,&H00000000,0,1,9,3,5,60,60,0\n\n[Events]\nFormat: Layer,Start,End,Style,Text\n"
    gr=[words[i:i+2] for i in range(0,len(words),2)]
    for i,q in enumerate(gr):
        s=q[0].start; e=min(q[-1].end+0.2, gr[i+1][0].start if i+1<len(gr) else q[-1].end+0.4)
        tx=" ".join(z.word.strip() for z in q).upper().replace("{","").replace("}","")
        ass+=f"Dialogue: 0,{t(s)},{t(max(e,s+0.1))},C,{{\\pos(540,850)}}{tx}\n"
    open(name+".ass","w").write(ass)
    gw=min(int(H*1080/1152),W)
    fc=f"[0:v]split[a][b];[a]crop={cw}:{ch}:{cx}:{cy},scale=1080:768[t];[b]crop={gw}:{H}:{(W-gw)//2}:0,scale=1080:1152[g];[t][g]vstack,setsar=1,fps=30,ass={name}.ass:fontsdir=fonts[v]"
    run("ffmpeg","-y","-loglevel","error","-i",f,"-filter_complex",fc,"-map","[v]","-map","0:a","-c:v","libx264","-crf","20","-preset","medium","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5","-ar","48000","-c:a","aac",f"out/{name}.mp4")
    run("ffmpeg","-y","-loglevel","error","-i",f"out/{name}.mp4","-vf","fps=1/6,scale=360:-1,tile=5x1","-frames:v","1",f"out/{name}_preview.jpg")
    rep.append(dict(name=name,src=[W,H],face=[int(x),int(y),int(w),int(h)],face_hits=len(g[1]),clusters=sorted([len(c[1]) for c in cl],reverse=True)[:4],text=" ".join(z.word.strip() for z in words)))
json.dump(rep,open("out/report.json","w"),indent=1)
