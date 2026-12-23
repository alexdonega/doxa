# DOXA — Engenharia reversa de conteúdo e distribuição
- `report/index.html`: painel navegável, offline. Abra no browser local.
- `PLANO-EXECUCAO.md`: escopo, plano e critérios.
- `transcricao-doxa`: transcrição original da reunião.
- `perfis-instagram-doxa`: lista original de perfis.
- `dados/grades-reels.txt`: grade observada no Instagram em 18/12/2026, preservando contagem exibida.
- `dados/metadados/<perfil>/<code>.json`: metadados públicos por URL e verificação de arquivo.
- `dados/catalogo.json` e `dados/catalogo.csv`: inventário combinado e status.
- `videos/<perfil>/<code>.mp4`: vídeos efetivamente baixados (janela recente e referências históricas de 100 mil+).
- `transcricoes/<perfil>/<code>.{txt,srt,json}`: transcrição automática local, segmentada.
- `dados/casos-analisados.json`: classificação qualitativa com evidência.
- `evidencias/`: páginas públicas, documentação REA, saídas técnicas.
- `scripts/`: coleta, transcrição e geração reproduzível do relatório.
- `rea/<perfil>/<code>/`: decomposição de cada vídeo pelo rea-video (`breakdown.json`, `report.html`, `storyboard.jpg`, `shots/`) e a revisão do Jev (`jev_review.json`, `jev_gancho.json`).
- `dados/rea/<code>.json`: features destiladas por vídeo e a linha de planos com miniaturas em `report/shots/`.
- `dados/padroes.json`: testes hits × comuns, taxa por tema, linha do tempo por perfil, regimes de volume e matemática da garantia.
- `dados/jev_*`: rótulos manuais, calibração, conferência visual e tema lido na legenda.
- `.env`: chave do TypeSafe (`TYPESAFE_API_KEY`), permission 600; nunca entra em `report/`, `scripts/`, `dados/` nem neste arquivo.
 
A janela é 20/09 a 18/12/2026 inclusiva. Contagens da grade são aproximadas quando o Instagram arredonda. O vínculo DOXA/vídeo, a origem orgânica e a retenção não são dedutíveis das views públicas. Não usar afirmações comerciais ou jurídicas dos vídeos sem checagem. O relatório é estudo de estratégia, não reprodução do software nem promessa de performance.

## Resultado da execução — 18/12/2026
- 318 URLs inventariadas: 229 Reels recentes, 88 históricos e um indeterminado.
- 246 MP4 verificados: os 229 recentes identificados e 17 referências históricas selecionadas (100 mil+ views).
- 203 arquivos com fala transcrita, 42 sem fala detectada pelo modelo e um sem trilha de áudio. Estado por vídeo preservado em JSON.
- 20 casos decompostos, com miniaturas e acesso direto ao original local.
- Validação: `dados/validacao.json` — nenhuma referência local ausente; teste estático e de funções JS em DOM simulado. Não foi possível verificar visualmente em browser real neste ambiente.

## Reexecutar
Para gerar a partir dos dados já preservados: `python3 scripts/gerar_relatorio.py`. Para validar: `python3 scripts/validar_relatorio.py` (BeautifulSoup e Node). Coleta e transcrição utilizam o ambiente virtual `.venv` (Python 3.12, com `yt-dlp`, `av`, `faster-whisper`, `rea-video`, `typesafe-sdk` e o `ffmpeg` estático do próprio pacote), FFmpeg e o modelo local Faster Whisper small. Dê preferência à URL canônica do perfil se a URL genérica de Reel não retornar mídia.

## Fase 2 — Decomposição visual e padrão dos hits (22/12/2026)
- **rea-video** (JuneYaooo/rea-video, commit `80deb2b`) abriu cada MP4 plano a plano: cortes, enquadramento, rosto, câmera, texto na tela, legenda, voz, música e batida. O **Jev 1.16** (TypeSafe) respondeu perguntas fechadas sobre a folha de cada plano, sobre os quadros de 0 a 5 s e sobre o roteiro. O `review` do rea-video é um protocolo de arquivos; o Jev preencheu as respostas e o `apply-review` fundiu os rótulos. Resultado: 316 vídeos em 2.861 planos, zero erro; 5.201 chamadas ao Jev (4.645 imagens, 14,0 milhões de tokens de entrada, US$ 0,29 no preço promocional).
- **Calibração antes do uso:** 36 planos e 14 ganchos rotulados à mão (`dados/jev_rotulos_manuais.json`). Tipo de plano 35/36, cor da legenda 35/35, texto na tela 35/35, pessoa falando 32/36; tipo de gancho 14/14, tema 14/14. A pergunta de cenário ficou em 61% e não entra em nenhuma feature. Conferência visual posterior em 9 vídeos comuns: 85 de 87 planos (`dados/jev_qa_visual.json`).
- **Controles:** a coleta original só arquivava históricos com 100 mil+, o que inflaria qualquer taxa de acerto por tema. Os outros 70 históricos foram baixados em 22/12 (`scripts/coletar_controles.py`, mesmo acesso público sem cookies) e entraram na decomposição; um está indisponível no Instagram. Acervo: 316 de 318 Reels.
- **Tema por legenda:** o Jev leu o tema de todos os 318 Reels pela legenda publicada (`scripts/jev_temas_legenda.py`), para as taxas saírem sobre o catálogo completo e não só sobre os vídeos baixados. Concorda com o tema lido na transcrição em 75% dos casos exatos e 92% na divisão bolso × demais.

### O que os dados mostram
- **Assunto é condição necessária e não suficiente.** Os 18 hits são de “assunto de bolso” (direito do consumidor, dinheiro, imóvel). No catálogo completo, esses assuntos passam de 100 mil em 16 de 129 (12%) e chegam a 1 milhão em 2; SAAS, opinião, vida pessoal e promoção: 0 hit em 157 Reels.
- **Os hits vêm em surtos e pararam.** Ago/2026 em @eu.tenho.direito (7 de 13), jan/2026 em @m.escanhoela (3 de 3). Na janela auditada (20/09–18/12): 229 Reels, 1 hit, em colaboração, nenhum orgânico.
- **1 milhão é evento de cauda.** Um Reel (9,8 mi) vale 54% de todas as views do catálogo; os três maiores, 70%.
- **Dentro do assunto de bolso, o molde separa hit de erro.** Oito traços, com limiares redondos: até 30 s; primeiro corte até 2 s; rosto com ¼ da altura do quadro; legenda amarela; legenda no meio; gancho em pergunta ou afirmação chocante; gancho que revela um direito desconhecido; legenda do post pedindo comentário. Reels de assunto de bolso com 0 a 2 traços: 0 hit em 45. Com 7 traços ou mais: 8 de 17 (47%). Vale dentro das contas: @eu.tenho.direito 0 de 9 com até 3 traços contra 10 de 27 com 4 ou mais; @m.escanhoela 3 de 3 com 7 traços contra 0 de 50.
- **O molde levanta a chance e não garante.** Metade dos Reels com 7 traços ou mais não passou de 100 mil. E depois de setembro as contas praticamente pararam de produzi-lo: na janela auditada só 6 de 54 Reels de assunto de bolso tinham 5 traços ou mais (0 hits), contra 34 de 56 antes (14 hits).
- **Não existe metodologia de produção que garanta 1 milhão por trimestre nestas contas.** Pela taxa histórica dos assuntos de bolso (1,6% dos Reels chegam a 1 milhão), 99% de chance de ao menos um Reel de 1 milhão pediria 295 Reels no trimestre; pela taxa da janela auditada (0 em 228), nenhum volume garante.

### Cadeia completa (na pasta do projeto, com a chave em `.env`)
```
.venv/bin/python scripts/coletar_controles.py            # só uma vez: baixa os históricos sem 100 mil+
.venv/bin/python scripts/transcrever_reels.py            # Whisper local nos vídeos novos
.venv/bin/python scripts/decompor_videos.py --workers 5 --threads 3
.venv/bin/python scripts/jev_revisar.py review           # Jev por plano + apply-review
.venv/bin/python scripts/jev_revisar.py gancho          # Jev nos quadros de 0–5 s e no roteiro
.venv/bin/python scripts/jev_temas_legenda.py            # tema de cada Reel pela legenda
.venv/bin/python scripts/jev_revisar.py calibrar         # concordância com os rótulos manuais
.venv/bin/python scripts/destilar_rea.py --force
.venv/bin/python scripts/analisar_padrao.py
.venv/bin/python scripts/gerar_relatorio.py
.venv/bin/python scripts/validar_relatorio.py
```
Todos os passos são retomáveis: pulam o que já está feito. O rea-video roda com `cwd` em `/tmp` e o `ffmpeg` estático no `PATH`.
