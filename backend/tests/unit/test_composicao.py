"""Testes unitários da omissão da composição de ingrediente composto (BR-014)."""
import pytest

from apps.fichas.dominio.rotulo import ordenar_ingredientes


def _item(nome, peso, composicao=None, padrao=False, ingrediente=None):
    return {
        "nomeFantasia": nome,
        "pesoLiquido": peso,
        "composicao": composicao,
        "possuiPadraoOficial": padrao,
        "ingredienteId": ingrediente,
    }


def _lista(peso_composto, padrao, base=100.0):
    itens = [
        _item("farinha", 100 - peso_composto),
        _item("chocolate", peso_composto, "cacau e açúcar", padrao),
    ]
    return ordenar_ingredientes(itens, base)


@pytest.mark.parametrize(
    "peso, padrao, aparece",
    [
        (10, True, False),
        (24.9, True, False),
        (25, True, True),
        (40, True, True),
        (10, False, True),
        (0.1, False, True),
        (40, False, True),
    ],
)
def test_composicao_conforme_peso_e_padrao_oficial(peso, padrao, aparece):
    texto = _lista(peso, padrao)
    assert "chocolate" in texto.lower()  # o nome nunca some
    assert ("(cacau e açúcar)" in texto) is aparece


def test_lista_completa_com_composicao_omitida():
    assert _lista(10, padrao=True) == "Farinha, chocolate."


def test_exatos_25_por_cento_com_erro_de_ponto_flutuante_aparece():
    pesos = [0.3, 0.09, 0.18, 0.63]  # 0,3 g em 1,2 g
    base = 0.0
    for peso in pesos:  # mesma soma do cálculo da ficha
        base += peso
    assert pesos[0] / base < 0.25  # a divisão binária fica um fio abaixo
    texto = ordenar_ingredientes([_item("molho", pesos[0], "tomate", True)], base)
    assert "(tomate)" in texto


@pytest.mark.parametrize("base", [0, 0.0, None])
def test_sem_peso_de_preparacao_a_regra_nao_se_aplica(base):
    assert "(cacau e açúcar)" in _lista(10, padrao=True, base=base)


@pytest.mark.parametrize("composicao", [None, ""])
def test_ingrediente_sem_composicao_nao_muda(composicao):
    itens = [_item("farinha", 90), _item("tomate", 10, composicao, True)]
    assert ordenar_ingredientes(itens, 100) == "Farinha, tomate."


def test_mesmo_ingrediente_em_duas_linhas_soma_os_pesos():
    itens = [
        _item("farinha", 60, ingrediente=1),
        _item("chocolate", 20, "cacau", True, ingrediente=2),
        _item("cobertura", 20, "cacau", True, ingrediente=2),
    ]
    assert ordenar_ingredientes(itens, 100).count("(cacau)") == 2


def test_ingredientes_diferentes_nao_somam():
    itens = [
        _item("farinha", 60, ingrediente=1),
        _item("chocolate", 20, "cacau", True, ingrediente=2),
        _item("geleia", 20, "morango", True, ingrediente=3),
    ]
    assert ordenar_ingredientes(itens, 100) == "Farinha, chocolate, geleia."
