#!/usr/bin/env python3
"""Transcrição offline com Faster Whisper, guardando JSON, TXT e SRT por Reel."""
from pathlib import Path
import time,json,sys,os,av,subprocess,numpy as np
from faster_whisper import WhisperModel
ROOT=Path(__file__).resolve().parents[1]
_LOCAL=ROOT.parent/'.models/hub/models--Systran--faster-whisper-small/snapshots/536b0662742c02347bc0e980a01041f333bce120'
# Sem a pasta .models original, usa o cache padrão do Hugging Face (mesmo modelo Systran/faster-whisper-small).
MODEL=_LOCAL if _LOCAL.is_dir() else 'small'
model=WhisperModel(str(MODEL),device='cpu',compute_type='int8',cpu_threads=4,num_workers=1,local_files_only=_LOCAL.is_dir())
def stamp(s,sep=','):
    ms=max(0,round(s*1000));h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);ss,ms=divmod(ms,1000);return f'{h:02}:{m:02}:{ss:02}{sep}{ms:03}'
def transcribe(path):
    dest=ROOT/'transcricoes'/path.parent.name/path.stem;dest.parent.mkdir(parents=True,exist_ok=True)
    js=dest.with_suffix('.json')
    if js.exists() and json.loads(js.read_text()).get('status') in ('transcrito','sem_audio','sem_fala_identificada'):return
    try:
        with av.open(str(path)) as container:
            if not container.streams.audio:
                js.write_text(json.dumps({'status':'sem_audio','segments':[]}));return
        pcm=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-vn','-ac','1','-ar','16000','-f','f32le','pipe:1'],timeout=180)
        waveform=np.frombuffer(pcm,dtype=np.float32)
        segments,info=model.transcribe(waveform,language='pt',beam_size=1,vad_filter=True,word_timestamps=False)
        segs=[dict(start=round(s.start,2),end=round(s.end,2),text=s.text.strip()) for s in segments if s.text.strip()]
        output={'status':'transcrito' if segs else 'sem_fala_identificada','modelo':'faster-whisper-small','idioma':'pt','video':str(path.relative_to(ROOT)),'segments':segs}
        temp=js.with_suffix('.tmp');temp.write_text(json.dumps(output,ensure_ascii=False,indent=2));temp.replace(js)
        dest.with_suffix('.txt').write_text('\n'.join(f'[{stamp(s["start"],".")} – {stamp(s["end"],".")}] {s["text"]}' for s in segs))
        dest.with_suffix('.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(s["start"])} --> {stamp(s["end"])}\n{s["text"]}' for i,s in enumerate(segs)))
        print(f'{path.parent.name}/{path.stem}: {len(segs)} segmentos',flush=True)
    except Exception as e:
        print(f'{path}: {type(e).__name__} {str(e)[:150]}',flush=True)
        js.write_text(json.dumps({'status':'erro','erro':str(e)[:150],'segments':[]},ensure_ascii=False))
if __name__=='__main__':
    watch='--watch' in sys.argv
    shard=int(os.environ.get('DOXA_SHARD','0'));shards=int(os.environ.get('DOXA_SHARDS','1'))
    import hashlib
    while True:
        coleta_concluida=(ROOT/'dados/inventario-extraido.json').exists()
        paths=sorted((ROOT/'videos').glob('*/*.mp4'), key=lambda x:x.stat().st_mtime)
        for path in paths:
            if int(hashlib.md5(path.stem.encode()).hexdigest(),16)%shards!=shard:continue
            meta=ROOT/'dados/metadados'/path.parent.name/f'{path.stem}.json'
            if not meta.exists() and path.stem!='DekJc7IO3Mn':continue
            # Do not transcribe a partially downloaded file.
            if meta.exists() and json.loads(meta.read_text()).get('status')!='baixado':continue
            transcribe(path)
        if not watch or coleta_concluida:break
        time.sleep(5)
