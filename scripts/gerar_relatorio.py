#!/usr/bin/env python3
from pathlib import Path
import json,csv,statistics,re,datetime,collections,math,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from report_navigation import add_report_navigation
def read(p,default=None):
    try:return json.loads(p.read_text())
    except (FileNotFoundError,json.JSONDecodeError):return default
grid=read(ROOT/'dados/inventario-grade.json',[])
browser=read(ROOT/'dados/observacoes-browser.json',{})
manual=read(ROOT/'dados/casos-analisados.json',[])
# Decomposição rea-video + revisão Jev (scripts/decompor_videos.py, jev_revisar.py, destilar_rea.py) e a análise hits × comuns (analisar_padrao.py).
PLANO_KEYS=['i','ini','fim','dur','tipo','label','conf','plano','face_h','camera','trans','texto','cor','pos','fala','ia','thumb_ok']
rea={j.stem:read(j,{}) or {} for j in sorted((ROOT/'dados/rea').glob('*.json'))}
padroes=read(ROOT/'dados/padroes.json',{}) or {}
rea_meta=dict(ferramenta=(next((v.get('rea',{}).get('ferramenta') for v in rea.values() if v.get('rea')),None)),commit='80deb2b',destilados=len(rea),com_jev=sum(1 for v in rea.values() if v.get('status')=='completo'),
    planos=sum(len(v.get('planos') or []) for v in rea.values()),estado=read(ROOT/'dados/rea_estado.json',{}) or {},jev_uso=read(ROOT/'dados/jev_uso.json',{}) or {},calibracao=read(ROOT/'dados/jev_calibracao.json',{}) or {},qa_visual=read(ROOT/'dados/jev_qa_visual.json',{}) or {},
    erros_lote=[c for c,v in (read(ROOT/'dados/rea_estado.json',{}) or {}).items() if v.get('status')=='erro'],
    controles=sum(1 for j in (ROOT/'dados/metadados').glob('*/*.json') if (read(j,{}) or {}).get('controle') and (read(j,{}) or {}).get('status')=='baixado'))
profiles=browser['perfis'];start='2026-09-20';end='2026-12-22'
rows=[]
def tags(hook,caption):
    h=hook.lower(); c=caption.lower();out=[]
    if '?' in h or re.search(r'^\s*(você sabia|e se|por que|quem|como|será que|sabe quanto|o que)',h):out.append('Pergunta / curiosidade')
    if re.search(r'\b\d+\b|milh[aã]|bilh[aã]|mil\b|por cento|vezes|reais|dólares|%,|euros',h):out.append('Número / magnitude')
    if re.search(r'tesla|elon musk|apple|microsoft|google|amazon|meta\b|einstein|toyota|netflix|chatgpt|jeff bezos|sam altman|nvidia|uber\b|bill gates|mark zuckerberg|openai|starbucks',h):out.append('Marca ou notícia reconhecível')
    if re.search(r'perde|prejuízo|cuidado|engan|golpe|fraude|roub|demit|cobran|risco|erro|mult[aá]|vaza|proib|ameaça|dívida|sem saber|não paga|não pode',h):out.append('Alerta / perda evitável')
    if re.search(r'contrário|ninguém|ningu[eé]m|não é|não sabe|mas |ao invés|só que|não quer|de verdade|você acha',h):out.append('Contraste / crença')
    if re.search(r'direito|lei\b|stj|anatel|aneel|resolução|contrato|obrig[aã]|locador|inquilino|consumidor|prazo',h):out.append('Regra / direito')
    if re.search(r'comenta|comente|salve|salva|envie|manda|compartilh|direct',c):out.append('CTA de interação na legenda')
    return out or ['Outros / sem gatilho identificado']
def kind(c,t):
    lc=(c+' '+t[:200]).lower()
    if re.search(r'corretor[a]? de imóveis|agende sua visita|casa térrea|em condomínio|área construída|terreno de \d|suítes',lc):return 'Imóvel / oferta local'
    if re.search(r'gat podcast|bate-papo|episódio|podcast|convidamos|vídeo completo',lc):return 'Podcast / entrevista'
    if re.search(r'mês de vida|meu filho|família|papai|arara|felicidade|milagre|aniversário|viagem',lc):return 'Pessoal / comunidade'
    if re.search(r'agende uma demonstra|conheça (o|a) (time is money|servidor|doxa)|nosso produto|conte com|fale com nossa equipe',lc):return 'Promoção / produto'
    if t:return 'Educação / opinião / notícia'
    return 'Não classificado'
for g in grid:
 p,c=g['profile'],g['code']; m=read(ROOT/'dados/metadados'/p/(c+'.json'),{}) or {}; b=browser['detalhes'].get(c,{})
 d=m.get('upload_date'); d=(d[:4]+'-'+d[4:6]+'-'+d[6:]) if d and len(d)==8 else None
 date=b.get('data') or d
 scope='recente' if date and start<=date<=end else 'histórico' if date and date<start else 'indeterminado'
 t=read(ROOT/'transcricoes'/p/(c+'.json'),{}) or {}
 segments=t.get('segments',[])
 text=' '.join(x['text'] for x in segments)
 caption=m.get('description') or b.get('caption_resumo','')
 hook=' '.join(x['text'] for x in segments if x['start']<5) if segments else ''
 video=ROOT/'videos'/p/(c+'.mp4');media=m.get('media') or {}
 vpath=f'../videos/{p}/{c}.mp4' if video.is_file() and m.get('status')=='baixado' else None
 tx={ext:f'../transcricoes/{p}/{c}.{ext}' for ext in ['txt','srt','json'] if (ROOT/'transcricoes'/p/(c+'.'+ext)).is_file() and t.get('status') in ['transcrito','sem_fala_identificada','sem_audio']}
 rows.append(dict(profile=p,code=c,url=g['reel_url'],views=g['views_est'],label=g['views_label'],position=g['position'],date=date,dateMetadata=d,dateUI=b.get('data'),dateDiscrepancy=bool(d and b.get('data') and d!=b['data']),scope=scope,pinned=c in browser['fixados'],duration=media.get('duration_s') or b.get('duracao'),mediaPath=vpath,mediaStatus=m.get('status','pendente'),mediaBytes=media.get('bytes'),audio=media.get('audio'),caption=caption,likes=m.get('like_count'),comments=m.get('comment_count'),author=m.get('uploader'),transcriptStatus=t.get('status','pendente'),segments=segments,transcript=text,hook=hook,ending=segments[-1]['text'] if segments else '',tags=tags(hook,caption) if text else [],type=kind(caption,text),aiLabel=b.get('ia_visivel'),collab=b.get('collab'),visual=b.get('edicao'),files=tx,vf=(rea[c].get('f') if c in rea else None),planos=[[p.get(k) for k in PLANO_KEYS] for p in (rea[c].get('planos') or [])] if c in rea else None,rea=(rea[c].get('rea') if c in rea else None)))
recent=[r for r in rows if r['scope']=='recente'];hist=[r for r in rows if r['scope']=='histórico']
def metrics(rs):
 vs=[r['views'] for r in rs if r['views'] is not None]
 return dict(n=len(rs),views=sum(vs),median=statistics.median(vs) if vs else None,mean=round(statistics.mean(vs)) if vs else None,top=max(vs) if vs else None,topshare=round(100*max(vs)/sum(vs),1) if vs and sum(vs) else None,over10k=sum(v>=10000 for v in vs),over100k=sum(v>=100000 for v in vs),downloads=sum(bool(r['mediaPath']) for r in rs),transcripts=sum(r['transcriptStatus']=='transcrito' for r in rs),processed=sum(r['transcriptStatus'] in ('transcrito','sem_fala_identificada','sem_audio') for r in rs))
per={p:dict(**profiles[p],**metrics([r for r in recent if r['profile']==p]),historical=metrics([r for r in hist if r['profile']==p]),allLinks=sum(r['profile']==p for r in rows)) for p in profiles}
tagstats={}
for tag in sorted({x for r in recent for x in r['tags']}):
 subset=[r for r in recent if tag in r['tags']];tagstats[tag]=metrics(subset)
def duration_group(r):
 d=r['duration']
 if not d:return 'Não informada'
 if d<20:return 'Menos de 20 s'
 if d<30:return '20–29 s'
 if d<60:return '30–59 s'
 return '60 s ou mais'
durations={label:metrics([r for r in recent if duration_group(r)==label]) for label in ['Menos de 20 s','20–29 s','30–59 s','60 s ou mais','Não informada']}
types={label:metrics([r for r in recent if r['type']==label]) for label in sorted({r['type'] for r in recent})}
months={month:{p:metrics([r for r in recent if r['profile']==p and r['date'].startswith(month)]) for p in profiles} for month in ['2026-09','2026-10','2026-11','2026-12']}
allm=metrics(rows); rm=metrics(recent); hm=metrics(hist)
payload=dict(generated=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),period=[start,end],rows=rows,profiles=per,manual=manual,stats={'all':allm,'recent':rm,'historical':hm,'unknown':sum(r['scope']=='indeterminado' for r in rows),'missingRecent':sum(not r['mediaPath'] for r in recent),'transcriptStatuses':dict(collections.Counter(r['transcriptStatus'] for r in rows if r['mediaPath']))},tags=tagstats,months=months,durations=durations,types=types,
    reastatus='Execução local REA 6.10.1 (morluto/rea): os dois bundles públicos foram coletados. A análise estática do provedor não concluiu: compilação do helper macOS bloqueada pelo sandbox (SwiftShims/cache). Evidência e tentativa preservadas. O estudo de roteiros é engenharia reversa comportamental, não recuperação do prompt ou backend.',
    padroes=padroes,rea_meta=rea_meta,plano_keys=PLANO_KEYS)
(ROOT/'dados/catalogo.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
keys=['profile','code','url','date','dateMetadata','dateUI','scope','views','label','duration','type','mediaStatus','mediaPath','transcriptStatus','hook','ending','caption','transcript']
with (ROOT/'dados/catalogo.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(rows)
(ROOT/'dados/resumo.json').write_text(json.dumps({'stats':payload['stats'],'profiles':per,'tags':tagstats,'months':months,'durations':durations,'types':types},ensure_ascii=False,indent=2))
def sem_nan(o):
    if isinstance(o,float):return None if math.isnan(o) or math.isinf(o) else o
    if isinstance(o,dict):return {k:sem_nan(v) for k,v in o.items()}
    if isinstance(o,list):return [sem_nan(v) for v in o]
    return o
template=(ROOT/'report/template.html').read_text()
out=ROOT/'report/index.html'
out.write_text(add_report_navigation(template.replace('__PAYLOAD__',json.dumps(sem_nan(payload),ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('</','<\\/')), 'doxa'))
print('Gerado',out, 'bytes',out.stat().st_size,'links',len(rows),'recente',len(recent),'downloads',allm['downloads'],'transcritos',allm['transcripts'],'processados',allm['processed'])
