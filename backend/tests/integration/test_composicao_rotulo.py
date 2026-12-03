"""Cadastro do padrão oficial e efeito dele no rótulo (BR-014)."""
import pytest
from django.contrib.auth.models import User

from apps.fichas import servicos
from apps.fichas.models import Ficha, Ficha_Ingrediente, Ingrediente, Membro


@pytest.fixture
def membro(db):
    user = User.objects.create_user("laura", password="s3nh4-forte")
    return Membro.objects.create(
        usuario=user, nome="Laura", semestre="2024.1", email="l@x.com"
    )


@pytest.fixture
def logado(client, membro):
    client.force_login(membro.usuario)
    return client


@pytest.mark.parametrize("marcado", [False, True])
def test_cadastro_grava_o_campo(logado, membro, marcado):
    dados = {
        "autorIng": membro.pk, "nomeIng": "Chocolate", "composicao": "cacau e açúcar",
        "origemDosDados": "Marca X", "qtdeDoIngrediente": 100, "unidade": "g",
        "numRef": 0, "dataCriacao": "10/01/2025",
    }
    if marcado:
        dados["possuiPadraoOficial"] = "on"
    logado.post("/registrarIngrediente", dados)
    assert Ingrediente.objects.get(nomeIng="Chocolate").possuiPadraoOficial is marcado


@pytest.mark.parametrize("peso, padrao, aparece", [(10, True, False), (25, True, True), (10, False, True)])
def test_rotulo_na_tela(logado, membro, peso, padrao, aparece):
    ficha = Ficha.objects.create(
        autor=membro, cliente="C", nomeFicha="Bolo", pesoTotal=80, pesoPorcao=50, pesoAnvisa=50
    )
    for nome, gramas, composicao, flag in [
        ("farinha", 100 - peso, "", False),
        ("chocolate", peso, "cacau e açúcar", padrao),
    ]:
        ingrediente = Ingrediente.objects.create(
            autorIng=membro, nomeIng=nome, origemDosDados="X",
            composicao=composicao, possuiPadraoOficial=flag,
        )
        Ficha_Ingrediente.objects.create(
            ficha=ficha, ingrediente=ingrediente, pesoLiquido=gramas, nomeFantasia=nome
        )
    servicos.recalcular_tabela(ficha)

    resposta = logado.get(f"/fichaX/{ficha.pk}")
    texto = resposta.context["ordemIngredientes"]
    assert "chocolate" in texto
    assert ("(cacau e açúcar)" in texto) is aparece
