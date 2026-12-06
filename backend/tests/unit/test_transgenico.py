"""Testes unitários da regra de transgênicos no rótulo (> 1% do pesoTotal)."""
from apps.fichas.dominio.rotulo import exibir_simbolo_transgenico


def test_transgenico_abaixo_de_1_por_cento():
    assert exibir_simbolo_transgenico([0.5], peso_total=100.0) is False


def test_transgenico_exatamente_1_por_cento_nao_exibe():
    assert exibir_simbolo_transgenico([1.0], peso_total=100.0) is False
    # Soma de múltiplos itens dando exatamente 1% (0.1 + 0.2 = 0.3 em 30 g)
    assert exibir_simbolo_transgenico([0.1, 0.2], peso_total=30.0) is False


def test_transgenico_acima_de_1_por_cento_exibe():
    assert exibir_simbolo_transgenico([1.1], peso_total=100.0) is True


def test_transgenico_soma_de_varios_ingredientes_passa_de_1_por_cento():
    # Cada ingrediente isolado tem 0.6% (<= 1%), mas somados dão 1.2% (> 1%)
    assert exibir_simbolo_transgenico([0.6, 0.6], peso_total=100.0) is True


def test_transgenico_peso_total_invalido_ou_zero():
    assert exibir_simbolo_transgenico([5.0], peso_total=0) is False
    assert exibir_simbolo_transgenico([5.0], peso_total=None) is False
