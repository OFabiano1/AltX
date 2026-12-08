# isso aq e o evento de natal 2026: countdown todo dia 00:00 (chat + status
# da call) e presentes por mensagem. depois do dia 25 ele se cala sozinho,
# so a troca de presentes na loja continua.

import asyncio
import datetime
import logging
import random

import discord
from discord import app_commands
from discord.ext import commands, tasks

import data
import visual

log = logging.getLogger("alt.natal")

TEXT_CHANNEL_ID = data.env_int("NATAL_TEXT_CHANNEL_ID", 1058335767274995752)
VOICE_CHANNEL_ID = data.env_int("NATAL_VOICE_CHANNEL_ID", 1310398751575113758)

# utc-3 fixo, igual o resto do bot.
TZ = datetime.timezone(datetime.timedelta(hours=-3))
MEIA_NOITE = datetime.time(hour=0, minute=0, tzinfo=TZ)
NATAL = datetime.date(2026, 12, 25)

# presente por msg (min, max) + cooldown igual o do xp.
PRESENTE_MIN = 1
PRESENTE_MAX = 3
PRESENTE_COOLDOWN = 60  # segundos

# halloween2026 continua aqui: quem ganhou volta a ver no >saldo.
CONQUISTAS = {
    "halloween2026": ("🎃", "Halloween 2026"),
    "natal2026": ("🎄", "Natal 2026"),
}


def linha_conquista(pares: list[tuple[str, str]]) -> list[str]:
    """[('natal2026', '25/12/2026')] -> ['🎄 **Natal 2026** — 25/12/2026']."""
    linhas = []
    for cid, quando in pares:
        icone, nome = CONQUISTAS.get(cid, ("🏅", cid))
        linhas.append(f"{icone} **{nome}**" + (f" — {quando}" if quando else ""))
    return linhas


def hoje() -> datetime.date:
    return datetime.datetime.now(TZ).date()


def texto_status(dias: int) -> str:
    if dias == 0:
        return "🎄💚 feliz natal! é hoje!"
    if dias == 1:
        return "🎄 é amanhã! falta 1 dia pro natal"
    return f"🎄 faltam {dias} dias pro natal"


def texto_mensagem(dias: int) -> str:
    if dias < 0:
        return f"🎄 {visual.AXOLOTL} o natal de 2026 já passou. até o próximo! 💚"
    if dias == 0:
        return (
            f"🎄 {visual.AXOLOTL} É HOJE! feliz natal, galera! 💚\n"
            "o `>daily` de hoje vem com presente de natal e conquista."
        )
    falta = (
        "é amanhã! falta **1 dia** pro natal!"
        if dias == 1
        else f"faltam **{dias} dias** pro natal!"
    )
    return (
        f"🎄 {visual.AXOLOTL} {falta} 💚\n"
        "conversa no chat pra ganhar presentes 🎁 (`>presentes`) e troca na `>loja`."
    )


class Natal(commands.Cog, name="Natal"):
    """countdown do natal + presentes por mensagem."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.cooldown: dict[int, float] = {}

    @commands.Cog.listener()
    async def on_ready(self):
        if not self.countdown.is_running():
            self.countdown.start()
            log.info("natal: loop diario 00:00 iniciado")

    def cog_unload(self):
        self.countdown.cancel()

    async def _enviar_mensagem(self, dias: int) -> None:
        try:
            canal = self.bot.get_channel(TEXT_CHANNEL_ID)
            if canal is None:
                canal = await self.bot.fetch_channel(TEXT_CHANNEL_ID)
            embed = discord.Embed(
                title="🎄 É HOJE! feliz natal" if dias == 0 else "🎄 countdown pro natal",
                description=texto_mensagem(dias),
                color=visual.SUCCESS if dias == 0 else visual.PRIMARY,
            )
            embed.set_footer(text=visual.FOOTER)
            await canal.send(embed=embed)
        except Exception:
            log.exception("natal: falha ao enviar mensagem")

    async def _atualizar_status(self, status: str | None) -> bool:
        """status da call (nao e o nome do canal). None limpa."""
        try:
            await self.bot.http.edit_voice_channel_status(status, channel_id=VOICE_CHANNEL_ID)
            return True
        except Exception:
            log.exception("natal: falha ao atualizar status da call")
            return False

    @tasks.loop(time=MEIA_NOITE)
    async def countdown(self):
        dias = (NATAL - hoje()).days
        if dias >= 0:
            await self._enviar_mensagem(dias)
            await self._atualizar_status(texto_status(dias))
        elif dias == -1:
            await self._atualizar_status(None)

    @countdown.before_loop
    async def before_countdown(self):
        await self.bot.wait_until_ready()

    # ─── >natal / /natal ───
    async def _natal(self) -> tuple[str, bool]:
        """(mensagem, status_falhou)."""
        dias = (NATAL - hoje()).days
        falhou = dias >= 0 and not await self._atualizar_status(texto_status(dias))
        return texto_mensagem(dias), falhou

    AVISO_STATUS = (
        "aviso: o status da call não atualizou — confere se eu tenho a permissão "
        "**Voice Channel Status** na call."
    )

    @commands.command(name="natal")
    async def natal(self, ctx: commands.Context):
        """quantos dias faltam pro natal."""
        texto, falhou = await self._natal()
        await ctx.send(texto)
        if falhou:
            await ctx.send(self.AVISO_STATUS)

    @app_commands.command(name="natal", description="quantos dias faltam pro natal.")
    async def natal_slash(self, interaction: discord.Interaction):
        # defer: o http do status pode passar dos 3s do slash.
        await interaction.response.defer()
        texto, falhou = await self._natal()
        await interaction.followup.send(texto)
        if falhou:
            await interaction.followup.send(self.AVISO_STATUS, ephemeral=True)

    # ─── presentes por msg ───
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild or hoje() > NATAL:
            return
        agora = discord.utils.utcnow().timestamp()
        if agora - self.cooldown.get(message.author.id, 0) < PRESENTE_COOLDOWN:
            return
        self.cooldown[message.author.id] = agora
        await asyncio.to_thread(
            data.ganhar_presentes, message.author.id, random.randint(PRESENTE_MIN, PRESENTE_MAX)
        )

    # ─── >presentes / /presentes ───
    async def _embed_presentes(self, membro, guild) -> discord.Embed:
        total, ranking = await asyncio.gather(
            asyncio.to_thread(data.buscar_presentes, membro.id),
            asyncio.to_thread(data.top_presentes, 5),
        )
        embed = discord.Embed(
            title=f"🎁 {membro.display_name} tem {total} presentes!",
            color=visual.PRIMARY,
        )
        linhas = []
        for i, (user_id, qtd) in enumerate(ranking, start=1):
            m = guild.get_member(user_id) if guild else None
            nome = m.display_name if m else f"usuário {user_id}"
            linhas.append(f"**{i}.** {nome} — **{qtd}** 🎁")
        if linhas:
            embed.add_field(name="top 5", value="\n".join(linhas), inline=False)
        embed.set_footer(text=visual.FOOTER)
        return embed

    @commands.command(name="presentes")
    async def presentes(self, ctx: commands.Context, membro: discord.Member = None):
        """seus presentes de natal + top 5."""
        await ctx.send(embed=await self._embed_presentes(membro or ctx.author, ctx.guild))

    @app_commands.command(name="presentes", description="seus presentes de natal + top 5.")
    @app_commands.describe(membro="ver os presentes de outro membro (opcional)")
    async def presentes_slash(
        self, interaction: discord.Interaction, membro: discord.Member | None = None
    ):
        embed = await self._embed_presentes(membro or interaction.user, interaction.guild)
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Natal(bot))
