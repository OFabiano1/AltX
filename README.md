<p align="center">
  <img src=".github/readme/banner.png" alt="alt — o bot oficial da axolotl br" width="100%">
</p>

o bot oficial da **axolotl br**, a comunidade de player pra player. todo comando `>` tem
um gêmeo `/` com o mesmo nome (aliases só no `>`). `>ajuda` mostra tudo por categoria.

## comandos

| sistema | comandos |
|---|---|
| geral | `>ajuda` `>axolotl` `>ping` · responde `w` · oi do dia (1 por pessoa) |
| servidor | `>server` (hub da comunidade) · `>player` (`>perfil` vale) · `>quests` (diárias e streak) |
| níveis | `>xp` · `>ranking` |
| economia | `>saldo` · `>daily` (100 diamantes + 2 ametista, vira à meia-noite; em 25/12/2026 vem +50, +1, 20 presentes e conquista) · `>pay` · `>topdima` |
| loja | `>loja` · `>buy` · `>equipar` (`>aura` vale) · `>auras` · `>roll` (5 ametista) · `>box` (150 diamantes) · `>caixarara` (15 ametista) · `>colecao` |
| natal | `>natal` (quantos dias faltam) · `>presentes` (saldo + top 5) · troca na `>loja`: 20🎁 = 1 ametista, 30🎁 = 50 diamantes, 300🎁 = axolotl noel, 500🎁 = axolotl rena |
| axolotl bet | `>bet` (hub) · `>slots` · `>caraoucoroa` · `>mines` — aposta de 1 a 1000 em diamante ou ametista |
| jogos | `>ptp` (sem nada abre o hub) · `>placar` · `>rankingptp` |
| deadlock | `>deadlock` · `>vincular` · `>desvincular` · `>stats` (`1d` ou `7d`) · `>rank` |
| minecraft | `>minecraft <nick>` (perfil) · `>skin <nick>` (skin inteira pra baixar) |
| osu! | `>osu` (`>osu mania`, `taiko`, `catch`) |
| mudae | aviso sozinho quando os rolls voltam · `>mudae <min>` · `>mudae_stop` |
| voz | `>call` · `>sair` · `>oi` (toca o oi de quem entra na call) |
| tickets | painel com denúncia, bug e outra · `>fecharticket` · `>addticket` |

admin: `>setxp` `>dar` `>halvdima` `>resetuser` `>backup` `>setupticket` `>setuphub` (painel do canal de início: regras, smp, ip e links) `>github` `>restart`.

sozinho, sem comando: digest das diárias às 00:00, backup do banco às 04:00 (guarda 7),
commit da branch principal dos repos no chat e status rotativo, com deadlock sempre na roda.
até 25/12/2026: countdown de natal às 00:00 (chat + status da call) e 1 a 3 presentes por mensagem (1x por minuto).

## updates do dia

todo dia às 20:00 o alt posta no chat de updates o que entrou nas últimas 24h nos repos
públicos do `OFabiano1` e da `Axolotl-BR`. só entra versão (`1.2.3 - o que mudou`) e
`feat:`, até 3 por projeto; commit que fala de senha, token ou segurança fica de fora. dia
sem novidade, não posta.

pra escrever à mão: cria `updates/AAAA-MM-DD-assunto.md` (até 2000 caracteres) e sobe pra
`main`. às 20:00 ele sai no lugar do resumo automático. só o cargo `@updates` é marcado.

## rodar

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # preenche o TOKEN no mínimo
python main.py
```

no developer portal, liga os intents `members` e `message_content`. o resto das variáveis
tá explicado no `.env.example`. testes: `python -m pytest`.

## deploy

a shardcloud puxa da `main` sozinha a cada push. o banco mora em `/app/data/alt.db` e
não vai pro git. a versão do bot fica em `VERSAO` no `main.py` e aparece no log de boot.

---

parte do ecossistema **axolotl br**. © 2020 – 2026.
