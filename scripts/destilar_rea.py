#!/usr/bin/env python3
"""Destila cada decomposição (rea-video + revisão Jev) em um vetor de features por vídeo, a linha de planos e as miniaturas usadas no relatório."""
from pathlib import Path
import argparse,json,statistics,sys
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];REA=ROOT/'rea';DST=ROOT/'dados/rea';SHOTS=ROOT/'report/shots'
KINDS={'person_talking':'pct_falando','illustrative':'pct_ilustrativo','document':'pct_documento','screen':'pct_tela','text_card':'pct_cartao','split_screen':'pct_split'}
PROD={'live_action':'pct_live','ai_video':'pct_ai','avatar':'pct_ai','still_motion':'pct_still','static_hold':'pct_still','code_render':'pct_code','cg_3d':'pct_code','anim_2d':'pct_code','stop_motion':'pct_code','screen_capture':'pct_screen','film_footage':'pct_film'}
CLOSE={'extreme close-up','close-up','medium close-up','ecu','cu','mcu'}
# Traços do molde dos hits, medidos dentro do assunto de bolso em analisar_padrao.py. Limiares redondos para não ficarem ajustados ao resultado.
TRACOS={'curto':lambda f:(f.get('duracao') or 999)<=30,'corte_cedo':lambda f:(f['primeiro_corte_s'] if f.get('primeiro_corte_s') is not None else (f.get('duracao') or 999))<=2,
    'rosto_grande':lambda f:(f.get('face_h_medio') or 0)>=0.25,'legenda_amarela':lambda f:f.get('cor_legenda')=='yellow','legenda_meio':lambda f:f.get('faixa_legenda')=='middle',
    'gancho_pergunta':lambda f:f.get('hook_type') in ('question','shock'),'direito_desconhecido':lambda f:bool(f.get('unknown_right')),'pede_comentario':lambda f:bool(f.get('cta_comment'))}
def read(p,default=None):
    try:return json.loads(p.read_text())
    except (FileNotFoundError,json.JSONDecodeError):return default
def choice(a):return a.get('choice') if isinstance(a,dict) and a.get('type')=='choice' else None
def prob(a,k):return round((a or {}).get('probabilities',{}).get(k,0),3) if k else None
def nov(a):return round(a['noul'],2) if isinstance(a,dict) and 'noul' in a else None
def weighted(acc):
    """acc: {valor: peso} → (valor dominante, pesos)."""
    return max(acc.items(),key=lambda x:x[1])[0] if acc else None
def thumb(src,dst,w=144):
    try:
        im=Image.open(src).convert('RGB');im=im.resize((w,round(im.height*w/im.width)),Image.LANCZOS);dst.parent.mkdir(parents=True,exist_ok=True);im.save(dst,'JPEG',quality=78);return True
    except Exception:return False
def distill(d,row):
    b=read(d/'breakdown.json') or {};jr=read(d/'jev_review.json') or {};jg=read(d/'jev_gancho.json') or {}
    shots=b.get('shots') or [];js=jr.get('shots') or {};code=d.name
    dur=(b.get('source') or {}).get('duration') or row.get('duration') or 0
    T=max(dur,sum(s['duration'] for s in shots),1e-6);n=len(shots)
    f={k:0.0 for k in list(KINDS.values())+['pct_live','pct_ai','pct_still','pct_code','pct_screen','pct_baixa_conf','pct_close','pct_camera_fixo','pct_handheld','pct_jump','pct_corte','pct_transicao','pct_com_texto','pct_plano_ia','pct_rosto']}
    f.update(conf_s=0.0,face_s=0.0,face_w=0.0);cor={};faixa={};est={};planos=[]
    for s in shots:
        a=js.get(s['id']) or {};kind=choice(a.get('kind'));asp=s.get('aspects') or {};meas=(asp.get('framing') or {}).get('measured') or {}
        cam=(asp.get('camera') or {}).get('result') or {};base=s.get('base') or {};fe=s.get('features') or {};conf=base.get('confidence') or 0
        txt=(nov(a.get('has_text')) or 0)>=0.5;tr=str(s.get('transition_in') or '').split(':')[0];w=s['duration']/T
        planos.append(dict(i=s['index'],ini=round(s['start'],2),fim=round(s['end'],2),dur=round(s['duration'],2),tipo=kind,tipo_p=prob(a.get('kind'),kind),label=base.get('label'),conf=round(conf,2),decidido=base.get('decided_by'),plano=meas.get('shot_size'),face_h=round(meas.get('face_h') or 0,3),camera=cam.get('support'),trans=tr,texto=txt,cor=choice(a.get('text_color')) if txt else None,pos=choice(a.get('text_position')) if txt else None,estilo=choice(a.get('text_style')) if txt else None,fala=nov(a.get('speaking')),ia=nov(a.get('looks_ai')),thumb=f'shots/{code}/{s["index"]:03d}.jpg'))
        if kind in KINDS:f[KINDS[kind]]+=w
        f[PROD.get(base.get('label'),'pct_outros')]=f.get(PROD.get(base.get('label'),'pct_outros'),0)+w
        f['conf_s']+=conf*w;f['pct_baixa_conf']+=w if conf<0.5 else 0
        fh=meas.get('face_h') or 0
        if fh:f['face_s']+=fh*w;f['face_w']+=w
        if (meas.get('shot_size') or '').lower() in CLOSE:f['pct_close']+=w
        if (fe.get('face_presence') or 0)>=0.5:f['pct_rosto']+=w
        sup=cam.get('support') or ''
        f['pct_camera_fixo']+=w if sup=='fixed' else 0;f['pct_handheld']+=w if 'handheld' in sup else 0
        f['pct_jump']+=w if tr=='jump' else 0;f['pct_corte']+=w if tr=='cut' else 0;f['pct_transicao']+=w if tr not in ('start','cut','jump') else 0
        if txt:f['pct_com_texto']+=w
        if (nov(a.get('looks_ai')) or 0)>=0.5:f['pct_plano_ia']+=w
        if txt and choice(a.get('text_color')):
            cor[choice(a.get('text_color'))]=cor.get(choice(a.get('text_color')),0)+w;est[choice(a.get('text_style'))]=est.get(choice(a.get('text_style')),0)+w
    cues=((b.get('packaging') or {}).get('text_cues') or []);subs=[c for c in cues if c.get('kind')=='subtitle']
    for c in subs:
        k=(c.get('style') or {}).get('fill_name');bw=max(0,(c.get('t1') or 0)-(c.get('t0') or 0))
        if k:cor[k]=cor.get(k,0)+bw/T*0.5
        if c.get('band'):faixa[c['band']]=faixa.get(c['band'],0)+bw
    counts=((b.get('packaging') or {}).get('counts') or {});au=b.get('audio') or {};voice=au.get('voice') or {};music=au.get('music') or {}
    q=jg.get('quadros') or {};q0=q.get('0') or q.get('0.0') or {}
    r=jg.get('roteiro') or {};seg=row.get('segments') or [];words=len((row.get('transcript') or '').split())
    v=row.get('views') or 0
    f.update(duracao=round(T,2),n_planos=n,cortes=n-1,corte_medio_s=round(T/n,2),mediana_plano_s=round(statistics.median([s['duration'] for s in shots]),2) if shots else None,cortes_por_10s=round((n-1)/T*10,2),
        primeiro_corte_s=round(shots[0]['duration'],2) if n>1 else None,planos_3s=sum(1 for s in shots[1:] if s['start']<3),plano_mais_longo_s=round(max((s['duration'] for s in shots),default=0),2),
        gancho_tipo_plano=choice(q0.get('kind')),gancho_fala=(nov(q0.get('speaking')) or 0)>=0.5,gancho_split=choice(q0.get('kind'))=='split_screen',gancho_texto=(nov(q0.get('has_text')) or 0)>=0.5,gancho_cor=choice(q0.get('text_color')),gancho_pos=choice(q0.get('text_position')),
        parece_ia_gancho=max((nov(x.get('looks_ai')) or 0 for x in q.values()),default=None),
        tem_legenda=bool(subs),linhas_legenda=len(subs),linhas_por_10s=round(len(subs)/T*10,2),palavras_por_10s=round(sum(len((c.get('text') or '').split()) for c in subs)/T*10,2),cor_legenda=weighted(cor),faixa_legenda=weighted(faixa),estilo_legenda=weighted(est),
        altura_legenda=round(statistics.median([c.get('line_h') or 0 for c in subs]),4) if subs else None,texto_estilizado=(counts.get('text') or {}).get('huazi',0),rotulos=(counts.get('text') or {}).get('label',0),adesivos=counts.get('stickers',0),
        confianca_media=round(f.pop('conf_s'),3),face_h_medio=round(f.pop('face_s')/f.pop('face_w'),3) if f.get('face_w') else None,
        voz=bool(voice.get('present')),voz_ratio=round(voice.get('ratio') or 0,3),f0=voice.get('f0_median_hz'),musica=bool(music.get('present')),musica_ratio=round(music.get('ratio') or 0,3),bpm=music.get('tempo_bpm'),tonalidade=(music.get('key') or {}).get('tonic') if music.get('key') else None,
        sfx_n=len((au.get('sfx') or {}).get('events') or []),beat_sync=bool(au.get('beat_synced_edit')),cortes_no_beat=au.get('cuts_on_beat_ratio'),
        palavras=words or None,ppm=round(words/T*60) if words and T else None,primeira_frase_fim=round(seg[0]['end'],2) if seg else None,
        hook_type=choice(r.get('hook_type')),topic=choice(r.get('topic')),promises_money=(nov(r.get('promises_money')) or 0)>=0.5,binary_question=(nov(r.get('binary_question')) or 0)>=0.5,addresses_viewer=(nov(r.get('addresses_viewer')) or 0)>=0.5,tells_case=(nov(r.get('tells_case')) or 0)>=0.5,cites_number=(nov(r.get('cites_number')) or 0)>=0.5,fear_loss=(nov(r.get('fear_loss')) or 0)>=0.9,unknown_right=(nov(r.get('unknown_right')) or 0)>=0.5,cta_comment=(nov(r.get('cta_comment')) or 0)>=0.5,
        likes_1k=round((row.get('likes') or 0)/v*1000,1) if v else None,comentarios_1k=round((row.get('comments') or 0)/v*1000,2) if v else None)
    tr=[k for k,ok in TRACOS.items() if ok(f)];f.update(n_tracos=len(tr),tracos=tr)
    f={k:(round(x,3) if isinstance(x,float) else x) for k,x in f.items()}
    out=dict(code=code,profile=d.parent.name,views=v,scope=row.get('scope'),data=row.get('date'),duracao=f['duracao'],status='completo' if jr and jg else 'sem_jev',
        rea=dict(ferramenta=f"{b.get('tool',{}).get('name')} {b.get('tool',{}).get('version')}",veredito=(b.get('summary') or {}).get('verdict'),confianca=(b.get('summary') or {}).get('confidence'),mix=[dict(label=m.get('label'),ratio=round(m.get('ratio') or 0,3)) for m in (b.get('summary') or {}).get('production_mix') or []],transicoes=(b.get('summary') or {}).get('transitions'),resumo_legenda=(b.get('summary') or {}).get('packaging'),report=f'../rea/{d.parent.name}/{code}/report.html',storyboard=f'../rea/{d.parent.name}/{code}/storyboard.jpg'),
        f=f,planos=planos,gancho_quadros={t:dict(tipo=choice(x.get('kind')),texto=(nov(x.get('has_text')) or 0)>=0.5,cor=choice(x.get('text_color')),pos=choice(x.get('text_position')),fala=nov(x.get('speaking')),ia=nov(x.get('looks_ai'))) for t,x in q.items()},
        roteiro=dict(hook_probs=(r.get('hook_type') or {}).get('probabilities'),topic_probs=(r.get('topic') or {}).get('probabilities'),nouls={k:nov(x) for k,x in r.items() if 'noul' in (x or {})}))
    for p in planos:
        p['thumb_ok']=thumb(d/'shots'/f"shot_{p['i']:03d}_first.jpg",SHOTS/code/f"{p['i']:03d}.jpg") or thumb(d/'shots'/f"shot_{p['i']:03d}.jpg",SHOTS/code/f"{p['i']:03d}.jpg")
    return out
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--force',action='store_true');ap.add_argument('--only',default='');a=ap.parse_args()
    rows={r['code']:r for r in read(ROOT/'dados/catalogo.json',[])}
    state=read(ROOT/'dados/rea_estado.json',{}) or {}
    DST.mkdir(parents=True,exist_ok=True);n=0
    for bp in sorted(REA.glob('*/*/breakdown.json')):
        d=bp.parent;code=d.name
        if a.only and code not in a.only.split(','):continue
        if state.get(code,{}).get('status','ok')!='ok':continue
        if not a.force and (DST/(code+'.json')).is_file() and read(DST/(code+'.json'),{}).get('status')=='completo' and (d/'jev_review.json').is_file():continue
        if not (d/'jev_review.json').is_file() or not (d/'jev_gancho.json').is_file():
            if not a.force and (DST/(code+'.json')).is_file():continue
        try:out=distill(d,rows.get(code,{}))
        except Exception as e:print(code,'erro',type(e).__name__,str(e)[:160]);continue
        (DST/(code+'.json')).write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')));n+=1
    done=list(DST.glob('*.json'));comp=sum(1 for p in done if read(p,{}).get('status')=='completo')
    print(f'destilados {n}; total {len(done)} ({comp} com revisão Jev)')
if __name__=='__main__':main()
