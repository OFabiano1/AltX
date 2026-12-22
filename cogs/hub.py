# isso aq e o hub fixo do canal de inicio: um painel so com botoes.
# regras, axolotl smp, ip e links respondem so pra quem clicou.

import os

import discord
from discord import app_commands
from discord.ext import commands

import data
import visual
from cogs.server import SITE_URL

# ─── configure aqui ou no .env ───
HUB_CHANNEL_ID = data.env_int("HUB_CHANNEL_ID", 994118850427760710)
# ips do smp separados por virgula. vazio = servidor ainda fechado.
SMP_IP = [ip.strip() for ip in os.getenv("SMP_IP", "").split(",") if ip.strip()]

# mora no site, entao nao expira igual link do cdn do discord.
BANNER_URL = f"{SITE_URL}/og-v2.png"
CONVITE_URL = "https://discord.gg/8WtmZTySdB"

LINKS = (
    ("site", SITE_URL),
    ("convite do discord", CONVITE_URL),
    ("wiki do smp", f"{SITE_URL}/wiki/"),
    ("redes", f"{SITE_URL}/redes/"),
    ("github", "https://github.com/Axolotl-BR"),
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


# ─── embeds ───


def _embed(titulo: str, texto: str) -> discord.Embed:
    embed = discord.Embed(title=titulo, description=texto, color=visual.PRIMARY)
    embed.set_footer(text=visual.FOOTER)
    return embed


def _embed_painel() -> discord.Embed:
    embed = _embed(
        f"{visual.AXOLOTL} Bem-vindo(a) ao Axolotl BR",
        "Sua comunidade na internet, de player para player.\n\n"
        "Clica num botão aqui embaixo, a resposta aparece só pra você.",
    )
    embed.set_image(url=BANNER_URL)
    return embed


def _embed_regras() -> discord.Embed:
    blocos = [
        f"**{i}. {titulo}**\n" + "\n".join(f"- {item}" for item in itens)
        for i, (titulo, itens) in enumerate(REGRAS, 1)
    ]
    return _embed("Regras", "\n".join(blocos))


def _embed_smp() -> discord.Embed:
    estado = "Tá aberto! Pega o endereço no botão **ip**." if SMP_IP else "Ainda em construção."
    return _embed(
        f"{visual.DIAMANTE} Axolotl SMP",
        "O servidor de Minecraft da comunidade: survival com lore, eventos e construção coletiva.\n\n"
        f"{estado}\n[Abrir a wiki]({SITE_URL}/wiki/)",
    )


def _embed_ip() -> discord.Embed:
    if not SMP_IP:
        return _embed("IP do Axolotl SMP", "O servidor ainda não abriu. Quando abrir, o ip aparece aqui.")
    return _embed(
        "IP do Axolotl SMP",
        "Versão: **1.21.11x até a mais recente**\nCompatibilidade: **Pirata & Original**\n"
        + "\n".join(f"```{ip}```" for ip in SMP_IP),
    )


def _view_links() -> discord.ui.View:
    view = discord.ui.View()
    for nome, url in LINKS:
        view.add_item(discord.ui.Button(label=nome, url=url))
    return view


# ─── painel ───


class HubView(discord.ui.View):
    """botoes fixos: sem timeout + custom_id, seguem vivos depois do restart."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="regras", style=discord.ButtonStyle.primary, custom_id="hub:regras")
    async def regras(self, interaction: discord.Interaction, _botao: discord.ui.Button):
        await interaction.response.send_message(embed=_embed_regras(), ephemeral=True)

    @discord.ui.button(label="axolotl smp", emoji=visual.DIAMANTE, custom_id="hub:smp")
    async def smp(self, interaction: discord.Interaction, _botao: discord.ui.Button):
        await interaction.response.send_message(embed=_embed_smp(), ephemeral=True)

    @discord.ui.button(label="ip", custom_id="hub:ip")
    async def ip(self, interaction: discord.Interaction, _botao: discord.ui.Button):
        await interaction.response.send_message(embed=_embed_ip(), ephemeral=True)

    @discord.ui.button(label="links", custom_id="hub:links")
    async def links(self, interaction: discord.Interaction, _botao: discord.ui.Button):
        await interaction.response.send_message(
            embed=_embed("Links", "Tudo que é oficial do Axolotl BR."),
            view=_view_links(),
            ephemeral=True,
        )


async def _publicar(guild: discord.Guild) -> str:
    canal = guild.get_channel(HUB_CHANNEL_ID)
    if canal is None:
        return "canal de início não encontrado! confere o `HUB_CHANNEL_ID`."
    await canal.send(embed=_embed_painel(), view=HubView())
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
        await interaction.response.send_message(await _publicar(interaction.guild), ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Hub(bot))
