#!/usr/bin/env python3
"""Ponte da coleta externa (zips doxa-reels) para o formato interno do pipeline.

Converte dados/metadados-<perfil>.json (consolidado da coleta fora do Mac, janela 22/09–22/12/2026)
em dados/metadados/<perfil>/<code>.json no mesmo formato do coletar_reels.py, e regenera
dados/inventario-grade.json a partir da grade mesclada. Idempotente: reescreve apenas arquivos
de perfis novos; não toca nos metadados dos 4 perfis originais."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from coletar_reels import grid, playable  # parser da grade + sonda de mídia (PyAV), sem rede
NOVOS=['carlosafsjr','uninovamotos','corealquimias','marianalimabroker']
INICIO='2026-09-22'; FIM='2026-12-22'
def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2))
    tmp.replace(path)
def main():
    rows=grid(); atomic(ROOT/'dados/inventario-grade.json',rows)
    print(f'inventario-grade.json: {len(rows)} linhas ({len({r["profile"] for r in rows})} perfis)')
    for p in NOVOS:
        cons=json.loads((ROOT/'dados'/f'metadados-{p}.json').read_text())
        baixados=fora=sem_midia=0
        for i,r in enumerate(cons['reels'],1):
            code=r['codigo']; mp=ROOT/'dados/metadados'/p/f'{code}.json'
            if mp.exists():  # não sobrescreve integração anterior nem dados de perfis antigos
                old=json.loads(mp.read_text())
                if old.get('status') in ('fora_da_janela','baixado'):
                    (baixados,fora)=(baixados+ (old['status']=='baixado'),fora+(old['status']=='fora_da_janela'))
                    continue
            vp=ROOT/'videos'/p/f'{code}.mp4'; media=playable(vp)
            data=r.get('data_upload') or ''
            in_window=INICIO<=data<=FIM
            if media: status='baixado'
            elif data and data<INICIO: status='fora_da_janela'
            else: status='sem_midia'
            rec=dict(profile=p,code=code,views_label=r.get('views_formatadas') or str(r.get('views','')),
                views_est=r.get('views'),reel_url=r.get('url') or f'https://www.instagram.com/{p}/reel/{code}/',
                source='grade via conector Instagram em 22/12/2026 (coleta externa, janela 22/09–22/12)',position=i,
                status=status,upload_date=data.replace('-','') if data else None,description=r.get('legenda'),
                like_count=r.get('likes'),comment_count=r.get('comentarios'),uploader=r.get('autor'),
                data_no_periodo=in_window,referencia_historica=False)
            if media:
                rec.update(video_path=str(vp.relative_to(ROOT)),media=media)
            elif r.get('duracao_seg'):
                rec['duracao_externa']=r['duracao_seg']
            atomic(mp,rec)
            baixados+=status=='baixado';fora+=status=='fora_da_janela';sem_midia+=status=='sem_midia'
        print(f'{p}: {len(cons["reels"])} reels -> {baixados} baixados, {fora} fora_da_janela, {sem_midia} sem_midia')
if __name__=='__main__':main()
