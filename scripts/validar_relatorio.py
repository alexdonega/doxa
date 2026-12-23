#!/usr/bin/env python3
"""Validação estática do pacote, sem abrir browser; smoke test das funções JS com DOM simulado."""
from pathlib import Path
import json,subprocess,tempfile,collections
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]; report=ROOT/'report/index.html'
soup=BeautifulSoup(report.read_text(),'html.parser')
data=json.loads(soup.find(id='payload').string)
rows=data['rows']; missing=[]; bad=[]
for tag in soup.find_all(['a','img','video']):
    attr='href' if tag.name=='a' else 'src'; url=tag.get(attr,'')
    if url.startswith(('../','thumbs/','shots/')) and not (report.parent/url.split('#')[0]).is_file():missing.append(url)
for r in rows:
    for url in ([r['mediaPath']] if r['mediaPath'] else [])+list(r['files'].values()):
        if not (report.parent/url).is_file():missing.append(url)
    if r['scope']=='recente' and not r['mediaPath']:bad.append(r['code'])
    if r['mediaPath'] and r['transcriptStatus'] not in ('transcrito','sem_fala_identificada','sem_audio'):bad.append(r['code'])
    if r['transcriptStatus']=='transcrito' and (not r['segments'] or not all(x['end']>=x['start']>=0 for x in r['segments'])):bad.append(r['code'])
    # Decomposição rea-video: miniatura de cada plano com thumb_ok e relatório individual quando declarados.
    for pl in r.get('planos') or []:
        if pl[-1] and not (report.parent/'shots'/r['code']/f'{pl[0]:03d}.jpg').is_file():missing.append(f"shots/{r['code']}/{pl[0]:03d}.jpg")
    if (r.get('rea') or {}).get('report') and not (report.parent/r['rea']['report']).is_file():missing.append(r['rea']['report'])
for c in data['manual']:
    if not (report.parent/'thumbs'/f"{c['code']}.jpg").is_file():missing.append(c['code']+'.jpg')
ids=[t['id'] for t in soup.find_all(id=True)]
assert len(ids)==len(set(ids))
assert len({r['code'] for r in rows})==len(rows)
# Contas derivadas do payload (grade + metadados) para os smoke tests do JS.
meta=list((ROOT/'dados/metadados').rglob('*.json'))
assert len(rows)==len(meta),(len(rows),len(meta))
recent=sum(r['scope']=='recente' for r in rows)
hits=sum((r.get('views') or 0)>=1e5 for r in rows)
comuns=len(rows)-hits
luciano=sum(r['scope']=='recente' and r['profile']=='lucianopope' for r in rows)
assert not missing,missing
assert not bad,bad
js=soup.find_all('script')[-1].string
values={}
for t in soup.find_all(['input','select'],id=True):
    selected=t.find('option',selected=True) or t.find('option') if t.name=='select' else None
    values[t['id']]=selected.get('value','') if selected else t.get('value','')
payload=json.dumps(data,ensure_ascii=False)
stub='''const assert=require("node:assert/strict");const vals=VALUES;
const el=(id)=>({id,value:vals[id]||"",textContent:"",innerHTML:"",dataset:{},classList:{toggle(){},add(){},remove(){}},style:{setProperty(){}},addEventListener(){},append(){},focus(){},getAttribute(){return ""}});
const E=Object.fromEntries(IDS.map(id=>[id,el(id)]));
E.payload.textContent=PAYLOAD;
global.document={getElementById(id){if(id==="closeModal"||id==="player")return E[id]??(E[id]=el(id));assert(E[id],"ID ausente "+id);return E[id]},querySelectorAll(){return []},createElement(){return el("")},documentElement:el("html"),body:el("body"),addEventListener(){}};
global.window={scrollTo(){},addEventListener(){}};
global.location={hash:"#overview"};global.localStorage={getItem(){return "dark"},setItem(){}};
'''.replace('VALUES',json.dumps(values)).replace('IDS',json.dumps(ids)).replace('PAYLOAD',json.dumps(payload))
tests='''
assert(E.reelResults.textContent.includes("__RECENT__ Reels"));
assert(E.durationTable.innerHTML.includes("20–29 s"));
assert(E.typeTable.innerHTML.includes("Podcast"));
filterTo("lucianopope");assert(E.reelResults.textContent.includes("__LUCIANO__ Reels"));
E.search.value="DekJc7IO3Mn";renderReels();assert(E.reelResults.textContent.includes("1 Reels"));
openReel("DekJc7IO3Mn");assert(E.modalContent.innerHTML.includes("<video"));assert(E.modalContent.innerHTML.includes("data-seek"));closeModal();
assert(E.modalContent.innerHTML==="");
E.simN.value="60";E.simP.value="3";E.simBase.value="1000";E.simW.value="2";E.simBreak.value="411000";sim();assert(E.simTotal.textContent==="1.000.000 views");
E.search.value="";E.filterProfile.value="";E.filterScope.value="";E.filterPerf.value="hit";renderReels();assert(E.reelResults.textContent.includes("__HITS__ Reels"));E.filterPerf.value="rea";renderReels();assert(E.reelRows.innerHTML.includes("Decomposto"));E.filterPerf.value="comum";renderReels();assert(E.reelResults.textContent.includes("__COMUNS__ Reels"));if(E.payload.textContent.includes('"n_tracos"')){E.filterPerf.value="molde";renderReels();const nM=JSON.parse(E.payload.textContent).rows.filter(r=>r.vf&&r.vf.n_tracos>=5).length;assert(E.reelResults.textContent.startsWith(nM+" Reels"),"filtro do molde");}E.filterPerf.value="";E.filterScope.value="recente";renderReels();
if(E.payload.textContent.includes('"planos":[[')){assert(E.visualMetrics.innerHTML.includes("rea-video"));assert(E.padraoTabela.innerHTML.includes("<table"));assert(E.molde.innerHTML.includes("<table"));assert(E.visualHits.innerHTML.includes("data-shot"));openReel("DbtTan-zxD6");assert(E.modalContent.innerHTML.includes("data-shot")&&E.modalContent.innerHTML.includes("Decomposição"));closeModal();assert(E.modalContent.innerHTML==="");}
if(E.payload.textContent.includes('"taxas_catalogo"')){for(const id of ["temaTaxa","perfilTaxa","regimeTaxa","ganchoTaxa","combiTaxa","regimes","garantia","escoreQ","escoreT","escoreP"]){assert(E[id].innerHTML.includes("<table"),"tabela ausente em "+id);assert(!/NaN|undefined/.test(E[id].innerHTML),"NaN/undefined em "+id)}assert(E.temaNota.innerHTML.includes("Resumo"));assert(E.regimeNota.innerHTML.includes("Como ler"));assert(!/NaN|undefined/.test(E.metodo.innerHTML+E.regimesNota.innerHTML));assert((E.metodo.innerHTML.match(/<article/g)||[]).length>=5,"cards da metodologia");E.testesEscopo.value="bolso";renderPadrao();E.testesEscopo.value="";E.padraoFiltro.value="sim";renderPadrao();E.padraoFiltro.value="";renderPadrao();}
console.log("OK: navegação, filtros, tabelas, modal de vídeo, timestamps, simulador, filtro de desempenho e seções de decomposição (DOM simulado).");
console.log("OK: navegação, filtros, tabelas, modal de vídeo, timestamps e simulador (DOM simulado).");
'''
fmtbr=lambda n: f'{n:,}'.replace(',','.')  # o JS exibe contagens com separador de milhar pt-BR
tests=tests.replace('__RECENT__',fmtbr(recent)).replace('__HITS__',fmtbr(hits)).replace('__COMUNS__',fmtbr(comuns)).replace('__LUCIANO__',fmtbr(luciano))
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'check.js';p.write_text(js);subprocess.run(['node','--check',str(p)],check=True)
    p.write_text(stub+js+tests);res=subprocess.run(['node',str(p)],capture_output=True,text=True)
    if res.returncode:raise SystemExit('Falha no teste JS: '+res.stderr[-2500:])
summary={'html':str(report.relative_to(ROOT)),'bytes':report.stat().st_size,'links_catalogados':len(rows),'reels_recentes':data['stats']['recent']['n'],'mp4':sum(bool(r['mediaPath']) for r in rows),'casos_qualitativos':len(data['manual']),'transcricoes':data['stats']['transcriptStatuses'],'links_locais_ausentes':missing,'registros_invalidos':bad,'secoes':len(soup.select('.view')),'decompostos':sum(bool(r.get('planos')) for r in rows),'planos':sum(len(r.get('planos') or []) for r in rows),'validacao_js':res.stdout.strip(),'limitacao':'Teste funcional com DOM simulado; não reproduz renderização, decodificação ou interação visual em browser real.'}
(ROOT/'dados/validacao.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False,indent=2))
