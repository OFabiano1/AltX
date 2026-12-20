# isso aq desenha o card png do >player.
# so pillow + stdlib (abre ate offline, sem baixar nada).
# camadas sobre dark (nunca preto chapado), violeta de destaque.
# qualquer falha levanta PlayerCardError e o cog segue so com o texto.

import unicodedata
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont


# ─── erro ───


class PlayerCardError(Exception):
    """nao deu pra montar o card."""


# ─── cores (as mesmas do visual.py) ───

BASE = (14, 17, 22)
FUNDO_BAIXO = (26, 17, 40)
SUPERFICIE = (21, 26, 33)
BORDA = (42, 52, 64)
TEXTO = (232, 237, 242)
TEXTO_APAGADO = (138, 151, 166)
VIOLETA = (143, 0, 255)
VIOLETA_CLARO = (186, 108, 255)
CIANO = (34, 211, 238)
ROXO = (192, 132, 252)

LARGURA = 1000
ALTURA = 440
MARGEM = 40
AVATAR = 168


def _seguro(texto: str) -> str:
    """sem acento: a fonte padrao so tem ascii."""
    return (
        unicodedata.normalize("NFKD", texto or "")
        .encode("ascii", "ignore")
        .decode("ascii")
    )


def _cortar(desenho: ImageDraw.ImageDraw, texto: str, fonte, largura: float) -> str:
    """corta com ... ate caber."""
    if desenho.textlength(texto, font=fonte) <= largura:
        return texto
    while texto and desenho.textlength(texto + "...", font=fonte) > largura:
        texto = texto[:-1]
    return texto + "..."


# ─── icones desenhados ───


def _losango(desenho: ImageDraw.ImageDraw, x: int, y: int, r: int, cor: tuple) -> None:
    """dima: losango ciano."""
    desenho.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=cor)


def _coracao(desenho: ImageDraw.ImageDraw, x: int, y: int, r: int, cor: tuple) -> None:
    """ametista: coracao roxo (2 bolas + triangulo)."""
    desenho.ellipse([x - r, y - r, x, y + r // 2], fill=cor)
    desenho.ellipse([x, y - r, x + r, y + r // 2], fill=cor)
    desenho.polygon([(x - r, y), (x + r, y), (x, y + r)], fill=cor)


def _avatar(img: Image.Image, bruto: bytes | None, x: int, y: int) -> None:
    """avatar redondo com aro violeta. sem avatar, so o aro vazio."""
    desenho = ImageDraw.Draw(img)
    desenho.ellipse([x - 6, y - 6, x + AVATAR + 6, y + AVATAR + 6], fill=VIOLETA)
    desenho.ellipse([x, y, x + AVATAR, y + AVATAR], fill=SUPERFICIE)
    if not bruto:
        return
    try:
        foto = Image.open(BytesIO(bruto)).convert("RGB").resize((AVATAR, AVATAR))
    except Exception:
        return  # avatar ruim nao derruba o card
    # mascara em 4x pra borda nao serrilhar.
    mascara = Image.new("L", (AVATAR * 4, AVATAR * 4), 0)
    ImageDraw.Draw(mascara).ellipse([0, 0, AVATAR * 4, AVATAR * 4], fill=255)
    img.paste(foto, (x, y), mascara.resize((AVATAR, AVATAR), Image.LANCZOS))


def render_player(
    nivel: int,
    pos: int | None,
    xp: int,
    xp_prox: int,
    dima: int,
    amet: int,
    streak: int,
    feitas_hoje: int,
    especies: int,
    total_especies: int,
    nome: str = "",
    avatar: bytes | None = None,
) -> bytes:
    """card do player: avatar, nome, nivel, xp e a linha de stats."""
    try:
        img = Image.new("RGB", (LARGURA, ALTURA), BASE)
        desenho = ImageDraw.Draw(img)

        # fundo em degrade: base em cima, violeta soturno embaixo.
        for y in range(ALTURA):
            t = y / (ALTURA - 1)
            desenho.line(
                [(0, y), (LARGURA, y)],
                fill=tuple(int(BASE[i] + (FUNDO_BAIXO[i] - BASE[i]) * t) for i in range(3)),
            )
        desenho.rounded_rectangle([2, 2, LARGURA - 3, ALTURA - 3], 28, outline=BORDA, width=2)

        f_nome = ImageFont.load_default(size=46)
        f_nivel = ImageFont.load_default(size=28)
        f_linha = ImageFont.load_default(size=22)
        f_rotulo = ImageFont.load_default(size=18)
        f_num = ImageFont.load_default(size=34)

        # ─── topo: avatar + nome + nivel + xp ───
        _avatar(img, avatar, MARGEM, MARGEM)
        tx = MARGEM + AVATAR + 36
        largura_txt = LARGURA - MARGEM - tx

        nome_txt = _cortar(desenho, _seguro(nome) or "player", f_nome, largura_txt)
        desenho.text((tx, MARGEM + 6), nome_txt, font=f_nome, fill=TEXTO)

        desenho.text((tx, MARGEM + 66), f"NIVEL {nivel}", font=f_nivel, fill=VIOLETA_CLARO)
        if pos:
            rank = f"#{pos} no rank"
            comp = desenho.textlength(rank, font=f_nivel)
            desenho.text((LARGURA - MARGEM - comp, MARGEM + 66), rank, font=f_nivel, fill=TEXTO_APAGADO)

        fracao = max(0.0, min(1.0, xp / max(1, xp_prox)))
        by = MARGEM + 112
        desenho.rounded_rectangle([tx, by, LARGURA - MARGEM, by + 18], 9, fill=BORDA)
        cheio = int(largura_txt * fracao)
        if cheio >= 18:  # menor que a altura vira bolinha torta
            desenho.rounded_rectangle([tx, by, tx + cheio, by + 18], 9, fill=VIOLETA)
        desenho.text(
            (tx, by + 28),
            f"{xp}/{xp_prox} xp  -  {int(fracao * 100)}%",
            font=f_linha,
            fill=TEXTO_APAGADO,
        )

        # ─── linha de stats: 5 celulas ───
        celulas = [
            ("diamantes", str(dima), _losango, CIANO),
            ("ametistas", str(amet), _coracao, ROXO),
            ("streak", f"{streak}d", None, None),
            ("diarias", f"{feitas_hoje}/3", None, None),
            ("especies", f"{especies}/{total_especies}", None, None),
        ]
        gap = 14
        cel_w = (LARGURA - MARGEM * 2 - gap * (len(celulas) - 1)) // len(celulas)
        cel_h = 110
        gy = ALTURA - MARGEM - cel_h
        for i, (rotulo, valor, icone, cor) in enumerate(celulas):
            gx = MARGEM + i * (cel_w + gap)
            desenho.rounded_rectangle(
                [gx, gy, gx + cel_w, gy + cel_h], 16, fill=SUPERFICIE, outline=BORDA, width=1
            )
            desenho.text((gx + 18, gy + 16), rotulo.upper(), font=f_rotulo, fill=TEXTO_APAGADO)
            vx = gx + 18
            if icone:
                icone(desenho, vx + 11, gy + 70, 11, cor)
                vx += 32
            valor = _cortar(desenho, valor, f_num, gx + cel_w - 12 - vx)
            desenho.text((vx, gy + 52), valor, font=f_num, fill=TEXTO)

        saida = BytesIO()
        img.save(saida, format="PNG")
        return saida.getvalue()
    except PlayerCardError:
        raise
    except Exception as e:
        raise PlayerCardError(f"render quebrou: {e}") from e
