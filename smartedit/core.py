"""Local, non-destructive video editing. No network calls in the editing pipeline."""
from __future__ import annotations
import json, os, re, shutil, subprocess, tempfile, unicodedata, math
from pathlib import Path
from difflib import SequenceMatcher

def workspace():
    return Path(os.environ.get('SMARTEDIT_WORKSPACE', str(Path.home()/'SmartEditWorkspace'))).expanduser().resolve()

def path(value, *, output=False):
    root=workspace(); root.mkdir(parents=True,exist_ok=True)
    p=(root/str(value)).resolve()
    if not p.is_relative_to(root): raise ValueError('Path outside SMARTEDIT_WORKSPACE')
    if output:
        if p.exists(): raise FileExistsError('Refusing to overwrite existing file')
        p.parent.mkdir(parents=True,exist_ok=True)
    elif not p.is_file(): raise FileNotFoundError(str(p))
    return p

def run(args, **kwargs):
    r=subprocess.run(args, capture_output=True, text=True, timeout=7200, **kwargs)
    if r.returncode: raise RuntimeError(r.stderr[-2500:])
    return r.stdout, r.stderr

def probe(p):
    raw,_=run(['ffprobe','-v','error','-protocol_whitelist','file,pipe','-show_streams','-show_format','-of','json',str(p)])
    d=json.loads(raw); v=next((s for s in d['streams'] if s['codec_type']=='video'),None)
    a=next((s for s in d['streams'] if s['codec_type']=='audio'),None)
    return {'duration':float(d['format']['duration']),'width':v.get('width') if v else None,'height':v.get('height') if v else None,'video':bool(v),'audio':bool(a),'bytes':int(d['format'].get('size',0))}

def inspect(source): return probe(path(source))

def overlay_renderer():
    from importlib.util import find_spec
    try:
        if find_spec('PIL'): return 'pillow'
    except (ImportError,ValueError): pass
    try:
        out,_=run(['ffmpeg','-hide_banner','-filters'])
        if any(re.match(r'^\s*\S+\s+drawtext\s',line) for line in out.splitlines()): return 'drawtext'
    except Exception: pass
    return 'none'

def doctor():
    from importlib.util import find_spec
    from . import integrations
    try: integrations_now={u['id']:bool(integrations._command(u)[0]) for u in integrations._load()}
    except Exception: integrations_now={}
    return {'ffmpeg':bool(shutil.which('ffmpeg')),'ffprobe':bool(shutil.which('ffprobe')),'whisper':bool(find_spec('faster_whisper')),'overlay':overlay_renderer(),'integrations':integrations_now,'workspace':str(workspace()),'offline_render':True}

def normalize_ranges(ranges,duration):
    if not math.isfinite(duration) or duration<=0: raise ValueError('Invalid duration')
    out=[]
    for a,b in sorted(ranges):
        a,b=float(a),float(b)
        if not all(map(math.isfinite,(a,b))) or a<0 or b>duration+0.02 or b<=a: raise ValueError('Invalid interval')
        b=min(b,duration)
        if out and a<=out[-1][1]+0.001: out[-1][1]=max(b,out[-1][1])
        else: out.append([a,b])
    return out

def complement(cuts,duration):
    keep=[]; pos=0.
    for a,b in normalize_ranges(cuts,duration):
        if a-pos>0.03: keep.append([pos,a])
        pos=b
    if duration-pos>0.03: keep.append([pos,duration])
    return keep

def silence_ranges(source, threshold_db=-38, min_silence=.8, padding=.18):
    if not -90<=threshold_db<=-10 or not .15<=min_silence<=20 or not 0<=padding<=2: raise ValueError('Invalid silence settings')
    p=path(source); meta=probe(p)
    if not meta['audio']: return []
    _,log=run(['ffmpeg','-nostdin','-hide_banner','-protocol_whitelist','file,pipe','-i',str(p),'-vn','-af',f'silencedetect=noise={threshold_db}dB:d={min_silence}','-f','null','-'])
    starts=[]; cuts=[]
    for m in re.finditer(r'silence_(start|end):\s*([\d.eE+-]+)',log):
        t=float(m[2]); kind=m[1]
        if kind=='start': starts.append(t)
        elif starts:
            a=max(0,starts.pop(0)+padding); b=min(meta['duration'],t-padding)
            if b-a>.1: cuts.append([a,b])
    for t in starts:
        a=t+padding; b=meta['duration']-padding
        if b-a>.1: cuts.append([a,b])
    return normalize_ranges(cuts,meta['duration'])

def ts(value):
    h,m,s=value.replace(',','.').split(':'); return int(h)*3600+int(m)*60+float(s)

def parse_srt(text):
    result=[]
    for block in re.split(r'\n\s*\n',text.replace('\r','').strip()):
        lines=block.splitlines(); i=next((i for i,x in enumerate(lines) if '-->' in x),None)
        if i is None: continue
        a,b=lines[i].split('-->'); result.append({'start':ts(a.strip()),'end':ts(b.strip().split()[0]),'text':' '.join(lines[i+1:]).strip()})
    return result

def norm(t):
    return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',t).casefold()))

def speech_review(subtitle):
    segs=parse_srt(path(subtitle).read_text(encoding='utf-8-sig')); result=[]
    for i,s in enumerate(segs):
        t=norm(s['text']); words=t.split(); reasons=[]
        if len(words)>=3 and any(words[j]==words[j+1] for j in range(len(words)-1)): reasons.append('adjacent word repetition')
        if re.search(r'\b(?:hã|ahn|uh|hum|erm|um)\b',t): reasons.append('possible filler; context matters')
        if i+1<len(segs):
            n=segs[i+1]; nt=norm(n['text'])
            if len(words)>=4 and n['start']-s['end']<4 and SequenceMatcher(None,t,nt).ratio()>=.78: reasons.append('possible adjacent retake')
        if reasons: result.append({**s,'reasons':reasons,'auto_remove':False})
    return result

def plan(source, subtitle=None, threshold_db=-38, min_silence=.8, padding=.18):
    m=inspect(source); cuts=silence_ranges(source,threshold_db,min_silence,padding)
    return {'source':source,'duration':m['duration'],'silence_candidates':cuts,'speech_review':speech_review(subtitle) if subtitle else [],'suggested_keep':complement(cuts,m['duration']),'note':'Review deliberate pauses and demo audio; speech candidates are never automatically removed.'}

def format_ts(t):
    ms=max(0,round(t*1000)); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'

def srt_text(segs):
    return '\n\n'.join(f"{i}\n{format_ts(s['start'])} --> {format_ts(s['end'])}\n{s['text']}" for i,s in enumerate(segs,1))+'\n'

def transcribe(source, output, model_dir, language='pt'):
    from faster_whisper import WhisperModel
    src=path(source); dst=path(output,output=True)
    # Directory must exist locally; do not implicitly download a model.
    model=Path(model_dir).expanduser().resolve()
    if not model.is_dir(): raise ValueError('Provide an existing local faster-whisper model directory')
    if not (model/'model.bin').is_file(): raise ValueError('Local CTranslate2 model.bin not found')
    w=WhisperModel(str(model),device='cpu',compute_type='int8',local_files_only=True)
    segments,_=w.transcribe(str(src),language=language,vad_filter=True)
    result=[{'start':s.start,'end':s.end,'text':s.text.strip()} for s in segments]
    with dst.open('x',encoding='utf-8') as f: f.write(srt_text(result))
    return {'output':str(dst),'segments':len(result)}

def remap_subtitles(subtitle,keep):
    out=[]; offset=0.; segs=parse_srt(path(subtitle).read_text(encoding='utf-8-sig'))
    for a,b in keep:
        for s in segs:
            x=max(a,s['start']); y=min(b,s['end'])
            if y-x>.07: out.append({'start':offset+x-a,'end':offset+y-a,'text':s['text']})
        offset+=b-a
    return out

def write_subtitles(subtitle,output,keep):
    dst=path(output,output=True)
    with dst.open('x',encoding='utf-8') as f: f.write(srt_text(remap_subtitles(subtitle,keep)))
    return {'output':str(dst)}

def _overlay_png(text,width,font_size,destination):
    from PIL import Image, ImageDraw, ImageFont
    font=None
    for candidate in ('/System/Library/Fonts/Supplemental/Arial Unicode.ttf','/System/Library/Fonts/Supplemental/Arial.ttf','/System/Library/Fonts/Helvetica.ttc','/System/Library/Fonts/SFNS.ttf','DejaVuSans.ttf'):
        try:
            font=ImageFont.truetype(candidate,font_size); break
        except (OSError,ValueError): continue
    if font is None:
        try: font=ImageFont.load_default(size=font_size)
        except TypeError: font=ImageFont.load_default()
    probe=Image.new('RGBA',(8,8),(0,0,0,0)); measure=ImageDraw.Draw(probe)
    max_width=int(width*.86); words=text.split(); lines=[]; current=''
    for word in words:
        candidate=(current+' '+word).strip()
        if current and measure.textlength(candidate,font=font)>max_width:
            lines.append(current); current=word
        else: current=candidate
    if current: lines.append(current)
    if not lines: lines=[text]
    if len(lines)>4:
        rest=' '.join(lines[3:])
        while rest and measure.textlength(rest+'…',font=font)>max_width: rest=rest[:-1]
        lines=lines[:3]+[(rest or text[:1])+'…']
    line_height=int(font_size*1.32); pad_x=max(12,font_size//2); pad_y=max(8,font_size//3)
    text_width=max(1,int(max(measure.textlength(line,font=font) for line in lines)))
    image_width=max(int(width*.42),min(width-2*pad_x,text_width+2*pad_x))
    image_height=line_height*len(lines)+2*pad_y
    image=Image.new('RGBA',(image_width,image_height),(0,0,0,0)); draw=ImageDraw.Draw(image)
    draw.rounded_rectangle([0,0,image_width-1,image_height-1],radius=max(8,font_size//2),fill=(7,17,31,194))
    for i,line in enumerate(lines):
        x=(image_width-draw.textlength(line,font=font))/2
        draw.text((x,pad_y+i*line_height),line,font=font,fill=(255,255,255,255))
    image.save(destination,'PNG')
    return destination

def render(source,output,keep=None,aspect='16:9',resolution=720,title='',github='',github_at=30.,outro=None,denoise=False,normalize=True,subtitle=None):
    src=path(source); dst=path(output,output=True); m=probe(src)
    if dst.suffix.lower()!='.mp4': raise ValueError('Output must be MP4')
    if not m['video']: raise ValueError('Video required')
    if aspect not in ('16:9','9:16','1:1') or resolution not in (720,1080): raise ValueError('Invalid output format')
    keep=normalize_ranges(keep if keep is not None else [[0,m['duration']]],m['duration'])
    if not keep or len(keep)>180: raise ValueError('Use 1–180 kept ranges')
    if any(len(s)>180 or '\n' in s or '\r' in s for s in (title,github)): raise ValueError('Overlay must be one line, <=180 characters')
    if not math.isfinite(github_at) or github_at<0: raise ValueError('Invalid overlay time')
    w,h=(int(resolution*16/9)//2*2,resolution) if aspect=='16:9' else (resolution,int(resolution*16/9)//2*2) if aspect=='9:16' else (resolution,resolution)
    fit=f'scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=30,format=yuv420p'
    duration=sum(b-a for a,b in keep); warnings=[]
    overlays=[(name,txt.strip(),start,end) for name,txt,start,end in [('title',title,0.,min(5,duration)),('github',github,github_at,min(github_at+6,duration))] if txt.strip() and end>start]
    renderer=overlay_renderer() if overlays else 'none'
    if overlays and renderer=='none':
        warnings.append('Text overlays were skipped: install pillow (pip install -e ".[overlay]") or use an FFmpeg build with drawtext.')
        overlays=[]
    with tempfile.TemporaryDirectory(prefix='smartedit-') as td:
        temp=Path(td); cmd=['ffmpeg','-nostdin','-hide_banner','-v','error','-protocol_whitelist','file,pipe','-i',str(src)]; filters=[]; parts=[]
        for i,(a,b) in enumerate(keep):
            filters.append(f'[0:v]trim=start={a:.6f}:end={b:.6f},setpts=PTS-STARTPTS,{fit}[v{i}]')
            aud=f'[0:a]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo' if m['audio'] else f'anullsrc=r=48000:cl=stereo,atrim=duration={b-a:.6f}'
            filters.append(f'{aud}[a{i}]'); parts.append(f'[v{i}][a{i}]')
        filters.append(''.join(parts)+f'concat=n={len(keep)}:v=1:a=1[vbase][abase]')
        vf=[]; af=[]
        if denoise: af.append('afftdn=nf=-25')
        if normalize: af.append('loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000')
        next_input=1
        outro_index=None
        if outro:
            op=path(outro); om=probe(op)
            if not om['video']: raise ValueError('Outro must be a video')
            outro_index=next_input; next_input+=1
            cmd+=['-protocol_whitelist','file,pipe','-i',str(op)]
        image_inputs=[]
        if renderer=='pillow':
            for i,(name,txt,start,end) in enumerate(overlays):
                png=_overlay_png(txt,w,max(24,w//36),temp/f'{name}.png')
                cmd+=['-loop','1','-framerate','30','-i',str(png)]
                image_inputs.append((f'ovl{i}',next_input,start,end)); next_input+=1
        elif renderer=='drawtext':
            for name,txt,start,end in overlays:
                (temp/f'{name}.txt').write_text(txt,encoding='utf-8'); size=max(24,w//36)
                vf.append(f"drawtext=textfile={name}.txt:expansion=none:fontcolor=white:fontsize={size}:box=1:boxcolor=0x07111f@0.76:boxborderw=18:x=(w-tw)/2:y=h*0.09:enable='between(t,{start},{end})'")
        current='vbase'
        for label,index,start,end in image_inputs:
            filters.append(f'[{index}:v]format=rgba[{label}]')
            filters.append(f'[{current}][{label}]overlay=x=(W-w)/2:y=H*0.09:shortest=1:enable=\'between(t,{start},{end})\'[v{label}]')
            current=f'v{label}'
        filters.append(f'[{current}]'+(','.join(vf) if vf else 'null')+'[vmain]'); filters.append('[abase]'+(','.join(af) if af else 'anull')+'[amain]')
        v,a='vmain','amain'
        if outro is not None and outro_index is not None:
            om=probe(path(outro))
            filters.append(f'[{outro_index}:v]{fit},setpts=PTS-STARTPTS[vout]')
            oa=f'[{outro_index}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS' if om['audio'] else f'anullsrc=r=48000:cl=stereo,atrim=duration={om["duration"]}'
            filters.append(f'{oa}[aout]'); filters.append('[vmain][amain][vout][aout]concat=n=2:v=1:a=1[vfinal][afinal]'); v,a='vfinal','afinal'
        stage=temp/'render.mp4'
        cmd+=['-filter_complex_threads','2','-filter_complex',';'.join(filters),'-map',f'[{v}]','-map',f'[{a}]','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart','-n',str(stage)]
        run(cmd,cwd=temp); result=probe(stage)
        if not result['video'] or not result['audio'] or result['duration']<=0: raise RuntimeError('Invalid render')
        # Exclusive creation, including concurrent callers.
        with dst.open('xb') as f, stage.open('rb') as srcf: shutil.copyfileobj(srcf,f)
    result['output']=str(dst); result['kept_seconds']=duration
    result['overlay_renderer']=renderer if overlays else None
    result['warnings']=warnings
    if subtitle:
        result['subtitle_segments']=remap_subtitles(subtitle,keep)
    return result
