#!/usr/bin/env python3
"""Lote rea-video: decompõe cada MP4 do acervo (hits primeiro), com retomada, revisão gerada e piso de disco."""
from pathlib import Path
import argparse,concurrent.futures,json,os,shutil,subprocess,sys,threading,time,datetime
ROOT=Path(__file__).resolve().parents[1]
REA=ROOT/'.venv/bin/rea-video'
FFMPEG_BIN=ROOT/'.venv/lib/python3.12/site-packages/static_ffmpeg/bin/darwin_arm64'
LOG=ROOT/'dados/rea_lote.log';STATE=ROOT/'dados/rea_estado.json';OUT=ROOT/'rea'
HIT=100000;DISK_FLOOR=10*1024**3
lock=threading.Lock();stop=threading.Event();done=[0]
def read(p,default=None):
    try:return json.loads(p.read_text())
    except (FileNotFoundError,json.JSONDecodeError):return default
def atomic(path,data):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=1));tmp.replace(path)
def log(msg):
    line=datetime.datetime.now().isoformat(timespec='seconds')+' '+msg
    with lock:
        with LOG.open('a') as f:f.write(line+'\n')
        print(line,flush=True)
def finished(out):
    b=read(out/'breakdown.json')
    return bool(b and isinstance(b.get('shots'),list))
def size(path):
    return sum(f.stat().st_size for f in path.rglob('*') if f.is_file()) if path.is_dir() else 0
def job(row,threads):
    p,c=row['profile'],row['code'];mp4=ROOT/'videos'/p/(c+'.mp4');out=OUT/p/c
    env=dict(os.environ);env['PATH']=str(FFMPEG_BIN)+':'+env['PATH'];env['REA_VIDEO_THREADS']=str(threads)
    t=time.time()
    if out.exists() and not finished(out):shutil.rmtree(out)
    if not out.exists():out.mkdir(parents=True)
    def run(args):
        r=subprocess.run(args,cwd='/tmp',env=env,capture_output=True,text=True,timeout=7200)
        return r.returncode,(r.stdout+'\n'+r.stderr)[-4000:]
    code,tail=run([str(REA),'decompose',str(mp4),'-o',str(out),'--lang','en'])
    state=read(STATE,{}) or {}
    rec=dict(profile=p,views=row.get('views'),scope=row.get('scope'),duration=row.get('duration'))
    if code!=0 or not finished(out):
        rec.update(status='erro',seconds=round(time.time()-t,1),erro=tail.strip().splitlines()[-3:])
        state[c]=rec;atomic(STATE,state);log(f'ERRO {p}/{c} {rec["seconds"]}s :: '+rec['erro'][-1][:300] if rec['erro'] else f'ERRO {p}/{c}')
        return rec
    run([str(REA),'review',str(out)])
    b=read(out/'breakdown.json') or {}
    # As medições de áudio já estão em breakdown.json; os WAV só servem para escuta e ocupam ~17 MB por vídeo.
    for wav in (out/'stems').glob('*.wav'):wav.unlink()
    rec.update(status='ok',seconds=round(time.time()-t,1),shots=len(b.get('shots',[])),confianca=b.get('summary',{}).get('confidence'),bytes=size(out))
    state[c]=rec;atomic(STATE,state)
    with lock:done[0]+=1;n=done[0]
    log(f'ok {p}/{c} {rec["shots"]} planos {rec["seconds"]}s ({n})')
    return rec
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workers',type=int,default=3);ap.add_argument('--threads',type=int,default=4)
    ap.add_argument('--limit',type=int,default=0);ap.add_argument('--only',default='');ap.add_argument('--hits-only',action='store_true')
    ap.add_argument('--perfis',default='',help='restringe o lote a estes perfis (vírgula)')
    a=ap.parse_args()
    rows=[r for r in read(ROOT/'dados/catalogo.json',[]) if r.get('mediaPath') and (ROOT/'report'/r['mediaPath']).is_file()]
    only={c.strip() for c in a.only.split(',') if c.strip()}
    if only:rows=[r for r in rows if r['code'] in only]
    perfis={p.strip() for p in a.perfis.split(',') if p.strip()}
    if perfis:rows=[r for r in rows if r['profile'] in perfis]
    rows.sort(key=lambda r:(0 if (r['views'] or 0)>=HIT else 1 if r['scope']=='recente' else 2,-(r['views'] or 0)))
    pending=[r for r in rows if not finished(OUT/r['profile']/r['code'])]
    if a.limit:pending=pending[:a.limit]
    if a.hits_only:pending=[r for r in pending if (r['views'] or 0)>=HIT]
    log(f'lote: {len(rows)} vídeos, {len(pending)} pendentes, {a.workers} processos x {a.threads} threads')
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs={};queue=list(pending)
        while queue or futs:
            while queue and len(futs)<a.workers and not stop.is_set():
                if shutil.disk_usage(ROOT).free<DISK_FLOOR:stop.set();log('ABORTA: disco abaixo do piso de 10 GB');break
                row=queue.pop(0);futs[ex.submit(job,row,a.threads)]=row
            donef,_=concurrent.futures.wait(futs,timeout=5,return_when=concurrent.futures.FIRST_COMPLETED)
            for f in donef:
                row=futs.pop(f)
                try:f.result()
                except Exception as e:
                    state=read(STATE,{}) or {};state[row['code']]=dict(profile=row['profile'],views=row.get('views'),scope=row.get('scope'),status='erro',erro=[type(e).__name__+': '+str(e)[:300]]);atomic(STATE,state);log(f'ERRO {row["profile"]}/{row["code"]} {type(e).__name__}: {str(e)[:200]}')
    state=read(STATE,{}) or {};ok=sum(1 for v in state.values() if v['status']=='ok');erro=[c for c,v in state.items() if v['status']=='erro']
    log(f'fim do lote: {ok} ok, {len(erro)} erro' + (f' :: {erro}' if erro else ''))
if __name__=='__main__':main()
