# evento de natal: countdown, presentes, daily do dia 25 e troca na loja.
# roda com: pytest tests/test_natal.py (na raiz do bot).

import asyncio
import datetime
from unittest.mock import AsyncMock

from cogs import economia, natal


def _rodar_countdown(monkeypatch, dia):
    monkeypatch.setattr(natal, "hoje", lambda: dia)
    cog = natal.Natal(bot=None)
    cog._enviar_mensagem = AsyncMock()
    cog._atualizar_status = AsyncMock(return_value=True)
    asyncio.run(cog.countdown.coro(cog))
    return cog


def test_countdown_conta_e_se_cala_depois_do_natal(monkeypatch):
    cog = _rodar_countdown(monkeypatch, datetime.date(2026, 12, 7))
    cog._enviar_mensagem.assert_awaited_once_with(18)
    cog._atualizar_status.assert_awaited_once_with("🎄 faltam 18 dias pro natal")

    cog = _rodar_countdown(monkeypatch, datetime.date(2026, 12, 26))
    cog._enviar_mensagem.assert_not_awaited()
    cog._atualizar_status.assert_awaited_once_with(None)

    cog = _rodar_countdown(monkeypatch, datetime.date(2026, 12, 27))
    cog._atualizar_status.assert_not_awaited()


def test_daily_do_dia_25_da_o_pacote_uma_vez(banco, monkeypatch):
    monkeypatch.setattr(economia, "hoje_daily", lambda: "2026-12-25")
    cog = economia.Economia(bot=None)

    assert "Natal 2026" in asyncio.run(cog._daily(1))
    assert asyncio.run(cog._daily(1)) is None
    assert banco.buscar_saldo(1)[:2] == (150, 3)
    assert banco.buscar_presentes(1) == 20
    assert banco.conquistas_de(1) == [("natal2026", "25/12/2026")]


def test_daily_fora_do_natal_segue_normal(banco, monkeypatch):
    monkeypatch.setattr(economia, "hoje_daily", lambda: "2026-12-24")
    asyncio.run(economia.Economia(bot=None)._daily(1))
    assert banco.buscar_saldo(1)[:2] == (100, 2)
    assert banco.buscar_presentes(1) == 0
    assert banco.conquistas_de(1) == []


def test_troca_de_presentes(banco):
    cog = economia.Economia(bot=None)
    banco.ganhar_presentes(1, 320)

    asyncio.run(cog._trocar_presentes(1, "noel"))
    assert banco.buscar_colecao(1) == [("noel", 1)]
    assert banco.buscar_presentes(1) == 20

    assert "faltam" in asyncio.run(cog._trocar_presentes(1, "noel"))
    assert banco.buscar_presentes(1) == 20


def test_reset_enxerga_e_apaga_presentes(banco):
    banco.ganhar_presentes(1, 5)
    _, view = asyncio.run(_texto_reset())
    assert view is not None
    banco.reset_usuario(1)
    assert banco.buscar_presentes(1) == 0


async def _texto_reset():
    return await economia._texto_reset(2, 1)


def test_ajuda_e_loja_cabem_no_discord():
    from test_ajuda import _carregar_tudo

    main = _carregar_tudo()
    secoes = main._linhas_ajuda({})
    assert "Natal" in dict(secoes)
    ajuda = main._embed_ajuda(secoes)
    assert len(ajuda) <= 6000
    assert all(len(f.value) <= 1024 for f in ajuda.fields)

    for _, embed in economia._secoes_loja(0, 0, None, set(), 0, ">"):
        assert len(embed.description) <= 1024  # vira field no botao "tudo"
