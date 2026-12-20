# isso aq e o hub do servidor: comunidade, discord, site e projetos.
# so dado real: o do discord vem do guild, o resto e fato do dono.
# axolotl smp entra como projeto, ip so quando existir (sem numero inventado).

import asyncio
import datetime
import io
import logging

import discord
from discord import app_commands
from discord.ext import commands

import data
import player_card
import visual

log = logging.getLogger("alt.server")

# site da comunidade: o mesmo do AxolotlBR/src/data/site.ts.
# (o dominio que tava aqui antes nem resolvia.)
SITE_URL = "https://axolotl-br.shardweb.app"

# projetos do ecossistema. ip do smp so entra aqui quando existir.
PROJETOS = (
    ("Axolotl SMP", "servidor de minecraft da comunidade — em construção, o ip sai aqui no discord"),
    ("ALT", "o bot do discord — `>ajuda` pra ver tudo"),
)


def _desde_2020(guild: discord.Guild | None) -> str:
    # idade real do servidor no discord, ou o marco da marca.
    if guild is not None and guild.created_at is not None:
        criacao = guild.created_at
        anos = max(0, datetime.datetime.now(datetime.timezone.utc).year - criacao.year)
        return f"no discord desde {criacao.year} ({anos} anos)"
    return "desde 2020"


def _embed_hub(guild: discord.Guild | None) -> discord.Embed:
    embed = discord.Embed(
        title=f"{visual.AXOLOTL} Axolotl BR",
        description="sua comunidade na internet desde 2020, de player pra player.",
        color=visual.PRIMARY,
    )
    embed.add_field(
        name="comunidade",
        value=f"jogar, criar e conectar. {_desde_2020(guild)}.",
        inline=False,
    )
    if guild is not None:
        humanos = sum(1 for m in guild.members if not m.bot)
        bots = sum(1 for m in guild.members if m.bot)
        embed.add_field(
            name="discord",
            value=(
                f"**{guild.name}** — {len(guild.members)} membros "
                f"({humanos} players, {bots} bots) · "
                f"{len(guild.text_channels)} chats · {len(guild.voice_channels)} calls"
            ),
            inline=False,
        )
    embed.add_field(name="site", value=SITE_URL, inline=False)
    embed.add_field(
        name="projetos",
        value="\n".join(f"**{nome}** — {desc}" for nome, desc in PROJETOS),
        inline=False,
    )
    embed.set_footer(text=visual.FOOTER)
    return embed


class Servidor(commands.Cog, name="Servidor"):
    """hub do servidor + player completo."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # ─── >server ───
    @commands.command(name="server")
    async def server(self, ctx: commands.Context):
        """o hub do servidor."""
        await ctx.send(embed=_embed_hub(ctx.guild))

    # ─── /server ───
    @app_commands.command(name="server", description="o hub do servidor.")
    async def server_slash(self, interaction: discord.Interaction):
        """versão slash do >server."""
        await interaction.response.send_message(embed=_embed_hub(interaction.guild))

    # ─── >player ───
    @commands.command(name="player", aliases=["perfil"])
    async def player(self, ctx: commands.Context, membro: discord.Member = None):
        """veja o player: xp, economia e card."""
        embed, arquivo = await _montar_perfil(membro or ctx.author)
        await ctx.send(embed=embed, file=arquivo)

    # ─── /player ───
    @app_commands.command(name="player", description="veja o player: xp, economia e card.")
    @app_commands.describe(membro="ver o player de outro membro (opcional)")
    async def player_slash(
        self, interaction: discord.Interaction, membro: discord.Member | None = None
    ):
        """versão slash do >player."""
        await interaction.response.defer()
        embed, arquivo = await _montar_perfil(
            membro or interaction.user  # type: ignore[arg-type]
        )
        await interaction.followup.send(embed=embed, file=arquivo)

# utc-3 fixo, mesmo do resto do bot.
TZ = datetime.timezone(datetime.timedelta(hours=-3))


async def _avatar_png(membro: discord.abc.User) -> bytes | None:
    """avatar em png 256. sem rede, o card sai so com o aro."""
    try:
        return await membro.display_avatar.replace(size=256, format="png").read()
    except Exception:
        log.warning("player: avatar nao baixou", exc_info=True)
        return None


async def _montar_perfil(membro: discord.Member) -> tuple[discord.Embed, discord.File | None]:
    """player: o card mostra nivel, xp e numeros; o embed so o que o card nao tem."""
    from cogs.economia import AXOLOTLS

    hoje = datetime.datetime.now(TZ).date().isoformat()
    # tudo numa conexao so: abre rapidin.
    snap = await asyncio.to_thread(data.snapshot, membro.id, hoje)
    xp, nivel = snap["xp"], snap["nivel"]
    dima, amet, aura = snap["dima"], snap["amet"], snap["aura"]
    xp_prox = data.xp_para_proximo(nivel)

    linhas = [
        "daily **já resgatado**" if snap["daily"] == hoje else "daily **disponível** · `>daily`"
    ]
    nomes_buff = {"xp2": "2x xp", "dima2": "2x dima"}
    buffs = [
        f"**{nomes_buff.get(t, t)}** {s // 60}min" if s >= 60 else f"**{nomes_buff.get(t, t)}** {s}s"
        for t, s in snap["buffs"].items()
        if s > 0
    ]
    if buffs:
        linhas.append("buff ativo: " + " · ".join(buffs))
    extras = []
    if snap["presentes"]:
        extras.append(f"**{snap['presentes']}** presentes")
    if aura:
        extras.append(f"aura **{aura}**")
    if extras:
        linhas.append(" · ".join(extras))

    # servidor: so faz sentido dentro do servidor.
    if isinstance(membro, discord.Member) and membro.joined_at is not None:
        linha = f"no servidor desde **{membro.joined_at.strftime('%d/%m/%Y')}**"
        cargos = [c for c in membro.roles if not c.is_default()]
        if cargos:
            linha += f" · {max(cargos, key=lambda c: c.position).mention}"
        linhas.append(linha)

    embed = discord.Embed(
        title=f"player {membro.display_name}",
        description="\n".join(linhas),
        color=visual.PRIMARY,
    )

    # card com imagem. se falhar, o texto segue sozinho com o basico.
    arquivo = None
    try:
        png = await asyncio.wait_for(
            asyncio.to_thread(
                player_card.render_player,
                nivel,
                snap["pos"],
                xp,
                xp_prox,
                dima,
                amet,
                snap["streak"],
                len(snap["feitas"]),
                len(snap["colecao"]),
                len(AXOLOTLS),
                membro.display_name,
                await _avatar_png(membro),
            ),
            timeout=15,
        )
        arquivo = discord.File(io.BytesIO(png), filename="player.png")
        embed.set_image(url="attachment://player.png")
    except Exception:
        log.exception("player: card falhou, vai so texto")
        embed.insert_field_at(
            0,
            name="nível",
            value=f"**{nivel}** · `{xp}/{xp_prox}` xp · {visual.DIAMANTE} {dima} · {visual.AMETHYST} {amet}",
            inline=False,
        )
        embed.set_thumbnail(url=membro.display_avatar.url)

    embed.set_footer(text=visual.FOOTER)
    return embed, arquivo


async def setup(bot: commands.Bot):
    await bot.add_cog(Servidor(bot))
