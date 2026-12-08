# isso aq publica no chat de updates, no maximo 1x por dia (20:00): o que entrou
# nas ultimas 24h nos repos publicos (bot, site, lab...), so o que importa.
# anuncio escrito a mao: cria `updates/AAAA-MM-DD-assunto.md` e naquele dia ele
# toma o lugar do resumo automatico.

import asyncio
import datetime
import logging
import re
from pathlib import Path

import discord
from discord.ext import commands, tasks

import data
from cogs.github import USER, _get

log = logging.getLogger("alt.updates")

CANAL_ID = data.env_int("UPDATES_CHANNEL_ID", 1211994946203164772)
CARGO_ID = data.env_int("UPDATES_ROLE_ID", 1211988890295078973)
ORG = "Axolotl-BR"
PASTA = Path(__file__).parent.parent / "updates"

TZ = datetime.timezone(datetime.timedelta(hours=-3))
HORA = datetime.time(hour=20, tzinfo=TZ)

# repo -> nome no post, na ordem em que aparecem. repo novo entra com o proprio nome.
NOMES = {
    "AltX": "ALT",
    "Axolotl-BR": "Site",
    "Axolotl-LAB": "Axolotl Lab",
    "Axolotl-SMP": "SMP",
    "comet": "Comet",
    "prism": "Prism",
    "xd": "Site do Fabi",
}
IGNORAR = {".github", USER}  # readme de perfil nao e novidade

# importante = versao nova ("1.2.3 - ...") ou feature ("feat: ...").
ENTREGA = re.compile(r"^(?:v?\d+\.\d+\.\d+[\w.-]*\s+-\s+|feat(?:\([^)]*\))?:\s*)(.+)", re.I)
# o chat e publico: detalhe de seguranca nunca vai.
SENSIVEL = re.compile(r"seguran|secur|vulnerab|exploit|senha|password|token|secret|credenc|\.env", re.I)

POR_PROJETO = 3
LIMITE = 2000


def importante(mensagem: str) -> str | None:
    """a linha que vai pro chat, ou None se o commit nao merece."""
    linha = (mensagem.splitlines() or [""])[0]
    achado = ENTREGA.match(linha)
    if not achado or SENSIVEL.search(linha):
        return None
    texto = achado.group(1).strip()
    return texto if len(texto) <= 120 else texto[:117].rstrip() + "..."


def coletar(agora: datetime.datetime) -> list[tuple[str, list[str]]]:
    """[(projeto, itens)] das ultimas 24h. http bloqueante: roda em thread."""
    desde = (agora - datetime.timedelta(hours=24)).astimezone(datetime.timezone.utc)
    desde = desde.strftime("%Y-%m-%dT%H:%M:%SZ")
    projetos = {}
    for caminho in (f"/users/{USER}/repos", f"/orgs/{ORG}/repos"):
        repos, _ = _get(caminho, {"sort": "pushed", "per_page": 30})
        for r in repos:
            # com token a api devolve repo privado tambem: esse nunca vai pro chat.
            if r["private"] or r["fork"] or r["name"] in IGNORAR or (r["pushed_at"] or "") < desde:
                continue
            try:
                commits, _ = _get(f"/repos/{r['full_name']}/commits", {"since": desde, "per_page": 50})
            except OSError as e:
                log.warning("updates: pulei %s (%s)", r["full_name"], e)
                continue
            itens = [t for c in commits if (t := importante(c["commit"]["message"]))]
            if itens:
                projetos[r["name"]] = itens
    ordem = list(NOMES)
    nomes = sorted(projetos, key=lambda n: ordem.index(n) if n in NOMES else len(ordem))
    return [(NOMES.get(n, n), projetos[n]) for n in nomes]


def montar(dia: datetime.date, projetos: list[tuple[str, list[str]]]) -> str | None:
    """o post do dia, ou None se nao teve nada."""
    if not projetos:
        return None
    topo = f"# **—**  `🗞️ » Updates do dia {dia:%d/%m}`"
    rodape = (
        f"> **– Equipe Axolotl BR**\n\n<@&{CARGO_ID}>\n\n"
        f"-# :electric_plug: Powered by Axolotl BR © 2020 - {dia.year} by Fabi Todos os direitos reservados"
    )
    blocos: list[str] = []
    for nome, itens in projetos:
        bloco = "\n".join([f"## **—** `📦 » {nome}`", *(f"* `✔️` {i}" for i in itens[:POR_PROJETO])])
        if len("\n\n".join([topo, *blocos, bloco, rodape])) <= LIMITE:
            blocos.append(bloco)
    return "\n\n".join([topo, *blocos, rodape])


def anuncio_manual(hoje: datetime.date, pasta: Path = PASTA) -> str | None:
    """o arquivo mais novo, se tiver ate 7 dias (o nome comeca com a data)."""
    arquivos = sorted(pasta.glob("????-??-??*.md"))
    if not arquivos:
        return None
    # os 7 dias garantem que o titulo ainda ta no historico e nada velho volta.
    if not 0 <= (hoje - datetime.date.fromisoformat(arquivos[-1].name[:10])).days <= 7:
        return None
    return arquivos[-1].read_text(encoding="utf-8").strip()


class Updates(commands.Cog, name="Updates"):
    """um post de novidades por dia."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        if not self.diario.is_running():
            self.diario.start()
            log.info("updates: post diario as %s", HORA.strftime("%H:%M"))

    def cog_unload(self):
        self.diario.cancel()

    @tasks.loop(time=HORA)
    async def diario(self):
        await self.publicar(datetime.datetime.now(TZ))

    @diario.before_loop
    async def antes(self):
        await self.bot.wait_until_ready()

    async def publicar(self, agora: datetime.datetime) -> None:
        try:
            canal = self.bot.get_channel(CANAL_ID) or await self.bot.fetch_channel(CANAL_ID)
            # o proprio chat e a memoria: o titulo que ja ta la nao sai de novo.
            ja_saiu = {m.content.splitlines()[0] async for m in canal.history(limit=50) if m.content}
            texto = anuncio_manual(agora.date())
            if not texto or texto.splitlines()[0] in ja_saiu:
                texto = montar(agora.date(), await asyncio.to_thread(coletar, agora))
            if not texto or texto.splitlines()[0] in ja_saiu:
                return
            # so o cargo updates pinga: mencao dentro de commit nunca dispara.
            await canal.send(
                texto,
                allowed_mentions=discord.AllowedMentions(
                    everyone=False, users=False, roles=[discord.Object(CARGO_ID)]
                ),
            )
            log.info("updates: postado: %s", texto.splitlines()[0])
        except Exception:
            log.exception("updates: falha no post diario")


async def setup(bot: commands.Bot):
    await bot.add_cog(Updates(bot))
