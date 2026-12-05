
import json,os,re,subprocess as sp,sys
VOD,SEG=sys.argv[1],int(sys.argv[2]); L=10800
B,E=SEG*L,(SEG+1)*L
U="https://www.twitch.tv/videos/"+VOD
OUT=f"review/speed/{VOD}_{SEG}"; os.makedirs(OUT,exist_ok=True)
def run(*a): print(a,flush=True); sp.run(a,check=True)
run("./TwitchDownloaderCLI","chatdownload","--id",VOD,"-b",str(B),"-e",str(E),"-o","chat.json")
pat=re.compile(r"\b(lul\w*|omegalul|kekw?\w*|lmf?ao+|lol|icant|dead|ahaha\w*|haha\w*|cooked|crying|screaming)\b|💀|😭|😂|🤣",re.I)
hits={}
for c in json.load(open("chat.json"))["comments"]:
    t=c["content_offset_seconds"]
    b=int(t//10); h,n=hits.get(b,(0,0)); hits[b]=(h+bool(pat.search(c["message"]["body"])),n+1)
sc=[]
for b in range(B//10,E//10):
    h=sum(hits.get(b+i,(0,0))[0] for i in range(3)); n=sum(hits.get(b+i,(0,0))[1] for i in range(3))
    if n>20: sc.append((h*(h/n)**0.5,b*10,h,n))
sc.sort(reverse=True)
r=[]
for s,t,h,n in sc:
    if all(abs(t-x[1])>150 for x in r): r.append((s,t,h,n))
    if len(r)==4: break
from faster_whisper import WhisperModel
m=WhisperModel("small.en",compute_type="int8")
res=[]
for i,(s,t,h,n) in enumerate(r):
    a,b=max(0,t-35),t+15
    f=f"c{i}.mp4"
    try: run("yt-dlp","-q","-f","best[height<=1080]","--download-sections",f"*{a}-{b}","-o",f,U)
    except Exception as e: print(e); continue
    seg,_=m.transcribe(f,vad_filter=True)
    tx=[f"{x.start:.1f}-{x.end:.1f} {x.text.strip()}" for x in seg]
    run("ffmpeg","-y","-loglevel","error","-i",f,"-vf","fps=1/5,scale=480:-1,tile=2x5","-frames:v","1",f"{OUT}/c{i}.jpg")
    res.append(dict(id=i,vod=VOD,start=a,end=b,peak=t,laughs=h,msgs=n,transcript=tx))
    json.dump(res,open(f"{OUT}/candidates.json","w"),indent=1); os.remove(f)
