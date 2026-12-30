"""Edit authentic UI captures with the released presentation and recorded speech."""
import json
import os
from pathlib import Path
import subprocess
import textwrap
import wave

OUT = Path.cwd()/'submission'
os.chdir('trust/state/film')
script = json.loads((OUT/'narration.json').read_bytes())
FF = ['ffmpeg','-hide_banner','-loglevel','error','-y','-threads','2','-filter_threads','2']
BG = '0x092d29'
# A cut is a saved screen or a page from the deck. Only the UI gets a chapter margin.
# Cuts between screens compress waits. No progress events are generated.
edit = [
    ('01',), ('02',),
    ('glass','Source text','The quote\\nis real.','Recorded example'),
    ('quote','Source text','The flavor\\nis missing.','Recorded example'),
    ('repair','Correction','Restore a zero.\\nKeep the code.','Two recorded cases'),
    ('grade','Future AGI','Does the\\nsource agree?','Recorded grades'),
    ('06',), ('receipts','Future AGI','A second\\ncheck passes.','One repeated control'),
    ('form','Live catalog','Change the\\nsupplier text.','Recorded local run'),
    ('03',),
    ('edit','Challenge','Add a conflict\\nand a gap.','Constructed inputs'),
    ('input','Challenge','Stop Omega\\nafter the write.','Recorded local run'),
    ('04',), ('running4','Execution','Checking\\nthe source.','Waits shortened'),
    ('result','Outcome','One ready.\\nTwo held.','Recorded local run'),
    ('restart','Recovery','The saved step\\nruns again.','Recorded local run'),
    ('inspection','Field evidence','832 identifies\\nthe printer.','Recorded local run'),
    ('09',),
    ('feed','Local export','One complete\\nrecord.','No storefront write'),
    ('matched','112 natural listings','97.39% F1','Rules scored 97.55%'),
    ('matched','48 altered listings','38 to 1','Guarded rules also had 1'),
    ('07',),
    ('benchmark','450 US titles','54.62%\\nprecision','22.83% field coverage'),
    ('10',),
]
# Split long scenes at an existing rhetorical pause in the narration.
cuts = {5:(.43,('repair','Correction','Reject a\\nrisky edit.','Recorded example')),
        10:(.49,('input','Supplier draft','A printer code\\nis in the yield.','Recorded local run')),
        16:(.53,('05',)),20:(.56,('matched','112 natural listings','97.55% F1','Guarded rules led')),
        21:(.57,('matched','48 altered listings','97.37%\\nfewer errors','Absent fields only'))}
subs = []
events = []
frames = []
elapsed = 0.0
def stamp(t):
    n=round(t*1000)
    return f'00:{n//60000:02}:{n//1000%60:02},{n%1000:03}'
def clock(t):
    n=round(t*100)
    return f'0:{n//6000:02}:{n//100%60:02}.{n%100:02}'
def scene(frame,begin,end):
    name=frame[0]
    if len(frame)>1:
        _,tag,head,note=frame
        for style,x,y,value in [('Brand',49,59,'SpecProof'),('Tag',50,299,tag.upper()),
                ('Headline',46,357,head),('Note',50,845,note)]:
            events.append(f'Dialogue: 0,{clock(begin)},{clock(end)},{style},,0,0,0,,'
                          + r'{\pos('+str(x)+','+str(y)+r')\fad(120,80)}'+value.replace('\\n',r'\N')+'\n')
    frames.append((name,begin,end))

# Use digits for the quantities spoken aloud.
captions={2:'A catalog extractor answered “Fashioned Anchor Fashioned.”',
    6:'Here, Future AGI checked both versions of the glassware record.',
    10:'The supplier says cyan and 1,885 pages. The draft says black and 832.',
    17:'Look at the page yield. 832 belongs to the compatible printer.',
    20:'We replayed our original tests. On 112 natural listings, field F1 was 97.39%. Guarded rules narrowly led.',
    21:"On 48 altered listings, absent field errors fell from 38 with raw Qwen to 1. That’s a 97.37% reduction.",
    22:'On 450 short titles, simple rules won. We kept their suggestions for review. Matching their score on replay is no independent win.'}
with wave.open('voice.wav','wb') as track:
    lines=[(line,j==len(section)-2) for section in script for j,line in enumerate(section[1:])]
    if len(lines)!=len(edit):raise ValueError('Reconcile edit and narration')
    for i,(line,last) in enumerate(lines,1):
        start=elapsed
        with wave.open(f'voice{i-1}.wav','rb') as wav:
            if i==1:track.setparams(wav.getparams())
            assert track.getparams()[:3]==wav.getparams()[:3]
            hz=wav.getframerate()
            pad=int(hz*(.30 if last else .08))
            track.writeframes(wav.readframes(wav.getnframes()))
            track.writeframes(bytes(pad*wav.getnchannels()*wav.getsampwidth()))
            elapsed+=(wav.getnframes()+pad)/hz
        if i in cuts:
            portion,extra=cuts[i]
            split=start+(elapsed-start)*portion
            scene(edit[i-1],start,split)
            scene(extra,split,elapsed)
        else:scene(edit[i-1],start,elapsed)
        text=captions.get(i,line)
        if not isinstance(text,str) or not text.strip():raise ValueError('Missing caption')
        sub=textwrap.fill(text,70)
        if sub.count('\n')>1:raise ValueError('Caption exceeds two lines')
        subs.append(f'{i}\n{stamp(start)} --> {stamp(elapsed)}\n{sub}\n')
        events.append(f'Dialogue: 1,{clock(start)},{clock(elapsed)},Caption,,0,0,0,,'
                      +sub.replace('\n',r'\N')+'\n')
if elapsed>=180:raise ValueError('Shorten the narration')
styles="""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
"""
for k,font,sz,color,bold in [('Brand','Segoe UI',46,'FFFFFF',-1),('Tag','Segoe UI',26,'B9F29C',-1),
        ('Headline','Segoe UI',63,'FFFFFF',-1),('Note','Segoe UI',30,'DBEADD',0),('Caption','Segoe UI',40,'FFFFFF',0)]:
    align=2 if k=='Caption' else 7
    styles+=f'Style: {k},{font},{sz},&H00{color},&HFFFFFFFF,&H00000000,&H00000000,{bold},0,0,0,100,100,0,0,1,0,0,{align},0,0,22,1\n'
Path('type.ass').write_bytes((styles+'[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'+''.join(events)).encode())
(OUT/'SpecProof.srt').write_bytes('\n'.join(subs).encode())
subprocess.run(['pdftoppm','-png','-scale-to','1706',str(OUT/'SpecProof.pdf'),'page'],check=True)
for name in sorted({frame[0] for frame in frames}):
    slide=name.isdigit()
    file='page-'+name if slide else name
    layout='scale=1706:960,pad=1920:1080:107:0' if slide else 'scale=1368:912,pad=1920:1080:516:24'
    subprocess.run(FF+['-i',file+'.png','-vf',layout+':color='+BG+',setsar=1','-frames:v','1','-threads','1','cut-'+name+'.png'],check=True)
Path('timeline.txt').write_bytes((''.join(f"file 'cut-{name}.png'\nduration {end-start:.6f}\n" for name,start,end in frames)
                                 +f"file 'cut-{frames[-1][0]}.png'\n").encode())
print('Rendering',len(frames),'cuts,',round(elapsed,2),'seconds',flush=True)
subprocess.run(FF+['-f','concat','-safe','0','-i','timeline.txt','-i','voice.wav',
    '-vf',"fps=24,ass=type.ass,format=yuv420p",'-c:v','libx264','-preset','veryfast','-threads','3',
    '-crf','16','-c:a','aac','-b:a','128k','-shortest','-movflags','+faststart',str(OUT/'SpecProof.mp4')],check=True)
