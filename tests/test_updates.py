# updates do dia: so o importante, nada privado, um post so e cabe no discord.
# roda com: pytest tests/test_updates.py (na raiz do bot).

import asyncio
import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

from cogs import updates

AGORA = datetime.datetime(2026, 12, 8, 20, tzinfo=updates.TZ)


def test_so_o_importante_passa():
    assert updates.importante("0.6.0 - site novo\n\ncorpo") == "site novo"
    assert updates.importante("0.5.0-alpha.2 - lab id com convites") == "lab id com convites"
    assert updates.importante("feat: barra de progresso") == "barra de progresso"
    for ruido in ("xd", "Update README.md", "Merge branch 'main'", "fixs", "chore: bump", ""):
        assert updates.importante(ruido) is None, ruido
    assert updates.importante("0.4.2 - segurança: limite de login") is None


def test_coletar_pula_privado_e_parado(monkeypatch):
    def repo(nome, privado=False, push="2026-12-08T12:00:00Z"):
        return {"name": nome, "full_name": f"x/{nome}", "private": privado, "fork": False, "pushed_at": push}

    def falso_get(caminho, query=None):
        if caminho.startswith("/users/"):
            return [repo("comet"), repo("segredo", privado=True), repo("velho", push="2026-11-01T00:00:00Z")], None
        if caminho.startswith("/orgs/"):
            return [repo("AltX")], None
        assert caminho in ("/repos/x/comet/commits", "/repos/x/AltX/commits"), caminho
        return [{"commit": {"message": "1.0.0 - novidade"}}, {"commit": {"message": "xd"}}], None

    monkeypatch.setattr(updates, "_get", falso_get)
    assert updates.coletar(AGORA) == [("ALT", ["novidade"]), ("Comet", ["novidade"])]


def test_post_enxuto_e_dentro_do_limite():
    assert updates.montar(AGORA.date(), []) is None
    muitos = [(f"projeto {i}", ["x" * 120] * 9) for i in range(20)]
    texto = updates.montar(AGORA.date(), muitos)
    assert len(texto) <= 2000
    assert texto.count("x" * 120) % updates.POR_PROJETO == 0
    assert f"<@&{updates.CARGO_ID}>" in texto


def _publicar(monkeypatch, no_chat, manual=None, projetos=()):
    async def history(limit):
        for conteudo in no_chat:
            yield SimpleNamespace(content=conteudo)

    canal = SimpleNamespace(history=history, send=AsyncMock())
    monkeypatch.setattr(updates, "anuncio_manual", lambda _: manual)
    monkeypatch.setattr(updates, "coletar", lambda _: list(projetos))
    asyncio.run(updates.Updates(SimpleNamespace(get_channel=lambda _: canal)).publicar(AGORA))
    return canal.send


def test_um_post_so(monkeypatch):
    novidade = [("ALT", ["coisa"])]
    # manual ganha do automatico
    envio = _publicar(monkeypatch, [], manual="# especial\ncorpo", projetos=novidade)
    assert envio.await_args.args == ("# especial\ncorpo",)
    assert envio.await_args.kwargs["allowed_mentions"].everyone is False
    # manual ja postado: vai o resumo do dia
    envio = _publicar(monkeypatch, ["# especial\nx"], manual="# especial\ncorpo", projetos=novidade)
    assert "Updates do dia 08/12" in envio.await_args.args[0]
    # resumo ja postado, ou dia sem nada: silencio
    titulo = updates.montar(AGORA.date(), novidade).splitlines()[0]
    _publicar(monkeypatch, [titulo], projetos=novidade).assert_not_awaited()
    _publicar(monkeypatch, []).assert_not_awaited()


def test_anuncio_manual_vence_em_7_dias(tmp_path):
    hoje = AGORA.date()
    assert updates.anuncio_manual(hoje, tmp_path) is None
    (tmp_path / "2026-12-01-a.md").write_text("velho", encoding="utf-8")
    (tmp_path / "2026-12-08-b.md").write_text("novo\n", encoding="utf-8")
    assert updates.anuncio_manual(hoje, tmp_path) == "novo"
    assert updates.anuncio_manual(hoje + datetime.timedelta(days=8), tmp_path) is None


def test_anuncios_cabem_numa_mensagem():
    for arquivo in updates.PASTA.glob("*.md"):
        assert len(arquivo.read_text(encoding="utf-8").strip()) <= 2000, arquivo.name
