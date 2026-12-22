#!/usr/bin/env python3
"""Tema de cada Reel do catálogo lido pelo Jev na legenda publicada, inclusive nos vídeos sem MP4: dá o denominador completo para a taxa de hit por tema (só os hits antigos foram baixados)."""
from pathlib import Path
import argparse,concurrent.futures,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import jev
from typesafe_sdk import Choice
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'dados/jev_temas_legenda.json';WORKERS=6
# Mesmo vocabulário da pergunta `topic` de jev_revisar.py, para as duas leituras serem comparáveis.
TOPICS={"consumer_rights":"Consumer rights, bills, warranty, refunds, utilities, flights, insurance","money":"Money, investments, wealth, business opportunity","real_estate":"Property, renting, buying or selling real estate","saas_tech":"Software, AI, IT, productivity for companies","personal":"Personal life, family, travel, lifestyle","news_opinion":"Opinion or commentary on news, economy or society","promo":"Promoting the creator's own product or service","other":"Something else"}
Q=Choice(instructions="What is the `caption` about?",criteria=TOPICS)
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--force',action='store_true');a=ap.parse_args()
    rows=json.loads((ROOT/'dados/catalogo.json').read_text())
    done={} if a.force or not OUT.is_file() else (json.loads(OUT.read_text()).get('temas') or {})
    todo=[r for r in rows if r['code'] not in done]
    def ask(r):
        cap=(r.get('caption') or '').strip()[:600]
        if not cap:return r['code'],{'sem_legenda':True}
        try:return r['code'],jev.ask({'caption':cap},{'topic':Q})['topic']
        except Exception as e:return r['code'],{'erro':type(e).__name__}
    with concurrent.futures.ThreadPoolExecutor(WORKERS) as ex:
        for code,res in ex.map(ask,todo):done[code]=res
    jev.flush();OUT.write_text(json.dumps({'modelo':jev.MODEL,'fonte':'legenda publicada (até 600 caracteres), sem transcrição','temas':done},ensure_ascii=False,indent=1))
    print('temas',len(done),'novos',len(todo),'erros',sum(1 for v in done.values() if v.get('erro')),'sem legenda',sum(1 for v in done.values() if v.get('sem_legenda')));print(jev.usage())
if __name__=='__main__':main()
