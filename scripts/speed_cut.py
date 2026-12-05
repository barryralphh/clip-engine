
import os,subprocess as sp,json
P=[["2932319814", 5855, 5905], ["2932319814", 4365, 4415], ["2932319814", 1525, 1575], ["2932319814", 5375, 5425], ["2932319814", 19865, 19915], ["2932319814", 13035, 13085], ["2932319814", 35665, 35715], ["2932319814", 33935, 33985], ["2932319814", 63505, 63555], ["2932319814", 72405, 72455], ["2932319814", 77125, 77175], ["2932319814", 82315, 82365], ["2932319814", 84785, 84835], ["2932319814", 90875, 90925], ["2932319814", 91105, 91155], ["2934870795", 6575, 6625], ["2934967396", 4715, 4765]]
def run(*a): print(a,flush=True); sp.run(a,check=True)
os.makedirs("out",exist_ok=True)
parts=[]
for i,(v,a,b) in enumerate(P):
    raw=f"raw{i}.mp4"; n=f"out/p{i:02d}.mp4"
    for t in range(3):
        try:
            run("yt-dlp","-q","-f","best[height<=1080]","--download-sections",f"*{a}-{b}","--force-keyframes-at-cuts","-o",raw,"https://www.twitch.tv/videos/"+v); break
        except Exception as e: print(e)
    else: continue
    d=float(sp.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",raw]).decode())
    d=min(d,50.0)
    run("ffmpeg","-y","-loglevel","error","-i",raw,"-t",str(d),"-vf","scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p","-af",f"aresample=48000,afade=t=in:d=0.15,afade=t=out:st={d-0.15:.2f}:d=0.15","-c:v","libx264","-preset","veryfast","-crf","20","-c:a","aac","-b:a","160k","-ar","48000","-ac","2",n)
    parts.append(n); os.remove(raw)
open("list.txt","w").write("".join(f"file '{p}'\n" for p in parts))
run("ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i","list.txt","-c","copy","-movflags","+faststart","speed_compilation.mp4")
for p in parts: os.remove(p)
print(sp.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0","speed_compilation.mp4"]).decode())
