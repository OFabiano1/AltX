# isso aq e o hub fixo do canal de inicio: um painel so, com tudo dentro.
# regras e smp respondem so pra quem clicou. links vao escritos no painel.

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
from cogs.tickets import TICKET_CHANNEL_ID
from cogs.updates import CANAL_ID as UPDATES_CHANNEL_ID

# ─── configure aqui ou no .env ───
HUB_CHANNEL_ID = data.env_int("HUB_CHANNEL_ID", 994118850427760710)
# ips do java separados por virgula, o env so sobrescreve.
_SMP_IP = "axolotlsmp.jogar.io,axolotl.enxada.gg"
SMP_IP = [ip.strip() for ip in (os.getenv("SMP_IP") or _SMP_IP).split(",") if ip.strip()]
# o bedrock pede ip e porta em campos separados.
BEDROCK_IP, BEDROCK_PORTA = "enx-cirion-7.enx.host", 10047
# aparece no painel e no pegar ip.
SMP_INFO = (
    "Versão: **26.3 até a mais recente**\n"
    "Edição: **Java & Bedrock**\n"
    "Compatibilidade: **Pirata & Original**"
)
# diz se o servidor ta de pe de verdade, na hora do clique.
STATUS_API = "https://api.mcsrvstat.us/3/"

# arte montada com as pecas da marca (ascii, letreiros e axolote). vai anexada,
# entao nao expira igual link do cdn do discord.
ARTE = Path(__file__).parent.parent / "assets"
ARTE_INICIO, ARTE_SMP = "hub-inicio.png", "hub-smp.png"
CONVITE_URL = "https://discord.gg/8WtmZTySdB"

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

REGRAS_POR_PAGINA = 5


# ─── respostas ───


class RegrasView(discord.ui.LayoutView):
    """regras em paginas curtas. custom_id fixo: a aba funciona ate depois do restart."""

    def __init__(self, pagina: int = 0):
        super().__init__(timeout=None)
        inicio = pagina * REGRAS_POR_PAGINA
        blocos = [
            f"### {i}. {titulo}\n" + "\n".join(f"- {item}" for item in itens)
            for i, (titulo, itens) in enumerate(
                REGRAS[inicio:inicio + REGRAS_POR_PAGINA], inicio + 1
            )
        ]
        abas = discord.ui.ActionRow()
        for p, comeco in enumerate(range(0, len(REGRAS), REGRAS_POR_PAGINA)):
            abas.add_item(self._aba(p, comeco, atual=p == pagina))
        self.add_item(discord.ui.Container(
            discord.ui.TextDisplay("## — 📜 Regras"),
            discord.ui.Separator(),
            discord.ui.TextDisplay("\n".join(blocos)),
            discord.ui.Separator(),
            abas,
            accent_colour=visual.PRIMARY,
        ))

    @staticmethod
    def _aba(pagina: int, comeco: int, atual: bool) -> discord.ui.Button:
        fim = min(comeco + REGRAS_POR_PAGINA, len(REGRAS))
        botao = discord.ui.Button(
            label=f"{comeco + 1} a {fim}",
            custom_id=f"hub:regras:{pagina}",
            style=discord.ButtonStyle.primary if atual else discord.ButtonStyle.secondary,
        )

        async def abrir(interaction: discord.Interaction):
            await interaction.response.edit_message(view=RegrasView(pagina))

        botao.callback = abrir
        return botao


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


def _embed_smp(status: str) -> discord.Embed:
    ips = "\n".join(f"```{ip}```" for ip in SMP_IP)
    # sem imagem: ela ja ta no painel.
    return discord.Embed(
        description=(
            f"# — 💎 Axolotl SMP\n{status}\n"
            f"{SMP_INFO}\n"
            f"## IP Java\n{ips}\n"
            f"## IP Bedrock\n```{BEDROCK_IP}```\nPorta: **{BEDROCK_PORTA}**"
        ),
        color=visual.PRIMARY,
    )


# ─── painel ───


class HubView(discord.ui.LayoutView):
    """painel fixo: sem timeout + custom_id, segue vivo depois do restart."""

    def __init__(self):
        super().__init__(timeout=None)
        texto, linha = discord.ui.TextDisplay, discord.ui.Separator
        self.add_item(discord.ui.Container(
            self._arte(ARTE_INICIO, "axolote de pixel olhando por cima do letreiro Axolotl BR"),
            texto(
                "## — Bem-vindo(a) ao Axolotl BR*\n"
                "- Axolotl BR ✦ Sua comunidade na internet. de player para player*\n"
                f"- Novidades em <#{UPDATES_CHANNEL_ID}>, ajuda em <#{TICKET_CHANNEL_ID}>"
            ),
            linha(),
            self._secao(
                "## — 📜 Regras\n- Valem no chat, na call e na DM",
                "Ler regras", "hub:regras", self.regras,
            ),
            self._arte(ARTE_SMP, "letreiro Axolotl SMP"),
            self._secao(
                SMP_INFO, "Pegar IP", "hub:smp", self.smp,
            ),
            linha(),
            texto(
                "## — 🔗 Links\n"
                f"- {CONVITE_URL}\n"
                f"- {SITE_URL}\n"
                f"- [Wiki]({SITE_URL}/wiki/) ✦ [Redes]({SITE_URL}/redes/) ✦ "
                "[GitHub](https://github.com/Axolotl-BR)"
            ),
            texto("-# 🔌 Powered by Axolotl BR © 2020 - 2026 by Fabi Todos os direitos reservados"),
            accent_colour=visual.PRIMARY,
        ))

    @staticmethod
    def _arte(nome: str, descricao: str) -> discord.ui.MediaGallery:
        return discord.ui.MediaGallery(
            discord.MediaGalleryItem(f"attachment://{nome}", description=descricao)
        )

    @staticmethod
    def _secao(conteudo, label, custom_id, acao):
        botao = discord.ui.Button(label=label, custom_id=custom_id)
        botao.callback = acao
        return discord.ui.Section(conteudo, accessory=botao)

    async def regras(self, interaction: discord.Interaction):
        await interaction.response.send_message(view=RegrasView(), ephemeral=True)

    async def smp(self, interaction: discord.Interaction):
        # a checagem do servidor pode passar dos 3s do discord: confirma antes.
        await interaction.response.defer(ephemeral=True, thinking=True)
        status = await asyncio.to_thread(_status_smp)
        await interaction.followup.send(embed=_embed_smp(status), ephemeral=True)


def _e_hub(msg: discord.Message) -> bool:
    return "hub:regras" in str([c.to_dict() for c in msg.components])


async def _publicar(guild: discord.Guild) -> str:
    canal = guild.get_channel(HUB_CHANNEL_ID)
    if canal is None:
        return "canal de início não encontrado! confere o `HUB_CHANNEL_ID`."
    nova = await canal.send(
        view=HubView(), files=[discord.File(ARTE / nome) for nome in (ARTE_INICIO, ARTE_SMP)]
    )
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
        bot.add_view(RegrasView())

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
