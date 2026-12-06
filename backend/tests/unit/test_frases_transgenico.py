"""Frase do transgênico junto ao símbolo "T" (Decreto 4.680/2003, art. 2º, §1º)."""

import pytest

from apps.fichas.dominio.rotulo import (
    FRASE_DERIVADO,
    FRASE_INGREDIENTES,
    FRASE_PRODUTO,
    TIPOS_FRASE_TRANSGENICO,
    exibir_simbolo_transgenico,
    frase_transgenico_a_gravar,
    montar_frase_transgenico,
)


def test_seletor_tem_as_tres_frases():
    assert [valor for valor, _ in TIPOS_FRASE_TRANSGENICO] == [
        FRASE_PRODUTO, FRASE_INGREDIENTES, FRASE_DERIVADO,
    ]


def test_frase_com_nome_do_produto():
    assert montar_frase_transgenico(FRASE_PRODUTO, "Barra de Soja", []) == "Barra de Soja transgênico"


def test_frase_derivado_usa_nome_do_produto():
    texto = montar_frase_transgenico(FRASE_DERIVADO, "Óleo de Soja", [])
    assert texto == "produto produzido a partir de Óleo de Soja transgênico"


def test_frase_com_um_ingrediente():
    assert montar_frase_transgenico(FRASE_INGREDIENTES, "Barra", ["Soja"]) == "contém Soja transgênico"


def test_frase_com_dois_ingredientes():
    texto = montar_frase_transgenico(FRASE_INGREDIENTES, "Barra", ["Soja", "Milho"])
    assert texto == "contém Soja e Milho transgênicos"


def test_frase_com_varios_ingredientes():
    texto = montar_frase_transgenico(FRASE_INGREDIENTES, "Barra", ["Soja", "Milho", "Algodão"])
    assert texto == "contém Soja, Milho e Algodão transgênicos"


def test_ingrediente_repetido_aparece_uma_vez():
    texto = montar_frase_transgenico(FRASE_INGREDIENTES, "Barra", ["Soja", "Soja"])
    assert texto == "contém Soja transgênico"


def test_frase_vazia_quando_falta_o_dado():
    assert montar_frase_transgenico(FRASE_INGREDIENTES, "Barra", []) == ""
    assert montar_frase_transgenico(FRASE_PRODUTO, "  ", ["Soja"]) == ""
    assert montar_frase_transgenico(FRASE_PRODUTO, None, []) == ""


def test_tipo_desconhecido_gera_erro():
    with pytest.raises(ValueError):
        montar_frase_transgenico("inventado", "Barra", ["Soja"])


def test_texto_editado_e_gravado_como_a_pessoa_deixou():
    texto_editado = "contém soja transgênica (lote 7)"
    tipo, texto = frase_transgenico_a_gravar(FRASE_INGREDIENTES, f"  {texto_editado} ", True)
    assert (tipo, texto) == (FRASE_INGREDIENTES, texto_editado)


def test_ficha_sem_transgenico_acima_de_1_porcento_nao_tem_frase():
    # 1 g de 100 g é exatamente 1%: não passa do limite, então o símbolo não aparece
    exibir = exibir_simbolo_transgenico([1.0], 100.0)
    assert exibir is False
    assert frase_transgenico_a_gravar(FRASE_PRODUTO, "Barra transgênico", exibir) == ("", "")


def test_ficha_acima_de_1_porcento_mantem_a_frase():
    exibir = exibir_simbolo_transgenico([1.5], 100.0)
    assert exibir is True
    assert frase_transgenico_a_gravar(FRASE_PRODUTO, "Barra transgênico", exibir) == (
        FRASE_PRODUTO, "Barra transgênico",
    )


def test_sem_tipo_ou_sem_texto_nao_grava_frase():
    assert frase_transgenico_a_gravar("", "algo", True) == ("", "")
    assert frase_transgenico_a_gravar(FRASE_PRODUTO, "   ", True) == ("", "")


def test_gravar_com_tipo_desconhecido_gera_erro():
    with pytest.raises(ValueError):
        frase_transgenico_a_gravar("inventado", "texto", True)
