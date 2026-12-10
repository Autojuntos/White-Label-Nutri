"""Lista de densidades (g/mL) para escolher no cadastro de ingrediente em mL."""

import pytest
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.urls import reverse

from apps.fichas.forms import DensidadeForm
from apps.fichas.models import Densidade, Ingrediente, Membro

pytestmark = pytest.mark.django_db


@pytest.fixture
def membro_logado(client):
    usuario = User.objects.create_user("teste", password="senha-de-teste-123")
    membro = Membro.objects.create(
        usuario=usuario, nome="teste", semestre="2026.2", email="teste@exemplo.com"
    )
    client.force_login(usuario)
    return membro


def _dados_ingrediente_ml(membro, **extra):
    dados = {
        "autorIng": membro.pk,
        "nomeIng": "Óleo teste",
        "origemDosDados": "Marca Teste",
        "qtdeDoIngrediente": "100",
        "unidade": "mL",
        "densidade": "0.92",
        "dataCriacao": "2026-12-10",
    }
    dados.update(extra)
    return dados


# --- validação do valor ------------------------------------------------------

@pytest.mark.parametrize("valor", ["0", "-1", "-0.5"])
def test_valor_precisa_ser_maior_que_zero(valor):
    form = DensidadeForm({"nome": "Óleo de soja", "valor": valor})
    assert not form.is_valid()
    assert "valor" in form.errors


def test_densidade_valida():
    assert DensidadeForm({"nome": "Óleo de soja", "valor": "0.92"}).is_valid()


# --- cadastro, edição e exclusão ---------------------------------------------

def test_cadastra_densidade(client, membro_logado):
    resposta = client.post(reverse("registrarDensidade"), {"nome": "Óleo de soja", "valor": "0.92"})
    assert resposta.status_code == 302
    densidade = Densidade.objects.get()
    assert densidade.nome == "Óleo de soja"
    assert densidade.valor == pytest.approx(0.92)


def test_valor_invalido_nao_salva(client, membro_logado):
    resposta = client.post(reverse("registrarDensidade"), {"nome": "Óleo de soja", "valor": "0"})
    assert resposta.status_code == 200  # volta ao formulário com o erro
    assert Densidade.objects.count() == 0


def test_edita_densidade(client, membro_logado):
    densidade = Densidade.objects.create(nome="Leite", valor=1.03)
    resposta = client.post(
        reverse("editarDensidade", args=[densidade.pk]),
        {"nome": "Leite integral", "valor": "1.032"},
    )
    assert resposta.status_code == 302
    densidade.refresh_from_db()
    assert densidade.nome == "Leite integral"
    assert densidade.valor == pytest.approx(1.032)


def test_apaga_densidade(client, membro_logado):
    densidade = Densidade.objects.create(nome="Leite", valor=1.03)
    resposta = client.post(reverse("deletarDensidade", args=[densidade.pk]))
    assert resposta.status_code == 302
    assert not Densidade.objects.filter(pk=densidade.pk).exists()


def test_apagar_exige_post(client, membro_logado):
    densidade = Densidade.objects.create(nome="Leite", valor=1.03)
    resposta = client.get(reverse("deletarDensidade", args=[densidade.pk]))
    assert resposta.status_code == 405
    assert Densidade.objects.filter(pk=densidade.pk).exists()


def test_sem_login_vai_para_a_tela_de_entrada(client):
    resposta = client.get(reverse("listaDensidades"))
    assert resposta.status_code == 302


def test_lista_mostra_as_densidades(client, membro_logado):
    for nome, valor in [("Água", 1.0), ("Leite", 1.03), ("Óleo de soja", 0.92)]:
        Densidade.objects.create(nome=nome, valor=valor)
    html = client.get(reverse("listaDensidades")).content.decode()
    assert "Água" in html and "Leite" in html and "Óleo de soja" in html


# --- nome repetido: avisa, sem bloquear --------------------------------------

def test_nome_repetido_avisa_sem_bloquear(client, membro_logado):
    Densidade.objects.create(nome="Leite", valor=1.03)
    resposta = client.post(reverse("registrarDensidade"), {"nome": "leite", "valor": "1.02"})
    assert resposta.status_code == 302
    assert Densidade.objects.count() == 2
    textos = [str(mensagem) for mensagem in get_messages(resposta.wsgi_request)]
    assert any("Já existe" in texto for texto in textos)


# --- cadastro de ingrediente em mL -------------------------------------------

def test_cadastro_de_ingrediente_oferece_a_lista_com_valor_com_ponto(client, membro_logado):
    Densidade.objects.create(nome="Óleo de soja", valor=0.92)
    html = client.get(reverse("registrarIngrediente")).content.decode()
    assert "Óleo de soja" in html
    assert 'value="0.92"' in html  # com ponto, para o campo numérico aceitar


def test_ingrediente_em_ml_salva_a_densidade_escolhida(client, membro_logado):
    resposta = client.post(reverse("registrarIngrediente"), _dados_ingrediente_ml(membro_logado))
    assert resposta.status_code == 302
    ingrediente = Ingrediente.objects.get()
    assert ingrediente.unidade == Ingrediente.UNIDADE_ML
    assert ingrediente.densidade == pytest.approx(0.92)


def test_apagar_da_lista_nao_altera_ingrediente_existente(client, membro_logado):
    densidade = Densidade.objects.create(nome="Óleo de soja", valor=0.92)
    ingrediente = Ingrediente.objects.create(
        autorIng=membro_logado,
        nomeIng="Óleo teste",
        origemDosDados="Marca Teste",
        unidade=Ingrediente.UNIDADE_ML,
        densidade=0.92,
        qtdeDoIngrediente=92.0,
    )
    client.post(reverse("deletarDensidade", args=[densidade.pk]))
    ingrediente.refresh_from_db()
    assert not Densidade.objects.filter(pk=densidade.pk).exists()
    assert ingrediente.densidade == pytest.approx(0.92)
    assert ingrediente.qtdeDoIngrediente == pytest.approx(92.0)
    assert ingrediente.unidade == Ingrediente.UNIDADE_ML
