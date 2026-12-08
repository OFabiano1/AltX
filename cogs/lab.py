# isso aq liga o alt ao axolotl lab (o painel da equipe).
# manda: batida de vida (heartbeat), total de membros, cada entrada e saida
# (so a contagem, ninguem e identificado), moderacao (ban, unban, kick,
# castigo) e os erros do proprio bot. tudo opcional: sem env a cog carrega
# e fica quieta, e lab fora do ar nunca derruba o bot.
#
# env: LAB_URL (https://lab-axolotl-br.shardweb.app), LAB_INGEST_TOKEN (o
# mesmo segredo do lab) e LAB_HEARTBEAT_URL (o link que o lab gera em
# infrastructure). moderacao precisa da permissao "ver registro de auditoria".

import asyncio
import logging
import math
import os
import time

import aiohttp
import discord
from discord.ext import commands, tasks

log = logging.getLogger("alt.lab")

LAB_URL = os.getenv("LAB_URL", "").rstrip("/")
LAB_TOKEN = os.getenv("LAB_INGEST_TOKEN", "")
HEARTBEAT = os.getenv("LAB_HEARTBEAT_URL", "")
GUILD_ID = os.getenv("GUILD_ID", "")

# ─── moderacao: registro de auditoria -> evento do lab ───

ACOES = {
    discord.AuditLogAction.ban: "ban",
    discord.AuditLogAction.unban: "unban",
    discord.AuditLogAction.kick: "kick",
}


def nome(quem) -> str:
    # usuario fora do cache chega so com id: mostra o id em vez de "<Object>".
    return getattr(quem, "global_name", None) or getattr(quem, "name", None) or f"id {getattr(quem, 'id', '?')}"


def evento_moderacao(entry) -> dict | None:
    acao = ACOES.get(entry.action)
    # castigo (timeout) chega como member_update com timed_out_until novo
    if acao is None and entry.action == discord.AuditLogAction.member_update:
        if getattr(entry.after, "timed_out_until", None):
            acao = "timeout"
    if acao is None:
        return None
    return {
        "type": "mod",
        "action": acao,
        "target": nome(entry.target)[:100],
        "moderator": nome(entry.user)[:100] if entry.user else None,
        "reason": (entry.reason or "")[:300],
    }


# ─── erro do bot -> aviso no lab ───


class AvisoLab(logging.Handler):
    # erro (ERROR pra cima) vira aviso: so a primeira linha, sem traceback,
    # a mesma mensagem no maximo 1x a cada 10 min. erro da propria ponte
    # nao volta pro lab (senao vira loop).

    def __init__(self, mandar, loop: asyncio.AbstractEventLoop):
        super().__init__(logging.ERROR)
        self.mandar, self.loop, self.vistos = mandar, loop, {}

    def emit(self, record: logging.LogRecord) -> None:
        if record.name.startswith("alt.lab"):
            return
        texto = f"{record.name}: {record.getMessage()}".splitlines()[0][:300]
        agora = time.monotonic()
        if agora - self.vistos.get(texto, -1e9) < 600:
            return
        if len(self.vistos) > 200:
            self.vistos.clear()
        self.vistos[texto] = agora
        try:
            self.loop.call_soon_threadsafe(self.mandar, {"type": "alert", "level": "error", "text": texto})
        except RuntimeError:
            pass  # loop fechado: o bot ta desligando


# ─── cog ───


class Lab(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.fila: asyncio.Queue = asyncio.Queue(maxsize=100)
        self.sessao: aiohttp.ClientSession | None = None
        self.aviso: AvisoLab | None = None
        self.envio: asyncio.Task | None = None

    async def cog_load(self):
        if not ((LAB_URL and LAB_TOKEN) or HEARTBEAT):
            log.info("lab: sem LAB_URL/LAB_INGEST_TOKEN/LAB_HEARTBEAT_URL, ponte desligada")
            return
        self.sessao = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10))
        if LAB_URL and LAB_TOKEN:
            self.envio = asyncio.create_task(self.consumidor())
            self.aviso = AvisoLab(self.mandar, asyncio.get_running_loop())
            logging.getLogger().addHandler(self.aviso)
            self.contagem.start()
        if HEARTBEAT:
            self.pulso.start()
        log.info("lab: ponte ligada (%s%s)", "eventos" if self.envio else "", " + heartbeat" if HEARTBEAT else "")

    async def cog_unload(self):
        for loop in (self.contagem, self.pulso):
            if loop.is_running():
                loop.cancel()
        if self.aviso:
            logging.getLogger().removeHandler(self.aviso)
        if self.envio:
            self.envio.cancel()
        if self.sessao:
            await self.sessao.close()

    # ─── fila de envio ───

    def mandar(self, evento: dict) -> None:
        if self.envio is None:
            return
        try:
            self.fila.put_nowait(evento)
        except asyncio.QueueFull:
            log.warning("lab: fila cheia, %s descartado", evento.get("type"))

    async def consumidor(self):
        while True:
            evento = await self.fila.get()
            try:
                async with self.sessao.post(
                    f"{LAB_URL}/hooks/community", json=evento, headers={"Authorization": f"Bearer {LAB_TOKEN}"}
                ) as r:
                    if r.status >= 400:
                        log.warning("lab: recusou %s (http %d)", evento.get("type"), r.status)
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                log.warning("lab: sem conexao (%s)", type(e).__name__)
            except Exception as e:  # noqa: BLE001 - a ponte nunca derruba o bot
                log.warning("lab: falha inesperada (%s)", type(e).__name__)

    # ─── servidor da comunidade ───

    def principal(self) -> discord.Guild | None:
        # o GUILD_ID se o bot estiver nele, senao o primeiro (o bot hoje so ta num).
        if GUILD_ID.strip().isdigit():
            g = self.bot.get_guild(int(GUILD_ID))
            if g is not None:
                return g
        return self.bot.guilds[0] if self.bot.guilds else None

    def e_principal(self, guild: discord.Guild | None) -> bool:
        return guild is not None and guild == self.principal()

    # ─── loops ───

    @tasks.loop(minutes=1)
    async def pulso(self):
        # so bate com o discord conectado: bot vivo mas fora do discord conta como queda.
        if not math.isfinite(self.bot.latency):
            return
        try:
            async with self.sessao.post(HEARTBEAT):
                pass
        except (aiohttp.ClientError, asyncio.TimeoutError):
            pass  # lab fora do ar nao derruba o bot; o proximo minuto tenta de novo

    @tasks.loop(minutes=30)
    async def contagem(self):
        g = self.principal()
        if g is not None and g.member_count is not None:
            self.mandar({"type": "stats", "members": g.member_count})

    @pulso.before_loop
    @contagem.before_loop
    async def antes(self):
        await self.bot.wait_until_ready()

    # ─── eventos do discord ───

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if self.e_principal(member.guild):
            self.mandar({"type": "join", "members": member.guild.member_count})

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if self.e_principal(member.guild):
            self.mandar({"type": "leave", "members": member.guild.member_count})

    @commands.Cog.listener()
    async def on_audit_log_entry_create(self, entry: discord.AuditLogEntry):
        if self.e_principal(entry.guild):
            evento = evento_moderacao(entry)
            if evento:
                self.mandar(evento)


async def setup(bot: commands.Bot):
    await bot.add_cog(Lab(bot))
