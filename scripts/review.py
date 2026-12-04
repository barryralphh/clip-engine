
import json,os,re,subprocess as sp,glob
VOD="2944718982"; U="https://www.twitch.tv/videos/"+VOD
OUT="review/emiru"; os.makedirs(OUT,exist_ok=True)
def run(*a): print(a,flush=True); sp.run(a,check=True)
run("./TwitchDownloaderCLI","chatdownload","--id",VOD,"-o","chat.json")
pat=re.compile(r"\b(lul\w*|omegalul|kekw?\w*|lmf?ao+|lol|icant|dead|ahaha\w*|haha\w*)\b|💀|😭|😂",re.I)
hits={}
for c in json.load(open("chat.json"))["comments"]:
    t=c["content_offset_seconds"]
    b=int(t//10); h,n=hits.get(b,(0,0)); hits[b]=(h+bool(pat.search(c["message"]["body"])),n+1)
sc=[]
for b in range(2400):
    h=sum(hits.get(b+i,(0,0))[0] for i in range(3)); n=sum(hits.get(b+i,(0,0))[1] for i in range(3))
    if n: sc.append((h*(h/n)**0.5,b*10,h,n))
sc.sort(reverse=True)
def pick(lo,hi,k):
    r=[]
    for s,t,h,n in sc:
        if lo<=t<hi and all(abs(t-x[1])>120 for x in r): r.append((s,t,h,n))
        if len(r)==k: break
    return r
c=[("fn",t-40,t+20,h,n) for s,t,h,n in pick(15150,22900,12)]+[("jc",t-40,t+20,h,n) for s,t,h,n in pick(0,15100,6)]
from faster_whisper import WhisperModel
m=WhisperModel("small.en",compute_type="int8")
res=[]
for i,(k,a,b,h,n) in enumerate(c):
    f=f"s{i:02d}.mp4"
    try: run("yt-dlp","-q","-f","best[height<=1080]","--download-sections",f"*{a}-{b}","-o",f,U)
    except Exception as e: print(e); continue
    seg,_=m.transcribe(f,vad_filter=True)
    tx=[f"{s.start:.1f}-{s.end:.1f} {s.text.strip()}" for s in seg]
    run("ffmpeg","-y","-loglevel","error","-i",f,"-vf","fps=1/10,scale=640:-1,tile=2x3","-frames:v","1",f"{OUT}/s{i:02d}.jpg")
    res.append(dict(id=i,kind=k,start=a,end=b,laughs=h,msgs=n,transcript=tx))
    json.dump(res,open(f"{OUT}/candidates.json","w"),indent=1); os.remove(f)
