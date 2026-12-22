# ─── hub do inicio ───

import asyncio
from unittest.mock import AsyncMock, MagicMock

import discord
from discord.ext import commands

from cogs import hub


def _painel():
    async def t():
        view = hub.HubView()
        assert view.is_persistent()
        return view, view.to_components()

    return asyncio.run(t())


def test_painel_sobrevive_ao_restart_e_tem_tudo():
    _view, componentes = _painel()
    texto = str(componentes)
    for parte in ("hub:regras", "hub:smp", "axolotlsmp.png", hub.SITE_URL, hub.CONVITE_URL):
        assert parte in texto


def test_regras_cabem_no_embed():
    texto = hub._embed_regras().description
    assert len(hub.REGRAS) == 13
    assert len(texto) <= 4096
    assert "### 13. " in texto


def test_smp_mostra_ip_e_status_real(monkeypatch):
    monkeypatch.setattr(hub, "SMP_IP", ["a.exemplo", "b.exemplo"])
    respostas = {"a.exemplo": {"online": False}, "b.exemplo": {"online": True, "players": {"online": 3}}}
    monkeypatch.setattr(hub.minecraft, "_get_json", lambda url: respostas[url.rsplit("/", 1)[1]])
    assert "3 jogando" in hub._status_smp()
    respostas["b.exemplo"] = {"online": False}
    assert "Offline" in hub._status_smp()

    # api fora: nao inventa status.
    def caiu(_url):
        raise hub.minecraft.MinecraftAPIError("timeout")

    monkeypatch.setattr(hub.minecraft, "_get_json", caiu)
    assert hub._status_smp() == ""
    assert "```a.exemplo```\n```b.exemplo```" in hub._embed_smp("").description
    # a imagem mora so no painel, repetir aqui fica duplicado.
    assert hub._embed_smp("").image.url is None


def test_cliques_respondem_so_pra_quem_clicou(monkeypatch):
    monkeypatch.setattr(hub, "_status_smp", lambda: "")

    async def t():
        view = hub.HubView()
        for acao in (view.regras, view.smp):
            i = MagicMock()
            i.response.send_message = AsyncMock()
            i.response.defer = AsyncMock()
            i.followup.send = AsyncMock()
            await acao(i)
            envio = i.response.send_message.await_args or i.followup.send.await_args
            assert envio.kwargs["ephemeral"] is True

    asyncio.run(t())


def _msg(autor, custom_id):
    parte = MagicMock()
    parte.to_dict.return_value = {"custom_id": custom_id}
    return MagicMock(author=MagicMock(id=autor), components=[parte], delete=AsyncMock())


def test_publica_e_troca_so_o_hub_velho_do_bot():
    velho, outra, alheia = _msg(1, "hub:regras"), _msg(1, "ajuda:tudo"), _msg(2, "hub:regras")

    async def historico(**_kw):
        for m in (velho, outra, alheia):
            yield m

    canal = MagicMock(mention="#inicio", send=AsyncMock(), history=historico)
    guild = MagicMock(me=MagicMock(id=1))
    guild.get_channel.return_value = canal
    assert "enviado" in asyncio.run(hub._publicar(guild))
    envio = canal.send.await_args.kwargs
    assert isinstance(envio["view"], hub.HubView)
    # o painel aponta pra attachment://: sem o arquivo junto o discord recusa.
    assert envio["file"].filename == "axolotlsmp.png"
    velho.delete.assert_awaited_once()
    outra.delete.assert_not_awaited()
    alheia.delete.assert_not_awaited()

    guild.get_channel.return_value = None
    assert "não encontrado" in asyncio.run(hub._publicar(guild))


def test_setuphub_exige_admin_nos_dois():
    membro = MagicMock(permissions=discord.Permissions.none())
    for cmd, erro in (
        (hub.Hub.setuphub, commands.MissingPermissions),
        (hub.Hub.setuphub_slash, discord.app_commands.MissingPermissions),
    ):
        assert cmd.checks
        try:
            cmd.checks[0](membro)
        except erro:
            continue
        raise AssertionError(f"{cmd.name} sem trava de admin")
