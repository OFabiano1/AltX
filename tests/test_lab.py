# ponte alt -> axolotl lab: moderacao vira evento certo, erro vira aviso
# sem loop nem spam, e o envio leva o token e nunca derruba o bot.
# roda com: pytest tests/ (na raiz do bot).

import asyncio
import logging
from types import SimpleNamespace

import aiohttp
import discord

from cogs import lab


def entrada(action, target=None, user=None, reason=None, after=None):
    return SimpleNamespace(action=action, target=target, user=user, reason=reason, after=after or SimpleNamespace())


# ─── moderacao ───


def test_ban_vira_evento_com_moderador_e_motivo():
    e = entrada(discord.AuditLogAction.ban, SimpleNamespace(name="troll"), SimpleNamespace(global_name="Fabi", name="fabi"), "spam")
    assert lab.evento_moderacao(e) == {"type": "mod", "action": "ban", "target": "troll", "moderator": "Fabi", "reason": "spam"}


def test_castigo_vem_do_member_update():
    com = entrada(discord.AuditLogAction.member_update, SimpleNamespace(name="x"), after=SimpleNamespace(timed_out_until="2026-11-27"))
    sem = entrada(discord.AuditLogAction.member_update, SimpleNamespace(name="x"), after=SimpleNamespace(nick="novo"))
    assert lab.evento_moderacao(com)["action"] == "timeout"
    assert lab.evento_moderacao(sem) is None
    assert lab.evento_moderacao(entrada(discord.AuditLogAction.channel_create)) is None


def test_alvo_fora_do_cache_mostra_o_id():
    e = entrada(discord.AuditLogAction.kick, SimpleNamespace(id=123))
    assert lab.evento_moderacao(e)["target"] == "id 123" and lab.evento_moderacao(e)["moderator"] is None


# ─── erro -> aviso ───


def _aviso():
    enviados = []
    loop = SimpleNamespace(call_soon_threadsafe=lambda f, ev: f(ev))
    return lab.AvisoLab(enviados.append, loop), enviados


def _record(name, msg, level=logging.ERROR):
    return logging.LogRecord(name, level, __file__, 1, msg, None, None)


def test_erro_vira_aviso_uma_vez_e_so_a_primeira_linha():
    aviso, enviados = _aviso()
    for _ in range(3):
        aviso.handle(_record("alt.github", "falha ao buscar eventos\nTraceback (most recent call last): ..."))
    assert enviados == [{"type": "alert", "level": "error", "text": "alt.github: falha ao buscar eventos"}]


def test_erro_da_propria_ponte_nao_volta_pro_lab():
    aviso, enviados = _aviso()
    aviso.handle(_record("alt.lab", "sem conexao"))
    aviso.handle(_record("alt.github", "x" * 500))
    assert len(enviados) == 1 and len(enviados[0]["text"]) == 300


# ─── envio ───


class _Resp:
    def __init__(self, status):
        self.status = status

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False


class _Sessao:
    def __init__(self, status=200, erro=None):
        self.status, self.erro, self.posts = status, erro, []

    def post(self, url, json=None, headers=None):
        self.posts.append((url, json, headers))
        if self.erro:
            raise self.erro
        return _Resp(self.status)


def _rodar(monkeypatch, sessao, eventos):
    monkeypatch.setattr(lab, "LAB_URL", "https://lab.test")
    monkeypatch.setattr(lab, "LAB_TOKEN", "segredo")

    async def t():
        cog = lab.Lab(bot=None)
        cog.sessao = sessao
        cog.envio = asyncio.create_task(cog.consumidor())
        for ev in eventos:
            cog.mandar(ev)
        await asyncio.sleep(0.05)
        cog.envio.cancel()
        return cog

    return asyncio.run(t())


def test_envio_leva_o_token(monkeypatch):
    s = _Sessao()
    _rodar(monkeypatch, s, [{"type": "join", "members": 10}])
    assert s.posts == [("https://lab.test/hooks/community", {"type": "join", "members": 10}, {"Authorization": "Bearer segredo"})]


def test_lab_fora_do_ar_nao_derruba_e_segue_mandando(monkeypatch, caplog):
    s = _Sessao(erro=aiohttp.ClientConnectionError())
    with caplog.at_level(logging.WARNING, logger="alt.lab"):
        _rodar(monkeypatch, s, [{"type": "join"}, {"type": "leave"}])
    assert len(s.posts) == 2 and "sem conexao" in caplog.text


def test_sem_env_a_ponte_fica_quieta():
    cog = lab.Lab(bot=None)
    cog.mandar({"type": "join"})  # sem consumidor: nada na fila, nada quebra
    assert cog.fila.empty()
