"""Formulário da frase do transgênico (etapa 3 da ficha)."""

import pytest

from apps.fichas.forms import FormFraseTransgenico
from apps.fichas.models import Ficha

pytestmark = pytest.mark.django_db


def _form(dados, exibir):
    return FormFraseTransgenico(dados, instance=Ficha(), exibir=exibir)


def test_guarda_a_frase_escolhida_e_o_texto_final():
    form = _form(
        {"fraseTransgenico": "produto", "textoTransgenico": "Barra de Soja transgênico"},
        exibir=True,
    )
    assert form.is_valid()
    assert form.cleaned_data["fraseTransgenico"] == "produto"
    assert form.cleaned_data["textoTransgenico"] == "Barra de Soja transgênico"


def test_texto_editado_pela_pessoa_e_mantido():
    form = _form(
        {"fraseTransgenico": "ingredientes", "textoTransgenico": "contém soja transgênica (lote 7)"},
        exibir=True,
    )
    assert form.is_valid()
    assert form.cleaned_data["textoTransgenico"] == "contém soja transgênica (lote 7)"


def test_ficha_sem_transgenico_acima_de_1_porcento_nao_guarda_frase():
    form = _form(
        {"fraseTransgenico": "produto", "textoTransgenico": "Barra transgênico"},
        exibir=False,
    )
    assert form.is_valid()
    assert form.cleaned_data["fraseTransgenico"] == ""
    assert form.cleaned_data["textoTransgenico"] == ""


def test_frase_escolhida_sem_texto_gera_erro():
    form = _form({"fraseTransgenico": "produto", "textoTransgenico": "  "}, exibir=True)
    assert not form.is_valid()
    assert "textoTransgenico" in form.errors


def test_sem_escolher_frase_a_ficha_fica_sem_frase():
    form = _form({"fraseTransgenico": "", "textoTransgenico": ""}, exibir=True)
    assert form.is_valid()
    assert form.cleaned_data["fraseTransgenico"] == ""
    assert form.cleaned_data["textoTransgenico"] == ""


def test_tipo_de_frase_invalido_gera_erro():
    form = _form({"fraseTransgenico": "inventado", "textoTransgenico": "x"}, exibir=True)
    assert not form.is_valid()
    assert "fraseTransgenico" in form.errors
