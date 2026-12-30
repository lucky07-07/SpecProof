"""Assemble captioned UI captures and local speech. Run from repository root."""
import json,subprocess,textwrap,wave,os
from pathlib import Path
root=Path.cwd()
out=root/'submission'
os.chdir('trust/state/film')
script=json.loads((out/'narration.json').read_bytes())
cues=[];shots=[];n=0;elapsed=0
def stamp(t):
    t=round(t*1000)
    return f'00:{t//60000:02}:{t//1000%60:02},{t%1000:03}'
with wave.open('voice.wav','wb') as audio:
    for chapter in script:
        name,*sentences=chapter
        begin=elapsed
        for text in sentences:
            with wave.open(f'voice{n}.wav','rb') as w:
                if not n:audio.setparams(w.getparams())
                assert audio.getparams()[:3]==w.getparams()[:3]
                rate=w.getframerate()
                audio.writeframes(w.readframes(w.getnframes()))
                silence=int(rate*(.30 if text==sentences[-1] else .08))
                audio.writeframes(bytes(silence*w.getnchannels()*w.getsampwidth()))
                end=elapsed+(w.getnframes()+silence)/rate
            n+=1
            cues.append(f'{n}\n{stamp(elapsed)} --> {stamp(end)}\n{textwrap.fill(text,72)}\n\n')
            elapsed=end
        files=[name]
        if name=='running0' and Path('running4.png').exists(): files+=['running4']
        for image in files:
            shots.append(f"file '{image}.png'\nduration {(elapsed-begin)/len(files):.5f}\n")
print(f'{elapsed:.2f}s',flush=True)
if elapsed>=180:raise ValueError('Shorten narration')
(out/'SpecProof.srt').write_bytes((''.join(cues).rstrip()+'\n').encode())
Path('captions.srt').write_bytes((out/'SpecProof.srt').read_bytes())
Path('timeline.txt').write_bytes((''.join(shots)+f"file '{name}.png'\n").encode())
filters="fps=24,pad=1440:1080:0:0:color=0x0b3533,subtitles=captions.srt:force_style='Fontname=Arial,Fontsize=7,MarginV=7,MarginL=6,MarginR=6,Outline=0,Shadow=0,Alignment=2',format=yuv420p"
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','timeline.txt','-i','voice.wav','-vf',filters,
 '-threads','3','-c:v','libx264','-preset','veryfast','-crf','17','-c:a','aac','-shortest','-movflags','+faststart',str(out/'SpecProof.mp4')],check=True)
