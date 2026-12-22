# isso aq e o hub fixo do canal de inicio: um painel so, com tudo dentro.
# regras, smp e ip respondem so pra quem clicou. links abrem direto.

import asyncio
import os
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands

import data
import visual
from cogs import minecraft
from cogs.server import SITE_URL

# ─── configure aqui ou no .env ───
HUB_CHANNEL_ID = data.env_int("HUB_CHANNEL_ID", 994118850427760710)
# ips do smp separados por virgula, o env so sobrescreve.
_SMP_IP = "Axolotl.enxada.host,AxolotlSMP.enxada.host"
SMP_IP = [ip.strip() for ip in (os.getenv("SMP_IP") or _SMP_IP).split(",") if ip.strip()]
# diz se o servidor ta de pe de verdade, na hora do clique.
STATUS_API = "https://api.mcsrvstat.us/3/"

# mora no site, entao nao expira igual link do cdn do discord.
BANNER_URL = f"{SITE_URL}/og-v2.png"
SMP_PNG = Path(__file__).parent.parent / "assets" / "axolotlsmp.png"
CONVITE_URL = "https://discord.gg/8WtmZTySdB"

LINKS = (
    ("Site", "🌐", SITE_URL),
    ("Convite", "💌", CONVITE_URL),
    ("Wiki", "📖", f"{SITE_URL}/wiki/"),
    ("Redes", "📱", f"{SITE_URL}/redes/"),
    ("GitHub", "💻", "https://github.com/Axolotl-BR"),
)

# ─── regras ───

# as 13 oficiais, iguais as do site (AxolotlBR/public/regras.html).
# mudou la, muda aqui.
REGRAS = (
    ("Respeito é essencial", (
        "Trate todos com educação e dignidade, sem exceções.",
        "Ofensas, provocações, humilhações ou qualquer forma de desrespeito não serão toleradas.",
        "Humor tem limites — se alguém se sentir ofendido, pare imediatamente.",
    )),
    ("Tolerância zero à toxicidade", (
        "Atitudes criminosas ou tóxicas, como racismo, homofobia, xenofobia, pedofilia, zoofilia, "
        "ameaças ou discriminação, são terminantemente proibidas.",
        "Provocações constantes e tentativas de chamar atenção de forma negativa não são aceitáveis.",
        "Prezamos por um ambiente seguro, acolhedor e respeitoso.",
    )),
    ("Conteúdo impróprio (NSFW)", (
        "É estritamente proibido compartilhar qualquer tipo de conteúdo +18 ou NSFW, seja em "
        "mensagens, imagens, vídeos, áudios ou piadas.",
        "Inclui conotação sexual, conteúdo sugestivo, gore, ódio ou material que cause desconforto "
        "visual (como flashes epilépticos).",
    )),
    ("Mantenha o foco dos canais", (
        "Evite publicações aleatórias, sarcásticas ou fora de contexto.",
        "Use comandos de bots apenas nos canais designados.",
        "Siga rigorosamente os temas e propósitos de cada seção.",
    )),
    ("Spam, flood e excessos", (
        "É proibido o envio repetitivo de mensagens, emojis, imagens ou GIFs.",
        "Evite o uso excessivo de letras maiúsculas (CAPS LOCK).",
        "Mensagens automáticas, correntes e copypastas serão removidas.",
    )),
    ("Divulgação e autopromoção", (
        "Divulgação de links, servidores, produtos ou serviços é proibida sem autorização prévia.",
        "Promoções via mensagens privadas (DMs) também são vetadas.",
        "Anúncios de vendas, como Discord Nitro ou contas de jogos, não são permitidos.",
    )),
    ("Privacidade e segurança", (
        "É expressamente proibido compartilhar dados pessoais — como nome completo, IP, idade, "
        "endereço, telefone ou qualquer informação sensível.",
        "Expor ou “explanar” outros membros resultará em penalidade imediata.",
    )),
    ("Conduta em chamadas (calls)", (
        "Gritos, ruídos intencionais, distúrbios sonoros ou uso abusivo de modificadores de voz "
        "são proibidos.",
        "As chamadas devem ser ambientes tranquilos e respeitosos para todos.",
    )),
    ("Uso de bots", (
        "Bots devem ser utilizados conforme suas funções, de maneira responsável.",
        "Alterações nas configurações dos bots ou mau uso intencional serão punidos.",
    )),
    ("Assuntos delicados", (
        "Evite discussões envolvendo política, religião ou temas sensíveis que possam gerar conflitos.",
        "Mantenha o foco na convivência saudável.",
    )),
    ("Sistema de suporte", (
        "Utilize o suporte apenas para questões relevantes.",
        "Abertura de tickets sem necessidade será considerada abuso do sistema.",
    )),
    ("Diretrizes do Discord", (
        "[Diretrizes da Comunidade](https://discord.com/guidelines) e "
        "[Termos de Serviço](https://discord.com/terms).",
        "O descumprimento dessas diretrizes também é passível de punições internas.",
    )),
    ("Ambiente acolhedor", (
        "Contribua para um espaço saudável, respeitoso e inclusivo.",
        "Todos aqui têm valor — zelar pela convivência é responsabilidade de todos.",
    )),
)


# ─── respostas ───


def _embed_regras() -> discord.Embed:
    blocos = [
        f"### {i}. {titulo}\n" + "\n".join(f"- {item}" for item in itens)
        for i, (titulo, itens) in enumerate(REGRAS, 1)
    ]
    return discord.Embed(
        description="# — 📜 Regras\n" + "\n".join(blocos), color=visual.PRIMARY
    )


def _status_smp() -> str:
    """linha com o estado real do servidor. api fora = sem linha, nada de chute."""
    respostas = 0
    for ip in SMP_IP:
        try:
            dados = minecraft._get_json(STATUS_API + ip)
        except minecraft.MinecraftAPIError:
            continue
        if dados is None:
            continue
        respostas += 1
        if dados.get("online"):
            jogando = (dados.get("players") or {}).get("online", 0)
            return f"🟢 **Online agora** · {jogando} jogando\n"
    # so diz offline se todos os ips responderam.
    return "🔴 **Offline agora**\n" if respostas == len(SMP_IP) else ""


def _blocos_ip() -> str:
    return "\n".join(f"```{ip}```" for ip in SMP_IP)


def _embed_smp(status: str) -> discord.Embed:
    embed = discord.Embed(
        description=(
            f"# — 💎 Axolotl SMP\n{status}\n"
            "Versão: **1.21.11x até a mais recente**\n"
            "Compatibilidade: **Pirata & Original**\n"
            f"## IP\n{_blocos_ip()}"
        ),
        color=visual.PRIMARY,
    )
    embed.set_image(url="attachment://axolotlsmp.png")
    return embed


# ─── painel ───


class HubView(discord.ui.LayoutView):
    """painel fixo: sem timeout + custom_id, segue vivo depois do restart."""

    def __init__(self):
        super().__init__(timeout=None)
        texto, linha = discord.ui.TextDisplay, discord.ui.Separator
        links = discord.ui.ActionRow(
            *(discord.ui.Button(label=nome, emoji=emoji, url=url) for nome, emoji, url in LINKS)
        )
        self.add_item(discord.ui.Container(
            discord.ui.MediaGallery(discord.MediaGalleryItem(BANNER_URL)),
            texto(
                "## — Bem-vindo(a) ao Axolotl BR*\n"
                "- Axolotl BR ✦ Sua comunidade na internet. de player para player*"
            ),
            linha(spacing=discord.SeparatorSpacing.large),
            self._secao(
                "### 📜 Regras\nLê antes de sair falando. Vale no chat, na call e na DM.",
                "Ler regras", "hub:regras", self.regras, discord.ButtonStyle.primary,
            ),
            linha(),
            self._secao(
                "### 💎 Axolotl SMP\n**1.21.11x até a mais recente** · **Pirata & Original**",
                "Ver servidor", "hub:smp", self.smp,
            ),
            linha(),
            self._secao(
                "### 🎮 IP\nCopia, cola no Multiplayer e entra.",
                "Pegar IP", "hub:ip", self.ip,
            ),
            linha(spacing=discord.SeparatorSpacing.large),
            links,
            texto("-# 🔌 Powered by Axolotl BR © 2020 - 2026 by Fabi Todos os direitos reservados"),
            accent_colour=visual.PRIMARY,
        ))

    @staticmethod
    def _secao(conteudo, label, custom_id, acao, style=discord.ButtonStyle.secondary):
        botao = discord.ui.Button(label=label, custom_id=custom_id, style=style)
        botao.callback = acao
        return discord.ui.Section(conteudo, accessory=botao)

    async def regras(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=_embed_regras(), ephemeral=True)

    async def smp(self, interaction: discord.Interaction):
        # a checagem do servidor pode passar dos 3s do discord: confirma antes.
        await interaction.response.defer(ephemeral=True, thinking=True)
        status = await asyncio.to_thread(_status_smp)
        await interaction.followup.send(
            embed=_embed_smp(status), file=discord.File(SMP_PNG), ephemeral=True
        )

    async def ip(self, interaction: discord.Interaction):
        await interaction.response.send_message(_blocos_ip(), ephemeral=True)


def _e_hub(msg: discord.Message) -> bool:
    return "hub:regras" in str([c.to_dict() for c in msg.components])


async def _publicar(guild: discord.Guild) -> str:
    canal = guild.get_channel(HUB_CHANNEL_ID)
    if canal is None:
        return "canal de início não encontrado! confere o `HUB_CHANNEL_ID`."
    nova = await canal.send(view=HubView())
    # troca o hub velho pelo novo. so apaga hub do proprio bot.
    async for msg in canal.history(limit=50, before=nova):
        if msg.author.id == guild.me.id and _e_hub(msg):
            await msg.delete()
    return f"hub enviado em {canal.mention}!"


class Hub(commands.Cog, name="Hub"):
    """hub fixo do canal de inicio."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        bot.add_view(HubView())

    # ─── >setuphub ───
    @commands.command(name="setuphub")
    @commands.has_permissions(administrator=True)
    async def setuphub(self, ctx: commands.Context):
        """[admin] envia o hub no canal de início."""
        await ctx.send(await _publicar(ctx.guild), delete_after=5)

    # ─── /setuphub ───
    @app_commands.command(name="setuphub", description="[admin] envia o hub no canal de início.")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(administrator=True)
    async def setuphub_slash(self, interaction: discord.Interaction):
        """versão slash do >setuphub."""
        await interaction.response.defer(ephemeral=True)
        await interaction.followup.send(await _publicar(interaction.guild), ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Hub(bot))
