import json,os,subprocess as sp,sys
import cv2,numpy as np
from faster_whisper import WhisperModel
# GTA 6 marathon moments (IShowSpeed Twitch VODs), picked earlier from chat-laugh peaks
P=[["2932319814",5855,5905],["2932319814",4365,4415],["2932319814",1525,1575],["2932319814",5375,5425],["2932319814",19865,19915],["2932319814",13035,13085],["2932319814",35665,35715],["2932319814",33935,33985],["2932319814",63505,63555],["2932319814",72405,72455],["2932319814",77125,77175],["2932319814",82315,82365],["2932319814",84785,84835],["2932319814",90875,90925],["2932319814",91105,91155],["2934870795",6575,6625],["2934967396",4715,4765]]
LEN=24.0
def run(*a): sp.run(a,check=True)
os.makedirs("out",exist_ok=True); os.makedirs("review/gta",exist_ok=True)
m=WhisperModel("small.en",compute_type="int8")
rep=[]
for i,(v,a,b) in enumerate(P):
    name=f"gta{i:02d}"; src=name+"_src.mp4"
    try: run("yt-dlp","-q","-f","best[height<=1080]","--download-sections",f"*{a}-{b}","--force-keyframes-at-cuts","-o",src,"https://www.twitch.tv/videos/"+v)
    except Exception as e: rep.append(dict(name=name,error=str(e))); continue
    # loudest 24s window
    run("ffmpeg","-y","-loglevel","error","-i",src,"-ac","1","-ar","16000",name+".wav")
    import wave
    w=wave.open(name+".wav"); x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(float); sr=w.getframerate(); w.close()
    hop=sr//4; r=np.array([np.sqrt(np.mean(x[j:j+hop]**2)) for j in range(0,len(x)-hop,hop)])
    D=len(x)/sr; n=int(LEN*4)
    if len(r)<=n: ss=0
    else:
        cs=np.concatenate([[0],np.cumsum(r)]); sc=[cs[k+n]-cs[k] for k in range(len(r)-n+1)]; ss=int(np.argmax(sc))/4
    d=min(LEN,D-ss)
    cut=name+"_cut.mp4"
    run("ffmpeg","-y","-loglevel","error","-ss",str(ss),"-i",src,"-t",str(d),"-c:v","libx264","-crf","16","-c:a","aac",cut)
    cap=cv2.VideoCapture(cut); W=int(cap.get(3)); H=int(cap.get(4)); N=int(cap.get(7))
    det=cv2.FaceDetectorYN.create("yunet.onnx","",(W,H),0.7)
    cl=[]
    for k in range(30):
        cap.set(1,int(k*N/30)); ok,fr=cap.read()
        if not ok: continue
        _,fs=det.detect(fr)
        for q in (fs if fs is not None else []):
            bx=q[:4]; c=bx[:2]+bx[2:]/2
            for g in cl:
                if np.linalg.norm(c-g[0])<W*0.05: g[1].append(bx); break
            else: cl.append([c,[bx]])
    if not cl: rep.append(dict(name=name,error="no face")); continue
    g=max(cl,key=lambda g:len(g[1])*np.median([q[2] for q in g[1]])**0.5)
    fx,fy,fw,fh=np.median(np.array(g[1]),axis=0)
    cw=min(max(fw*3.0,fh*2.4*1080/768),W); ch=cw*768/1080
    if ch>H: ch=H; cw=ch*1080/768
    cx=int(min(max(fx+fw/2-cw/2,0),W-cw)); cy=int(min(max(fy+fh*0.55-ch/2,0),H-ch)); cw=int(cw); ch=int(ch)
    seg,_=m.transcribe(cut,word_timestamps=True)
    words=[z for s in seg for z in s.words]
    def t(s): return "%d:%02d:%05.2f"%(s//3600,s%3600//60,s%60)
    ass="[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: C,Anton,100,&H0000FFFF,&H00000000,&H00000000,0,1,9,3,5,60,60,0\n\n[Events]\nFormat: Layer,Start,End,Style,Text\n"
    gr=[words[k:k+2] for k in range(0,len(words),2)]
    for k,q in enumerate(gr):
        s=q[0].start; e=min(q[-1].end+0.2, gr[k+1][0].start if k+1<len(gr) else q[-1].end+0.4)
        tx=" ".join(z.word.strip() for z in q).upper().replace("{","").replace("}","")
        ass+=f"Dialogue: 0,{t(s)},{t(max(e,s+0.1))},C,{{\\pos(540,768)}}{tx}\n"
    open(name+".ass","w").write(ass)
    gw=min(int(H*1080/1152),W)
    fc=f"[0:v]split[a][b];[a]crop={cw}:{ch}:{cx}:{cy},scale=1080:768[t];[b]crop={gw}:{H}:{(W-gw)//2}:0,scale=1080:1152[g];[t][g]vstack,setsar=1,fps=30,ass={name}.ass:fontsdir=fonts[v]"
    run("ffmpeg","-y","-loglevel","error","-i",cut,"-filter_complex",fc,"-map","[v]","-map","0:a","-c:v","libx264","-crf","20","-preset","medium","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5","-ar","48000","-c:a","aac",f"out/{name}.mp4")
    run("ffmpeg","-y","-loglevel","error","-i",f"out/{name}.mp4","-vf","fps=1/4,scale=216:-1,tile=6x1","-frames:v","1",f"review/gta/{name}.jpg")
    rep.append(dict(name=name,vod=v,src_start=a+ss,dur=d,face=[int(fx),int(fy),int(fw),int(fh)],text=" ".join(z.word.strip() for z in words)))
    for f in (src,cut,name+".wav"): os.remove(f)
    json.dump(rep,open("review/gta/report.json","w"),indent=1)
