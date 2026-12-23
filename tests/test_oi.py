# oi do dia: o que conta como saudacao.
# roda com: pytest tests/test_oi.py (na raiz do bot).

import pytest

from cogs.auto_response import OI_RE


@pytest.mark.parametrize(
    "texto",
    ["oi", "oii", "olá", "bom dia", "oi chat", "Bom dia chat!", "boa noite, xat", "OI XAT"],
)
def test_reconhece_saudacao(texto):
    assert OI_RE.match(texto)


@pytest.mark.parametrize("texto", ["chat", "xat", "oichat", "oi chatgpt", "oi chat tudo bem", "bom dia pra quem"])
def test_ignora_o_resto(texto):
    assert not OI_RE.match(texto)
