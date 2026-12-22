# ─── hub do inicio ───

import asyncio
from unittest.mock import AsyncMock, MagicMock

import discord
from discord.ext import commands

from cogs import hub


def _clicar(nome):
    async def t():
        interaction = MagicMock()
        interaction.response.send_message = AsyncMock()
        await getattr(hub.HubView(), nome).callback(interaction)
        return interaction.response.send_message.await_args.kwargs

    return asyncio.run(t())


def test_botoes_sobrevivem_ao_restart():
    async def t():
        view = hub.HubView()
        assert view.is_persistent()
        assert [b.label for b in view.children] == ["regras", "axolotl smp", "ip", "links"]

    asyncio.run(t())


def test_todo_botao_responde_so_pra_quem_clicou():
    for nome in ("regras", "smp", "ip", "links"):
        r = _clicar(nome)
        assert r["ephemeral"] is True
        assert r["embed"].description


def test_regras_cabem_no_embed():
    texto = hub._embed_regras().description
    assert len(hub.REGRAS) == 13
    assert len(texto) <= 4096
    assert "**13. " in texto


def test_ip_so_aparece_quando_configurado(monkeypatch):
    monkeypatch.setattr(hub, "SMP_IP", [])
    assert "ainda não abriu" in hub._embed_ip().description
    monkeypatch.setattr(hub, "SMP_IP", ["a.exemplo", "b.exemplo"])
    assert "```a.exemplo```\n```b.exemplo```" in hub._embed_ip().description
    assert "Tá aberto" in hub._embed_smp().description


def test_publica_no_canal_ou_avisa():
    canal = MagicMock(mention="#inicio", send=AsyncMock())
    guild = MagicMock()
    guild.get_channel.return_value = canal
    assert "enviado" in asyncio.run(hub._publicar(guild))
    guild.get_channel.assert_called_with(hub.HUB_CHANNEL_ID)
    assert isinstance(canal.send.await_args.kwargs["view"], hub.HubView)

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
