# github fora do ar (504) e instabilidade, nao erro do bot: vira aviso curto
# sem traceback, e o proximo poll tenta de novo. erro de verdade (401) segue erro.
# roda com: pytest tests/ (na raiz do bot).

import asyncio
import logging
import urllib.error

from cogs import github


def _falha(codigo):
    def _get(*a, **k):
        raise urllib.error.HTTPError("https://api.github.com/x", codigo, "erro", {}, None)

    return _get


def test_504_vira_aviso_sem_traceback(monkeypatch, caplog):
    monkeypatch.setattr(github, "_get", _falha(504))
    with caplog.at_level(logging.WARNING, logger="alt.github"):
        assert asyncio.run(github._pushes_novos()) == []
    registro = caplog.records[-1]
    assert registro.levelno == logging.WARNING and registro.exc_info is None and "504" in registro.getMessage()


def test_401_continua_erro(monkeypatch, caplog):
    monkeypatch.setattr(github, "_get", _falha(401))
    with caplog.at_level(logging.WARNING, logger="alt.github"):
        assert asyncio.run(github._pushes_novos()) == []
    assert caplog.records[-1].levelno == logging.ERROR
