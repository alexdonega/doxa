# Doxa — Reels coletados e transcritos (22/09/2026 a 22/12/2026)

Coleta feita em 22/12/2026 neste ambiente (não no Mac). Grade inventariada via conector Instagram (play_count público convertido para formato pt-BR abreviado; número bruto nos metadados JSON). Vídeos baixados via yt-dlp público (até 720p, mp4), filtrados pela data de upload na janela. Transcrição local com faster-whisper small (int8, CPU, pt).

| Perfil | Grade (tokens) | Baixado | Fora da janela | Sem mídia | Erro | Pausado limite | MP4 | Transcrições (trios) | Tamanho MP4 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| carlosafsjr | 498 | 21 | 477 | 0 | 0 | 0 | 21 | 21 | 158 MB |
| uninovamotos | 685 | 52 | 633 | 0 | 0 | 0 | 52 | 52 | 405 MB |
| corealquimias | 194 | 4 | 190 | 0 | 0 | 0 | 4 | 4 | 28 MB |
| marianalimabroker | 885 | 88 | 797 | 0 | 0 | 0 | 88 | 88 | 812 MB |
| **Total** | **2262** | **165** | **2097** | **0** | **0** | **0** | **165** | **165** | **1.40 GB** |

## Estrutura
- `dados/grades-reels.txt` — grade completa por perfil (código:views pt-BR, tokens separados por |).
- `dados/metadados-<perfil>.json` — código, url, views brutas, data de upload, legenda, status.
- `dados/observacoes-browser.json` — cabeçalho dos 4 perfis.
- `videos/<perfil>/<codigo>.mp4` — vídeos da janela.
- `transcricoes/<perfil>/<codigo>.{json,txt,srt}` — transcrições.

## Observações
- 1 vídeo sem faixa de áudio nos formatos públicos: marianalimabroker/DdzG0bkBrzr (transcrição vazia registrada no trio).
- Transcrições vazias/curtas (<20 chars, provavelmente música/sem fala): carlosafsjr/De60YUfJHN5: 'aranjinha', carlosafsjr/DeB_81ZpUMf: '', carlosafsjr/DePCwyaJJeq: '', carlosafsjr/DgRNdY_pbVv: '', carlosafsjr/DgSMyhSpfw0: '', marianalimabroker/DgfuV_KSMRU: '', marianalimabroker/DhHPxI7g7YI: ''.
- Views da grade são o play_count público no momento da coleta, formatado em pt-BR (ex.: 26,9 mil); o número bruto está nos metadados.
- Reels em collab aparecem na grade do perfil e foram inventariados com o autor registrado nos metadados.
