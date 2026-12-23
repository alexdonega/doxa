#!/usr/bin/env python3
"""Hits (≥100 mil views) × vídeos comuns: efeito por feature com IC bootstrap e FDR, consistência por perfil, regras, molde e modelo de volume para 1 M em 90 dias."""
from pathlib import Path
import collections,datetime,json,math,sys,warnings
import numpy as np
from scipy import stats
ROOT=Path(__file__).resolve().parents[1]
HIT=100000;B=4000;rng=np.random.default_rng(20261222)
NUM=[('duracao','Duração (s)'),('n_planos','Nº de planos'),('cortes_por_10s','Cortes por 10 s'),('corte_medio_s','Plano médio (s)'),('primeiro_corte_s','Primeiro corte (s)'),('planos_3s','Cortes nos 3 primeiros s'),('plano_mais_longo_s','Plano mais longo (s)'),
 ('pct_falando','Tempo com pessoa falando'),('pct_ilustrativo','Tempo com imagens ilustrativas'),('pct_documento','Tempo com documentos'),('pct_split','Tempo em tela dividida'),('pct_tela','Tempo em tela/gravação'),('pct_cartao','Tempo em cartão de texto'),
 ('pct_close','Tempo em plano fechado'),('face_h_medio','Rosto no quadro (altura da face)'),('pct_camera_fixo','Tempo com câmera fixa'),('pct_jump','Cortes em salto (jump cut)'),('pct_plano_ia','Planos com aparência de IA'),('pct_live','Produção: filmado (fusão)'),('pct_ai','Produção: IA (fusão)'),('pct_still','Produção: foto/estática (fusão)'),
 ('linhas_por_10s','Linhas de legenda por 10 s'),('palavras_por_10s','Palavras na tela por 10 s'),('altura_legenda','Altura da legenda (fração da tela)'),('texto_estilizado','Textos estilizados (nº)'),('rotulos','Rótulos de texto (nº)'),
 ('voz_ratio','Tempo com voz'),('musica_ratio','Tempo com música'),('bpm','BPM da música'),('ppm','Palavras faladas por minuto'),('likes_1k','Curtidas por 1 mil views'),('comentarios_1k','Comentários por 1 mil views')]
BIN=[('gancho_split','Gancho em tela dividida'),('gancho_fala','Gancho com pessoa falando'),('gancho_texto','Gancho já com texto na tela'),('tem_legenda','Legenda queimada detectada'),('voz','Tem voz'),('musica','Tem música'),('beat_sync','Cortes no beat'),
 ('promises_money','Gancho promete dinheiro/benefício'),('binary_question','Gancho é pergunta binária'),('addresses_viewer','Gancho fala com você'),('tells_case','Gancho conta um caso'),('cites_number','Gancho cita número'),('fear_loss','Gancho de medo de perda'),('unknown_right','Gancho revela direito desconhecido'),('cta_comment','Legenda pede comentário'),('collab','É colaboração'),('pinned','É fixado')]
CAT=[('gancho_tipo_plano','Tipo de plano no 2º frame',{'split_screen':'Tela dividida','person_talking':'Pessoa falando','illustrative':'Imagem ilustrativa','document':'Documento','screen':'Tela','text_card':'Cartão de texto'}),
 ('gancho_cor','Cor da legenda no gancho',{'yellow':'Amarela','white':'Branca','other':'Outra','none':'Sem legenda'}),
 ('gancho_pos','Posição da legenda no gancho',{'middle':'Meio','bottom':'Terço inferior','top':'Terço superior','none':'Sem legenda'}),
 ('cor_legenda','Cor dominante da legenda',{'yellow':'Amarela','white':'Branca','other':'Outra','none':'Sem legenda'}),
 ('faixa_legenda','Faixa da legenda',{'middle':'Meio','bottom':'Terço inferior','top':'Terço superior'}),
 ('estilo_legenda','Estilo da legenda',{'plain':'Cor única','highlight':'Palavra destacada','boxed':'Palavra em caixa'}),
 ('hook_type','Tipo de gancho (Jev)',{'question':'Pergunta','shock':'Afirmação chocante','story':'História/caso','number':'Número','myth':'Inversão de crença','news':'Notícia','command':'Comando','none':'Sem gancho claro'}),
 ('topic','Tema (Jev)',{'consumer_rights':'Direito do consumidor','money':'Dinheiro/investimento','real_estate':'Imóveis/aluguel','saas_tech':'SAAS/tecnologia','personal':'Vida pessoal','news_opinion':'Notícia/opinião','promo':'Promoção do próprio produto','other':'Outro'})]
DERIV=[('tema_massa','Tema de bolso do consumidor (consumidor, dinheiro ou imóvel)')]
def read(p,default=None):
    try:return json.loads(p.read_text())
    except (FileNotFoundError,json.JSONDecodeError):return default
def cliffs(x,y):
    x=np.asarray([v for v in x if v is not None and not (isinstance(v,float) and math.isnan(v))],float);y=np.asarray([v for v in y if v is not None and not (isinstance(v,float) and math.isnan(v))],float)
    if not len(x) or not len(y):return None
    gt=sum((xi>y).sum() for xi in x);lt=sum((xi<y).sum() for xi in x);return float((gt-lt)/(len(x)*len(y)))
def cliffs_np(x,y):
    x=x[:,None];return float(((x>y[None,:]).sum()-(x<y[None,:]).sum())/(len(x)*len(y)))
def boot_num(h,r):
    h=np.asarray(h,float);r=np.asarray(r,float)
    if len(h)<3 or len(r)<3:return [None,None]
    d=[cliffs_np(h[rng.integers(0,len(h),len(h))],r[rng.integers(0,len(r),len(r))]) for _ in range(B)]
    return [float(np.percentile(d,2.5)),float(np.percentile(d,97.5))]
def boot_bin(h,r):
    # h, r: arrays 0/1; devolve IC da diferença de proporções (hits − comuns)
    if len(h)<3 or len(r)<3:return [None,None]
    d=[h[rng.integers(0,len(h),len(h))].mean()-r[rng.integers(0,len(r),len(r))].mean() for _ in range(B)]
    return [float(np.percentile(d,2.5)),float(np.percentile(d,97.5))]
def sem_nan(o):
    """NaN/Infinity não são JSON válido: viram null para o navegador não rejeitar o payload."""
    if isinstance(o,float):return None if math.isnan(o) or math.isinf(o) else o
    if isinstance(o,dict):return {k:sem_nan(v) for k,v in o.items()}
    if isinstance(o,list):return [sem_nan(v) for v in o]
    return o
def fdr(ps):
    m=len(ps);order=sorted(range(m),key=lambda i:ps[i]);q=[None]*m;prev=1.0
    for rank in range(m,0,-1):
        i=order[rank-1];prev=min(prev,ps[i]*m/rank);q[i]=prev
    return q
def load():
    rows={r['code']:r for r in read(ROOT/'dados/catalogo.json',[])}
    out=[]
    for p in sorted((ROOT/'dados/rea').glob('*.json')):
        d=read(p,{});r=rows.get(d.get('code'),{})
        if not d.get('f'):continue
        rec=dict(d['f']);rec.update(code=d['code'],profile=d['profile'],views=d.get('views') or r.get('views') or 0,scope=r.get('scope'),data=r.get('date'),collab=bool(r.get('collab')),pinned=bool(r.get('pinned')),status=d.get('status'))
        rec['tema_massa']=rec.get('topic') in ('consumer_rights','money','real_estate')
        rec['gancho_perda']=bool(rec.get('binary_question') or rec.get('fear_loss'))
        out.append(rec)
    return out
def val(rec,k):return rec.get(k)
def num_tests(H,R,by_profile):
    res=[]
    for k,rot in NUM:
        h=[x.get(k) for x in H];r=[x.get(k) for x in R]
        hv=[v for v in h if v is not None];rv=[v for v in r if v is not None]
        if len(hv)<5 or len(rv)<5:continue
        d=cliffs(h,r);lo,hi=boot_num(hv,rv)
        try:pv=float(stats.mannwhitneyu(hv,rv,alternative='two-sided').pvalue)
        except Exception:pv=1.0
        perf=[]
        for p,(ph,pr) in by_profile.items():
            a=[x.get(k) for x in ph if x.get(k) is not None];b=[x.get(k) for x in pr if x.get(k) is not None]
            if len(a)>=2 and len(b)>=5:perf.append(dict(perfil=p,delta=cliffs(a,b),n_hits=len(a),n_regular=len(b)))
        same=sum(1 for x in perf if x['delta'] is not None and d is not None and np.sign(x['delta'])==np.sign(d))
        res.append(dict(feature=k,rotulo=rot,tipo='numerica',hits_mediana=float(np.median(hv)),regular_mediana=float(np.median(rv)),hits_n=len(hv),regular_n=len(rv),efeito=d,ic=[lo,hi],p=pv,perfis=perf,consistentes=same,n_perfis=len(perf)))
    return res
def bin_tests(H,R,by_profile):
    res=[]
    items=[(k,rot,None) for k,rot in BIN]+[(k,rot,vals) for k,rot,vals in CAT]+[(k,rot,None) for k,rot in DERIV]
    for k,rot,vals in items:
        if vals:
            levels=sorted({x.get(k) for x in H+R if x.get(k) and (vals is None or x.get(k) in vals)})
        else:levels=[True]
        for lv in levels:
            name=rot if not vals else f'{rot}: {vals.get(lv,lv)}'
            h=np.array([1 if (x.get(k)==lv) else 0 for x in H],float);r=np.array([1 if (x.get(k)==lv) else 0 for x in R],float)
            if h.sum()+r.sum()<8:continue
            dif=float(h.mean()-r.mean());lo,hi=boot_bin(h,r)
            try:pv=float(stats.fisher_exact([[int(h.sum()),len(h)-int(h.sum())],[int(r.sum()),len(r)-int(r.sum())]])[1])
            except Exception:pv=1.0
            perf=[]
            for p,(ph,pr) in by_profile.items():
                a=np.array([1 if x.get(k)==lv else 0 for x in ph],float);b=np.array([1 if x.get(k)==lv else 0 for x in pr],float)
                if len(a)>=2 and len(b)>=5:perf.append(dict(perfil=p,delta=float(a.mean()-b.mean()),n_hits=len(a),n_regular=len(b)))
            same=sum(1 for x in perf if np.sign(x['delta'])==np.sign(dif))
            res.append(dict(feature=k if not vals else f'{k}={lv}',rotulo=name,tipo='categorica',hits_share=float(h.mean()),regular_share=float(r.mean()),hits_n=int(h.sum()),regular_n=int(r.sum()),efeito=dif,ic=[lo,hi],p=pv,perfis=perf,consistentes=same,n_perfis=len(perf)))
    return res
def molde(H,R):
    out=[]
    for k,rot in NUM:
        hv=[x.get(k) for x in H if x.get(k) is not None];rv=[x.get(k) for x in R if x.get(k) is not None]
        if len(hv)>=5 and len(rv)>=5:out.append(dict(feature=k,rotulo=rot,tipo='numerica',hits=float(np.median(hv)),regular=float(np.median(rv))))
    for k,rot,vals in CAT:
        ch={};cr={}
        for x in H:
            if x.get(k):ch[x[k]]=ch.get(x[k],0)+1
        for x in R:
            if x.get(k):cr[x[k]]=cr.get(x[k],0)+1
        if not ch:continue
        top=max(ch.items(),key=lambda t:t[1])[0]
        out.append(dict(feature=k,rotulo=rot,tipo='categorica',valor=(vals or {}).get(top,top),hits=round(ch[top]/len(H),3),regular=round(cr.get(top,0)/max(1,len(R)),3),distrib_hits={(vals or {}).get(a,a):round(b/len(H),3) for a,b in sorted(ch.items(),key=lambda t:-t[1])}))
    for k,rot in BIN:
        out.append(dict(feature=k,rotulo=rot,tipo='categorica',valor='sim' if sum(1 for x in H if x.get(k))>=len(H)/2 else 'não',hits=round(sum(1 for x in H if x.get(k))/len(H),3),regular=round(sum(1 for x in R if x.get(k))/max(1,len(R)),3)))
    return out
def regras(H,R):
    """Árvore rasa (profundidade 2) só com features de produção e roteiro; folhas com taxa de hit ≥ 50% viram regras descritivas."""
    from sklearn.tree import DecisionTreeClassifier,export_text
    feats=['duracao','cortes_por_10s','primeiro_corte_s','pct_falando','pct_ilustrativo','linhas_por_10s','gancho_split','gancho_texto','cor_legenda','faixa_legenda','hook_type','topic','musica','ppm','binary_question','fear_loss','unknown_right','cites_number','promises_money']
    X=[]
    for x in H+R:
        row=[]
        for f in feats:
            v=x.get(f)
            if isinstance(v,bool):v=int(v)
            elif isinstance(v,str):v={'yellow':1,'white':0}.get(v,0.5) if f=='cor_legenda' else {'middle':1,'bottom':0,'top':0.5}.get(v,0.5) if f=='faixa_legenda' else {'question':0,'shock':1,'story':2,'number':3,'news':4,'myth':5}.get(v,6) if f=='hook_type' else {'consumer_rights':0,'money':1,'real_estate':2,'saas_tech':3,'personal':4,'news_opinion':5,'promo':6}.get(v,7) if f=='topic' else 0
            row.append(0 if v is None else float(v))
        X.append(row)
    y=np.array([1]*len(H)+[0]*len(R));X=np.array(X,float)
    t=DecisionTreeClassifier(max_depth=2,min_samples_leaf=8,class_weight='balanced',random_state=0).fit(X,y)
    leaves=t.apply(X);out=[]
    for lf in sorted(set(leaves)):
        idx=np.where(leaves==lf)[0];hits=int(y[idx].sum())
        if hits>=3 and hits/len(idx)>=0.5:
            out.append(dict(n=int(len(idx)),hits=hits,taxa=round(hits/len(idx),3)))
    return dict(arvore=export_text(t,feature_names=feats,decimals=1,max_depth=2),folhas=out,features=feats,regras=human_rules(t,feats,X,y))
def human_rules(t,feats,X,y):
    """Traduz os caminhos da árvore em condições legíveis; só folhas com ≥ 3 hits e taxa ≥ 50%."""
    ROT=dict(NUM);UN=dict(duracao=' s',primeiro_corte_s=' s',cortes_por_10s=' cortes por 10 s',linhas_por_10s=' linhas por 10 s',ppm=' palavras/min',n_planos=' planos')
    ESPEC={'topic':{2.5:('Tema de bolso do consumidor (direito do consumidor, dinheiro ou imóvel)','Outro tema (SAAS/tecnologia, vida pessoal, notícia ou promoção)'),0.5:('Tema: direito do consumidor','Tema: dinheiro ou imóveis'),1.5:('Tema: direito do consumidor ou dinheiro','Tema: imóveis')},
        'cites_number':{0.5:('Gancho sem número ou prazo','Gancho com número ou prazo')},'binary_question':{0.5:('Gancho sem pergunta de sim/não','Gancho com pergunta de sim/não')},
        'fear_loss':{0.5:('Sem aviso de perda','Com aviso de perda')},'unknown_right':{0.5:('Sem direito desconhecido','Revela um direito desconhecido')},
        'promises_money':{0.5:('Gancho sem promessa de dinheiro','Gancho promete dinheiro ou benefício')},'gancho_split':{0.5:('Sem tela dividida no gancho','Gancho em tela dividida')},
        'gancho_texto':{0.5:('Gancho sem texto na tela','Gancho já com texto na tela')},'musica':{0.5:('Sem música','Com música')},
        'cor_legenda':{0.75:('Legenda branca, de outra cor ou ausente','Legenda amarela')},'faixa_legenda':{0.75:('Legenda no meio ou no topo','Legenda no terço inferior')},
        'hook_type':{0.5:('Gancho diferente de pergunta','Gancho em forma de pergunta'),1.5:('Gancho em pergunta ou afirmação chocante','Gancho em história, número, notícia ou outro')}}
    def cond(f,thr,left):
        if f in ESPEC:
            for k,(a,b) in ESPEC[f].items():
                if abs(thr-k)<1e-6:return a if left else b
        return f'{ROT.get(f,f)} {"≤" if left else ">"} {thr:g}{UN.get(f,"")}'
    tr=t.tree_;res=[]
    def walk(node,path):
        if tr.children_left[node]==-1:
            idx=np.where(t.apply(X)==node)[0];n=int(len(idx));h=int(y[idx].sum())
            if h>=3 and h/max(1,n)>=0.5:res.append(dict(n=n,hits=h,taxa=round(h/max(1,n),3),texto=' e '.join(path)))
            return
        f=feats[tr.feature[node]];thr=float(tr.threshold[node])
        walk(tr.children_left[node],path+[cond(f,thr,True)]);walk(tr.children_right[node],path+[cond(f,thr,False)])
    walk(0,[]);return res
def volume(cat):
    """Bootstrap: sorteia 90 vídeos da distribuição empírica de views de cada perfil (catálogo completo) e mede P(soma ≥ 1 M) em três regimes."""
    out={}
    for p,g in cat.groupby('profile'):
        v=g['views'].dropna().values.astype(float);recent=g[g['scope']=='recente'];rv=recent['views'].dropna().values.astype(float)
        m30=recent[recent['date'].fillna('')<'2026-11-18']['views'].dropna().values.astype(float)  # publicados há 30 dias ou mais na captura de 18/12/2026
        def sim(arr,n=90):
            if len(arr)<5:return None
            s=np.array([rng.choice(arr,n).sum() for _ in range(B)]);media=float(arr.mean())
            return dict(p_1m=float((s>=1e6).mean()),p_hit=float((rng.choice(arr,(B,n))>=HIT).any(axis=1).mean()),mediana=float(np.median(s)),p90=float(np.percentile(s,90)),n_base=len(arr),media=media,videos_1m=int(math.ceil(1e6/media)))
        out[p]=dict(total=sim(v),recente=sim(rv) if len(rv)>=5 else None,recente30=sim(m30) if len(m30)>=5 else None,mediana_views=float(np.median(v)),mediana_recente=float(np.median(rv)) if len(rv) else None,n=int(len(v)),n_recente=int(len(rv)),n_recente30=int(len(m30)),n_hits=int((v>=HIT).sum()),n_recente_hits=int((rv>=HIT).sum()) if len(rv) else 0,views_recente=int(rv.sum()) if len(rv) else 0,top1=round(float(v.max()/v.sum()),3),top3=round(float(np.sort(v)[-3:].sum()/v.sum()),3))
    return out
def taxas(data):
    """Taxa de hit por tema e por tipo de gancho entre os vídeos revisados, as quatro combinações de tema de bolso × gancho de pergunta ou perda, e o tema dentro de cada perfil com hits."""
    def linha(g):
        v=np.array([x['views'] for x in g if x.get('views') is not None],float);h=int((v>=HIT).sum());rec=[x for x in g if x['scope']=='recente'];ds=sorted(x['data'] for x in g if x.get('data'))
        return dict(n=len(g),hits=h,taxa=round(h/len(g),3),mediana=float(np.median(v)) if len(v) else None,p90=float(np.percentile(v,90)) if len(v) else None,n_recente=len(rec),hits_recente=sum(1 for x in rec if (x.get('views') or 0)>=HIT),de=ds[0][:7] if ds else None,ate=ds[-1][:7] if ds else None,perfis=dict(collections.Counter(x['profile'] for x in g)))
    out={}
    for k in ('topic','hook_type'):
        out[k]=[dict(nivel=lv,**linha([x for x in data if x.get(k)==lv])) for lv in sorted({x.get(k) for x in data if x.get(k)})]
        out[k].sort(key=lambda r:(-r['taxa'],-r['n']))
    out['combinacoes']=[dict(tema_massa=a,gancho_perda=b,**linha([x for x in data if x['tema_massa']==a and x['gancho_perda']==b])) for a in (True,False) for b in (True,False)]
    out['por_perfil']={p:[dict(nivel=lv,**linha([x for x in g if x.get('topic')==lv])) for lv in sorted({x.get('topic') for x in g if x.get('topic')})] for p in sorted({x['profile'] for x in data}) for g in [[x for x in data if x['profile']==p]] if sum(1 for x in g if x['views']>=HIT)>=2}
    return out
def taxas_catalogo(cat,temas):
    """Taxa de hit por tema no catálogo completo, com o tema lido pelo Jev na legenda publicada. É a versão sem viés de seleção: a coleta original só baixou os históricos com 100 mil+, então uma taxa calculada só com vídeos decompostos sai inflada."""
    tema=lambda c:(temas.get(c) or {}).get('choice') if isinstance(temas.get(c),dict) else None
    def linha(g):
        g=g[g['views'].notna()];v=g['views'].values.astype(float);h=int((v>=HIT).sum());ds=sorted(d[:7] for d in g['date'] if isinstance(d,str))
        return dict(n=int(len(g)),hits=h,taxa=round(h/len(g),3),super=int((v>=1e6).sum()),mediana=float(np.median(v)),p90=float(np.percentile(v,90)),de=ds[0] if ds else None,ate=ds[-1] if ds else None,decompostos=int(g['code'].map(lambda c:(ROOT/'dados/rea'/(c+'.json')).is_file()).sum()),perfis=dict(collections.Counter(g['profile'])))
    niveis=sorted({tema(c) for c in cat['code'] if tema(c)})
    por=[dict(nivel=lv,**linha(cat[[tema(c)==lv for c in cat['code']]])) for lv in niveis];por.sort(key=lambda r:(-r['taxa'],-r['n']))
    perfis={p:[dict(nivel=lv,**linha(g[[tema(c)==lv for c in g['code']]])) for lv in niveis if sum(tema(c)==lv for c in g['code'])>=3] for p,g in cat.groupby('profile')}
    return dict(tema=por,perfil={p:rs for p,rs in perfis.items() if rs})
def regime(cat):
    """Vídeos, hits e mediana de views por perfil e período no catálogo completo: mostra quando os hits aconteceram e quando pararam."""
    def periodo(d):
        if not isinstance(d,str):return 'sem data'
        return 'ate_jun' if d<'2026-07' else d[:7]
    ordem=['ate_jun','2026-07','2026-08','2026-09','2026-10','2026-11','2026-12','sem data'];out={}
    for p,g in cat.groupby('profile'):
        out[p]=[dict(periodo=per,n=int(len(gg)),hits=int((gg['views']>=HIT).sum()),mediana=(lambda m: float(m) if m==m else None)(gg['views'].median()),maximo=(lambda x: int(x) if x==x else None)(gg['views'].max())) for per in ordem for gg in [g[[periodo(d)==per for d in g['date']]]] if len(gg)]
    return out
def garantia(cat,temas):
    """Vídeos por trimestre que dariam 90%, 95% e 99% de chance de pelo menos um vídeo de 1 M pela taxa observada: 1 − (1 − p)ⁿ. Com zero casos, mostra o limite superior de 95% do intervalo exato (Clopper–Pearson)."""
    def n_para(p,c):return int(math.ceil(math.log(1-c)/math.log(1-p))) if 0<p<1 else None
    tema=lambda c:(temas.get(c) or {}).get('choice') if isinstance(temas.get(c),dict) else None
    bolso=cat[[tema(c) in ('consumer_rights','money','real_estate') for c in cat['code']]];rec=cat[cat['scope']=='recente'];org=rec[~rec['collab'].fillna('').astype(str).str.strip().ne('')]
    cenas={'Tema de bolso · catálogo completo':bolso,'Qualquer tema · catálogo completo':cat,'Últimos 90 dias · qualquer tema':rec,'Últimos 90 dias · sem colaborações':org}
    out=[]
    for nome,g in cenas.items():
        v=g['views'].values.astype(float);n=len(v)
        if n<5:continue
        linha=dict(cenario=nome,n=n,n_hit=int((v>=HIT).sum()),n_super=int((v>=1e6).sum()))
        for rot,k in (('hit',linha['n_hit']),('super',linha['n_super'])):
            p=k/n;linha[rot]=dict(p=round(p,4),n90=n_para(p,0.90),n95=n_para(p,0.95),n99=n_para(p,0.99),limite_super95=round(1-0.05**(1/n),4) if k==0 else None)
        out.append(linha)
    return out
def escore(data):
    """Dentro do assunto de bolso: quantos dos 8 traços do molde cada Reel tem e a taxa de hit por quantidade, por traço, por perfil e por época. Os traços vêm destilados com limiares redondos (destilar_rea.py), não ajustados ao resultado."""
    ROT={'curto':'Até 30 s','corte_cedo':'Primeiro corte até 2 s','rosto_grande':'Rosto com 1/4 da altura do quadro ou mais','legenda_amarela':'Legenda amarela','legenda_meio':'Legenda no meio da tela','gancho_pergunta':'Gancho em pergunta ou afirmação chocante','direito_desconhecido':'Gancho revela um direito desconhecido','pede_comentario':'Legenda do post pede comentário'}
    g=[x for x in data if x['tema_massa'] and x.get('tracos') is not None]
    for x in g:x['n']=len(x['tracos'])
    def linha(rs):
        if not rs:return None
        v=np.array([x['views'] for x in rs],float);h=int((v>=HIT).sum())
        return dict(n=len(rs),hits=h,taxa=round(h/len(rs),3),super=int((v>=1e6).sum()),mediana=float(np.median(v)))
    por=lambda rs:[dict(quantidade=k,**linha([x for x in rs if x['n']==k])) for k in range(9) if any(x['n']==k for x in rs)]
    sel=lambda ks:[x for x in g if x['n'] in ks]
    return dict(traços=[ROT[k] for k in ROT],por_quantidade=por(g),por_traço=[dict(traco=k,rotulo=ROT[k],com=linha([x for x in g if k in x['tracos']]),sem=linha([x for x in g if k not in x['tracos']])) for k in ROT],
        ate_2=linha(sel([0,1,2])),de_3_a_5=linha(sel([3,4,5])),de_6_a_8=linha(sel([6,7,8])),sete_mais=linha(sel([7,8])),oito=linha(sel([8])),
        por_perfil={p:por([x for x in g if x['profile']==p]) for p in sorted({x['profile'] for x in g})},
        antes_molde=linha([x for x in sel([5,6,7,8]) if x['scope']!='recente']),antes_fora=linha([x for x in sel([0,1,2,3,4]) if x['scope']!='recente']),
        janela_molde=linha([x for x in sel([5,6,7,8]) if x['scope']=='recente']),janela_fora=linha([x for x in sel([0,1,2,3,4]) if x['scope']=='recente']))
def main():
    import pandas as pd
    warnings.filterwarnings('ignore')
    data=load();cat=pd.DataFrame(read(ROOT/'dados/catalogo.json',[]));temas=read(ROOT/'dados/jev_temas_legenda.json',{}) or {};temas=temas.get('temas') or {}
    H=[x for x in data if x['views']>=HIT];R=[x for x in data if x['views']<HIT]
    profiles=sorted({x['profile'] for x in data});by={p:([x for x in H if x['profile']==p],[x for x in R if x['profile']==p]) for p in profiles}
    def rodar(h,r,b):
        ts=num_tests(h,r,b)+bin_tests(h,r,b);q=fdr([t['p'] for t in ts])
        for t,qi in zip(ts,q):t['q']=qi
        return sorted(ts,key=lambda t:-abs(t['efeito'] or 0))
    tests=rodar(H,R,by)
    # Dentro do tema de bolso: o que separa o hit do vídeo que não estourou, sem o confundo do assunto.
    Hb=[x for x in H if x['tema_massa']];Rb=[x for x in R if x['tema_massa']];byb={p:([x for x in Hb if x['profile']==p],[x for x in Rb if x['profile']==p]) for p in profiles}
    tb=rodar(Hb,Rb,byb) if len(Hb)>=5 and len(Rb)>=10 else []
    comp=[x for x in data if x.get('topic') and isinstance(temas.get(x['code']),dict) and temas[x['code']].get('choice')]
    conc=dict(n=len(comp),ok=sum(1 for x in comp if temas[x['code']]['choice']==x['topic']),bolso_ok=sum(1 for x in comp if (temas[x['code']]['choice'] in ('consumer_rights','money','real_estate'))==x['tema_massa']))
    conc=dict(n=conc['n'],ok=conc['ok'],acerto=round(conc['ok']/max(1,conc['n']),3),bolso_ok=conc['bolso_ok'],bolso_acerto=round(conc['bolso_ok']/max(1,conc['n']),3))
    allv=cat['views'].dropna().values.astype(float);srt=np.sort(allv)[::-1]
    out=dict(gerado=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),definicoes=dict(hit='≥ 100.000 views (contagem pública observada em 18/12/2026)',super='≥ 1.000.000 views',comum='< 100.000 views',efeito_numerica="Delta de Cliff (−1 a +1): positivo = maior nos hits",efeito_categorica='Diferença de proporção (hits − comuns)',ic='Intervalo de 95% por bootstrap (4.000 reamostragens)',q='q-value Benjamini-Hochberg sobre todos os testes',consistencia='Nº de perfis com ≥ 2 hits e ≥ 5 comuns em que o sinal do efeito coincide com o geral',regime30='Vídeos dos últimos 90 dias publicados há 30 dias ou mais na captura (até 17/11/2026), para não comparar vídeo de uma semana com vídeo de três meses',videos_1m='Vídeos por trimestre necessários para somar 1 M na média do regime, sem depender de viral (1 M ÷ média)'),
        n=dict(total=len(data),hits=len(H),regular=len(R),super=sum(1 for x in data if x['views']>=1e6),com_jev=sum(1 for x in data if x.get('status')=='completo'),catalogo=int(len(cat)),mp4=int(cat['mediaPath'].notna().sum()) if 'mediaPath' in cat else None,por_perfil={p:dict(hits=len(by[p][0]),regular=len(by[p][1])) for p in profiles}),
        hits=[dict(code=x['code'],profile=x['profile'],views=x['views'],data=x['data'],duracao=x.get('duracao'),n_planos=x.get('n_planos'),topic=x.get('topic'),hook_type=x.get('hook_type'),gancho_tipo_plano=x.get('gancho_tipo_plano')) for x in sorted(H,key=lambda x:-x['views'])],
        testes=tests,molde=molde(H,R),regras=regras(H,R),taxas=taxas(data),taxas_catalogo=taxas_catalogo(cat,temas),concordancia_tema=conc,regime=regime(cat),garantia=garantia(cat,temas),volume=volume(cat),
        bolso=dict(n_hits=len(Hb),n_regular=len(Rb),testes=tb,regras=regras(Hb,Rb) if tb else None),escore=escore(data),
        concentracao=dict(top1=round(float(srt[0]/srt.sum()),3),top3=round(float(srt[:3].sum()/srt.sum()),3),top10=round(float(srt[:10].sum()/srt.sum()),3),top1_codigo=str(cat.loc[cat['views'].idxmax(),'code']),top1_views=float(srt[0])),
        limites=[f'Os hits são quase todos anteriores à janela ({sum(1 for x in H if x["scope"]=="histórico")} de {len(H)}): eles pararam em setembro de 2026 nas quatro contas, então o contraste entre hits e demais mede também época e conta, não só edição.',f'{max(len(by[p][0]) for p in profiles)} dos {len(H)} hits vêm de um único perfil e 2 de um único mês: com poucos hits, efeitos são exploratórios e servem para escolher hipóteses a testar, não para prometer resultado.','Views são contagens públicas acumuladas até 18/12/2026; não mostram retenção, origem orgânica nem alcance de não seguidores.','Rótulo filmado × IA vem da fusão ferramenta + Jev e é incerto em b-roll de estoque (concordância manual 76% em 34 planos).',f'O tema lido na legenda concorda com o tema lido na transcrição em {round(100*conc["acerto"])}% dos casos ({conc["n"]} vídeos comparados): a divisão entre assunto de bolso e demais é confiável, a classe exata menos.'])
    out=sem_nan(out)
    (ROOT/'dados/padroes.json').write_text(json.dumps(out,ensure_ascii=False,indent=1,allow_nan=False))
    print('vídeos',len(data),'hits',len(H),'comuns',len(R),'testes',len(tests))
    for t in tests[:25]:print(f"{t['rotulo'][:52]:54s} efeito={t['efeito']:+.2f} IC=[{t['ic'][0]},{t['ic'][1]}] q={t['q']:.3g} perfis={t['consistentes']}/{t['n_perfis']}")
    for k in ('topic','hook_type','combinacoes'):
        for r in out['taxas'][k]:print(k,{a:(round(b,3) if isinstance(b,float) else b) for a,b in r.items() if a!='perfis'})
    for p,v in out['volume'].items():print(p,{k:(v[k] if not isinstance(v[k],dict) else {a:round(b,3) if isinstance(b,float) else b for a,b in v[k].items()}) for k in v})
    print('catálogo por tema (legenda):');[print('  ',r['nivel'],{k:v for k,v in r.items() if k not in ('nivel','perfis')}) for r in out['taxas_catalogo']['tema']]
    for p,rs in out['taxas_catalogo']['perfil'].items():print('  ',p,[(r['nivel'],r['n'],r['hits'],round(r['mediana']) if r['mediana'] is not None else None) for r in rs])
    print('regime:');[print('  ',p,[(x['periodo'],x['n'],x['hits'],round(x['mediana']) if x['mediana'] is not None else None) for x in rs]) for p,rs in out['regime'].items()]
    print('garantia:');[print('  ',g) for g in out['garantia']]
    print('concordância tema legenda×transcrição',out['concordancia_tema']);print('dentro do tema de bolso:',out['bolso']['n_hits'],'hits ×',out['bolso']['n_regular'],'comuns')
    for t in out['bolso']['testes'][:15]:print(f"  {t['rotulo'][:50]:52s} efeito={t['efeito']:+.2f} IC=[{t['ic'][0]},{t['ic'][1]}] q={t['q']:.3g}")
    if out['bolso']['regras']:print(out['bolso']['regras']['arvore']);print(out['bolso']['regras']['regras'])
    print('concentração',out['concentracao']);print(out['regras']['arvore']);print(out['regras']['regras'])
    E=out['escore'];print('escore por quantidade:',[(r['quantidade'],r['hits'],r['n'],r['taxa']) for r in E['por_quantidade']])
    print('  antes: molde 5+ ',E['antes_molde'],'| fora',E['antes_fora']);print('  janela: molde 5+ ',E['janela_molde'],'| fora',E['janela_fora'])
    for p,rs in E['por_perfil'].items():print('  ',p,[(r['quantidade'],r['hits'],r['n']) for r in rs])
if __name__=='__main__':main()
