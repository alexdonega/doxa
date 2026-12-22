#!/usr/bin/env python3
"""Baixa como controles os Reels históricos sem 100 mil views que a coleta original pulou (status fora_da_janela): são a comparação do mesmo período dos hits.
Mesmo acesso público sem cookies de coletar_reels.py; grava só em dados/metadados e videos/."""
from pathlib import Path
import argparse,datetime,json,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import yt_dlp
from coletar_reels import ROOT,playable,Logger,clean_error,atomic
HOJE=datetime.date.today().isoformat()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--desde',default='');ap.add_argument('--limit',type=int,default=0);ap.add_argument('--only',default='');a=ap.parse_args()
    rows=json.loads((ROOT/'dados/catalogo.json').read_text())
    todo=[r for r in rows if not r['mediaPath'] and r.get('date') and r['date']>=a.desde and (not a.only or r['code'] in a.only.split(','))]
    print('controles a baixar:',len(todo),flush=True);n=0
    for row in todo:
        code,p=row['code'],row['profile'];mp=ROOT/'dados/metadados'/p/f'{code}.json';vp=ROOT/'videos'/p/f'{code}.mp4'
        old=json.loads(mp.read_text()) if mp.is_file() else {}
        m=playable(vp) if vp.is_file() else None
        if m and old.get('status')=='baixado':continue
        vp.parent.mkdir(parents=True,exist_ok=True)
        result=dict(old,status='pendente',controle='baixado em '+HOJE+' como controle histórico sem 100 mil views (a coleta original só arquivava históricos de 100 mil+)')
        try:
            with yt_dlp.YoutubeDL({'quiet':True,'no_warnings':True,'logger':Logger(),'noplaylist':True,'format':'bv*[height<=720]+ba/b[height<=720]/b','merge_output_format':'mp4','outtmpl':str(vp.parent/'%(id)s.%(ext)s'),'ffmpeg_location':str(Path.home()/'.local/bin/ffmpeg'),'socket_timeout':20,'retries':1,'fragment_retries':1,'restrictfilenames':False}) as ydl:
                info=ydl.extract_info(f'https://www.instagram.com/reel/{code}/',download=True) or {}
            for k in ('id','title','description','duration','timestamp','upload_date','uploader','uploader_id','view_count','like_count','comment_count','webpage_url','channel','channel_id'):
                if info.get(k) is not None:result[k]=info[k]
            m=playable(vp)
            if m:result.update(status='baixado',video_path=str(vp.relative_to(ROOT)),media=m)
            else:result.update(status='sem_midia')
        except Exception as e:
            err=clean_error(e);result.update(status='erro',erro=err)
            if 'HTTP Error 429' in err or 'Too Many Requests' in err:
                atomic(mp,result);print('limite de requisições atingido; parando',flush=True);break
        atomic(mp,result);n+=1
        print(f"{n:03d} @{p}/{code}: {result['status']} {result.get('upload_date','-')} {round((m or {}).get('duration_s') or 0,1)}s",flush=True)
        if a.limit and n>=a.limit:break
        time.sleep(1.0)
if __name__=='__main__':main()
