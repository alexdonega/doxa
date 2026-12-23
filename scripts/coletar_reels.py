#!/usr/bin/env python3
"""Inventário observado e obtenção de Reels pelas URLs públicas (sem cookies).
Etapa reexecutável; mantém metadados sanitizados, arquivos originais e estado individual."""
from pathlib import Path
import re,json,datetime,concurrent.futures,threading,time,sys,traceback
import av, yt_dlp
ROOT=Path(__file__).resolve().parents[1]
START='20260920'; END='20261218'
def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2))
    tmp.replace(path)
def num(v):
    v=v.replace('\xa0',' ').strip().lower()
    m=re.fullmatch(r'([\d.,]+)\s*(mi|mil)?',v)
    if not m:return None
    x=m[1].replace('.','').replace(',','.')
    return int(float(x)*{'mi':1000000,'mil':1000,None:1}[m[2]])
def grid():
    result=[]; p=None
    for l in (ROOT/'dados/grades-reels.txt').read_text().splitlines():
        if l.startswith('['):p=l[1:-1];continue
        if not p or not l or l.startswith('#'):continue
        for token in l.split('|'):
            c,v=token.split(':',1); result.append(dict(profile=p,code=c,views_label=v,views_est=num(v),reel_url=f'https://www.instagram.com/{p}/reel/{c}/',source='grade Reels observada em 18/12/2026',position=sum(x['profile']==p for x in result)+1))
    return result
def playable(path):
    if not path.exists(): return None
    try:
        with av.open(str(path)) as c:
            v=next((s for s in c.streams if s.type=='video'),None)
            a=next((s for s in c.streams if s.type=='audio'),None)
            if v is None:return None
            duration=c.duration/1e6 if c.duration else None
            if not duration:return None
            return dict(duration_s=round(duration,3),width=v.width,height=v.height,audio=bool(a),bytes=path.stat().st_size)
    except Exception:return None
class Logger:
    def debug(self,msg):pass
    def warning(self,msg):pass
    def error(self,msg):pass
lock=threading.Lock();rate_limit=threading.Event(); done=0
def clean_error(e):
    return re.sub(r'https?://\S+','[URL omitida]',str(e))[:400]
def job(row):
    global done
    code,p=row['code'],row['profile']
    mp=ROOT/'dados/metadados'/p/f'{code}.json'; vp=ROOT/'videos'/p/f'{code}.mp4'
    if mp.exists():
        old=json.loads(mp.read_text())
        if old.get('status') in ('fora_da_janela','baixado') and (old['status']!='baixado' or playable(vp)):return old
    if rate_limit.is_set():return dict(row,status='pausado_limite')
    vp.parent.mkdir(parents=True,exist_ok=True)
    result=dict(row,status='pendente')
    # High historical performers are clearly separated.
    def filt(info,*,incomplete=False):
        if incomplete:return None
        date=info.get('upload_date')
        for k in ('id','title','description','duration','timestamp','upload_date','uploader','uploader_id','view_count','like_count','comment_count','webpage_url','channel','channel_id'):
            if info.get(k) is not None:result[k]=info.get(k)
        inp=bool(date and START<=date<=END)
        historical=bool(date and date<START and (row['views_est'] or 0)>=100000)
        result.update(data_no_periodo=inp,referencia_historica=historical)
        if not (inp or historical):return 'fora da janela e não é referência histórica de 100 mil+ views' if date else 'data não disponível'
        if playable(vp):return 'mídia já verificada'
        return None
    try:
        with yt_dlp.YoutubeDL({'quiet':True,'no_warnings':True,'logger':Logger(),'noplaylist':True,
            'format':'bv*[height<=720]+ba/b[height<=720]/b','merge_output_format':'mp4',
            'outtmpl':str(vp.parent/'%(id)s.%(ext)s'),'ffmpeg_location':str(Path.home()/'.local/bin/ffmpeg'),
            'socket_timeout':20,'retries':1,'fragment_retries':1,'match_filter':filt,'restrictfilenames':False}) as ydl:
            info=ydl.extract_info(f'https://www.instagram.com/reel/{code}/',download=True)
            if info and not result.get('upload_date'):filt(info)
        m=playable(vp)
        if m:
            result.update(status='baixado',video_path=str(vp.relative_to(ROOT)),media=m)
        elif result.get('upload_date') and not(result.get('data_no_periodo') or result.get('referencia_historica')):result['status']='fora_da_janela'
        else:result['status']='sem_midia'
    except Exception as e:
        err=clean_error(e)
        result.update(status='erro',erro=err)
        if 'HTTP Error 429' in err or 'Too Many Requests' in err:rate_limit.set()
    atomic(mp,result)
    with lock:
        done+=1; print(f"{done:03d} @{p}/{code}: {result['status']} {result.get('upload_date','-')}",flush=True)
    return result
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--start',default=START);ap.add_argument('--end',default=END)
    a=ap.parse_args();START=a.start;END=a.end
    rows=grid(); atomic(ROOT/'dados/inventario-grade.json',rows)
    # Campeões e exemplos recentes antes da fila longa; depois alterna perfis pela posição.
    priority={'DekJc7IO3Mn','DbtTan-zxD6','DTTNGY7jkiO','DTdvaqvErM2','DTiwADXkrgL','DdE2e7NpmCl','DdzvuDAuxYA','DgQT45tP_Fd','Df5NSf9Plnk','Deuf6rZTXhW','Dd1BmX3zy7k','Dgph2DpOno8','DgfRv1MOd0m','Ddta9jfNFr9'}
    rows.sort(key=lambda r:(r['code'] not in priority,r['position']))
    print(f'Total: {len(rows)} links. Janela {START}–{END}.',flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(job,rows))
    atomic(ROOT/'dados/inventario-extraido.json',results)
    from collections import Counter
    print(Counter(x['status'] for x in results),flush=True)
