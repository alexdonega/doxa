"""Cliente Jev (TypeSafe): chave do .env, modelo fixado e contabilidade de uso gravada em dados/jev_uso.json."""
from pathlib import Path
import json,os,threading,time
ROOT=Path(__file__).resolve().parents[1]
MODEL='jev-1.16.0'
IMAGES={'TypeSafe-Danger-Zone-Images':'true'}
USO=ROOT/'dados/jev_uso.json'
_lock=threading.Lock();_uso={'modelo':MODEL,'requisicoes':0,'imagens':0,'input_tokens':0,'output_tokens':0,'erros':0,'segundos':0.0}
# O total é acumulado entre execuções (cada script começa um processo novo).
if USO.is_file():
    try:
        for k,v in json.loads(USO.read_text()).items():
            if k in _uso and isinstance(v,(int,float)):_uso[k]+=v
    except (OSError,ValueError):pass
def load_env():
    for line in (ROOT/'.env').read_text().splitlines():
        if '=' in line and not line.startswith('#'):
            k,v=line.split('=',1);os.environ.setdefault(k.strip(),v.strip())
def _client():
    global _c
    try:return _c
    except NameError:
        from typesafe_sdk import TypeSafeClient
        load_env();_c=TypeSafeClient();return _c
def flush():
    with _lock:
        # Preço promocional do Jev 1.16 até 31/12/2026 (US$ 0,021 por milhão de tokens de entrada); saída é grátis.
        data=dict(_uso,custo_usd=round(_uso['input_tokens']/1e6*0.021,4))
        tmp=USO.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=1));tmp.replace(USO)
def prep(src,tmp):
    """Normaliza uma imagem para os limites da API (280–1568 px por lado): redimensiona e, se a proporção for extrema, preenche com borda neutra."""
    from PIL import Image
    im=Image.open(src).convert('RGB');w,h=im.size;s=min(1.0,1568/max(w,h))
    if max(w,h)*s<280:s=280/max(w,h)
    if s!=1.0:im=im.resize((max(1,round(w*s)),max(1,round(h*s))),Image.LANCZOS)
    w,h=im.size
    if min(w,h)<280:
        canvas=Image.new('RGB',(max(w,280),max(h,280)),(128,128,128));canvas.paste(im,((canvas.width-w)//2,(canvas.height-h)//2));im=canvas
    dst=Path(tmp)/(Path(src).parent.name+'_'+Path(src).name);im.save(dst,'JPEG',quality=90);return dst
def ask(state,questions,images=False,max_tries=4):
    """Faz uma pergunta tipada; devolve {id: dict} e soma o uso. Erros depois de max_tries viram exceção."""
    from typesafe_sdk import Choice,Noul,Score
    c=_client();t=time.time();last=None
    for i in range(max_tries):
        try:
            r=c.system_one(state=state,questions=questions,model=MODEL,extra_headers=IMAGES if images else None)
            out={k:(a.model_dump() if hasattr(a,'model_dump') else a) for k,a in r.answers.items()}
            with _lock:
                _uso['requisicoes']+=1;_uso['input_tokens']+=r.usage.input_tokens;_uso['output_tokens']+=r.usage.output_tokens
                if images:_uso['imagens']+=sum(1 for v in (state.values() if isinstance(state,dict) else [state]) if type(v).__name__=='Image')
                _uso['segundos']+=round(time.time()-t,2)
            return out
        except Exception as e:
            last=e;time.sleep(min(8,0.6*2**i))
    with _lock:_uso['erros']+=1
    flush();raise last
def usage():
    return dict(_uso,custo_usd=round(_uso['input_tokens']/1e6*0.021,4))
