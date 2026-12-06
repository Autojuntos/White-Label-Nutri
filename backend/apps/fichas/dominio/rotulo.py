"""Montagem do rótulo ANVISA (BR-009..BR-014, BR-030).

Transforma os valores gravados na Tabela nas linhas exibidas no rótulo: ordem,
indentação, formatação numérica, %VD, lupas de advertência e lista de
ingredientes. O formato é regulado (RDC 429/2020 e IN 75/2020) e não é
personalizável por instância — ver docs/REGRAS_DE_NEGOCIO.md. A montagem é
conferida contra 1.557 rótulos reais em tests/unit/test_paridade_rotulo.py.
"""

import math
from dataclasses import dataclass


from apps.fichas.dominio.nutrientes import ORDEM_ROTULO

# BR-030 — linhas exibidas com recuo
INDENTADOS = [
    "Açúcares totais", "Açúcares adicionados", "Gorduras Saturadas",
    "Gorduras Trans", "Gorduras monosaturadas", "Gorduras polissaturadas",
    "Colesterol",
]


def tira_zero(valor):
    """BR-013: inteiro sem ',0'; decimal com vírgula."""
    if valor is None:
        return valor
    if valor == int(valor):
        return int(valor)
    return str(valor).replace(".", ",")


def calcular_num_porcoes(peso_porcao, peso_anvisa) -> str:
    """BR-011: '10 porções' | 'Cerca de 7 porções' | '1 e 1/2 porções' | '3/4 porção'."""
    if not peso_porcao or not peso_anvisa:
        return "0 porções"

    porcoes = peso_porcao / peso_anvisa

    def plural_com_contagem(valor):
        inteiro = round(valor)
        return f"{inteiro} {'porção' if inteiro == 1 else 'porções'}"

    if abs(porcoes - round(porcoes)) < 0.001:
        return plural_com_contagem(porcoes)
    if porcoes > 3:
        return f"Cerca de {plural_com_contagem(porcoes)}"

    quartos = round(porcoes * 4)
    inteiro, resto = divmod(quartos, 4)
    fracoes = {1: "1/4", 2: "1/2", 3: "3/4"}
    if resto == 0:
        return plural_com_contagem(inteiro)
    if inteiro == 0:
        return f"{fracoes[resto]} porção"
    return f"{inteiro} e {fracoes[resto]} porções"


def peso_anvisa_sem_zero(peso_anvisa, peso_porcao):
    """Peso da porção exibido no cabeçalho; peso ausente vira 0 (nunca falha)."""
    peso = peso_anvisa or peso_porcao
    return tira_zero(int(peso)) if peso else 0


def num_porcoes_exibicao(peso_porcao, peso_anvisa) -> int:
    """BR-010 recalculado na exibição (fichas antigas têm valor defasado gravado)."""
    if peso_porcao and peso_anvisa:
        return int(peso_porcao / peso_anvisa)
    return 0


def nutrientes_altos(acucaresadd_100g, gord_sat_100g, sodio_100g) -> list[str]:
    """BR-012 — limiares de 'ALTO EM' para alimentos sólidos (RDC 429/2020)."""
    altos = []
    if (acucaresadd_100g or 0) >= 15:
        altos.append("acucares")
    if (gord_sat_100g or 0) >= 6:
        altos.append("gorduras_saturadas")
    if (sodio_100g or 0) >= 600:
        altos.append("sodio")
    return altos


def combinacao_lupa(altos: list[str]) -> str | None:
    """Nome canônico da combinação de lupas (None = sem lupa)."""
    a = "acucares" in altos
    g = "gorduras_saturadas" in altos
    s = "sodio" in altos
    if a and g and s:
        return "acucares+gorduras+sodio"
    if a and g:
        return "acucares+gorduras"
    if a and s:
        return "acucares+sodio"
    if g and s:
        return "gorduras+sodio"
    if a:
        return "acucares"
    if g:
        return "gorduras"
    if s:
        return "sodio"
    return None


@dataclass
class ValoresNutriente:
    arred: float
    vd: int | None
    unidade: str
    por_100g: float
    mostrar: bool


def montar_linhas(
    valores: dict[str, ValoresNutriente],
    extras: list[tuple[str, float, int | None]] | None = None,
) -> list[list]:
    """Linhas da tabela final na ordem e no formato do rótulo ANVISA.

    Formato: [rótulo, valor porção formatado, %VD, unidade, valor 100 g formatado];
    linhas de nutrientes extras têm 3 posições: [nome, quantidade, %VD].
    """
    linhas: list[list] = []
    vd_trans = 0  # BR-009: gorduras trans sem %VD

    # BR-030: o rótulo só exibe kcal; o "mostrar" do kJ não esconde a linha
    # (antes escondia, e desmarcar kJ sumia com o valor energético, que é obrigatório).
    kcal = valores.get("energiakcal")
    if kcal and kcal.mostrar:
        linhas.append(
            ["Valor energético", str(tira_zero(kcal.arred)), kcal.vd,
             kcal.unidade, round(kcal.por_100g)]
        )

    for n in ORDEM_ROTULO:
        if n.chave == "energiakcal":
            continue  # já tratada acima (linha conjunta kcal/kJ)
        v = valores.get(n.chave)
        if not v or not v.mostrar:
            continue
        if n.vd_em_branco:
            vd = ""  # BR-009: açúcares totais sem VDR definido
        elif n.chave == "gordTrans":
            vd = vd_trans
        else:
            vd = v.vd
        linhas.append([n.rotulo, tira_zero(v.arred), vd, v.unidade, round(v.por_100g, 1)])

    for nome, qtde_arred, qtde_vd in extras or []:
        linhas.append([nome, tira_zero(qtde_arred), qtde_vd])

    # BR-013: coluna "por 100 g" recebe a mesma limpeza (inteiro sem ',0')
    for linha in linhas:
        if len(linha) > 4:
            linha[4] = tira_zero(linha[4])
    return linhas


percentual_omissivel = 0.25
base_composicao_omissivel = "pesoLiquidoPreparacao"


def pode_omitir_composicao(
    peso: float | None, peso_base: float | None, possui_padrao_oficial: bool
) -> bool:
    """True só para ingrediente com padrão oficial e abaixo do limite."""
    if not possui_padrao_oficial or not peso_base or peso_base <= 0:
        return False
    proporcao = (peso or 0) / peso_base
    return proporcao < percentual_omissivel and not math.isclose(
        proporcao, percentual_omissivel, rel_tol=1e-9
    )


def ordenar_ingredientes(itens: list[dict], peso_base: float | None = None) -> str:
    """BR-014: nomes fantasia por peso líquido decrescente, com composição."""
    pesos_por_ingrediente: dict = {}
    for item in itens:
        chave = item.get("ingredienteId")
        if chave is not None:
            peso = item.get("pesoLiquido") or 0
            pesos_por_ingrediente[chave] = pesos_por_ingrediente.get(chave, 0) + peso

    ordenados = sorted(itens, key=lambda item: -(item.get("pesoLiquido") or 0))
    partes = []
    for item in ordenados:
        composicao = item.get("composicao")
        if composicao and not pode_omitir_composicao(
            pesos_por_ingrediente.get(item.get("ingredienteId"), item.get("pesoLiquido")),
            peso_base,
            item.get("possuiPadraoOficial", False),
        ):
            partes.append(f"{item['nomeFantasia']} ({composicao})")
        else:
            partes.append(f"{item['nomeFantasia']}")
    texto = ", ".join(partes) + "."
    return texto.capitalize()


def texto_alergicos(informacoes: str | None) -> str:
    """Texto da linha de alérgicos: em maiúsculas, com um único "ALÉRGICOS:".

    Muita ficha já tem o prefixo digitado no campo; antes saía "ALÉRGICOS: ALÉRGICOS:".
    """
    texto = (informacoes or "").strip().upper()
    if not texto:
        return ""
    while texto.startswith("ALÉRGICOS:") or texto.startswith("ALERGICOS:"):
        texto = texto[len("ALÉRGICOS:"):].strip()
    return f"ALÉRGICOS: {texto}" if texto else ""


# Limite e base isolados em um único ponto para facilitar ajustes futuros pela NutriJR.
LIMITE_TRANSGENICO = 0.01  # 1%
BASE_TRANSGENICO = "pesoTotal"


def exibir_simbolo_transgenico(
    pesos_transgenicos: list[float], peso_total: float | None
) -> bool:
    """Retorna True se a soma dos ingredientes transgênicos passar de 1% do pesoTotal."""
    if not peso_total or peso_total <= 0:
        return False
    soma = sum(peso or 0 for peso in pesos_transgenicos)
    proporcao = soma / peso_total
    return proporcao > LIMITE_TRANSGENICO and not math.isclose(
        proporcao, LIMITE_TRANSGENICO, rel_tol=1e-9, abs_tol=1e-12
    )

# --- Frase do transgênico (Decreto 4.680/2003, art. 2º, §1º) ---------
# Único ponto do código onde as 3 frases são escritas. Para trocar o texto,
# edite só este bloco. "{nome}" é preenchido pelo sistema.
FRASE_PRODUTO = "produto"
FRASE_INGREDIENTES = "ingredientes"
FRASE_DERIVADO = "derivado"

# (valor gravado na ficha, texto mostrado no seletor)
TIPOS_FRASE_TRANSGENICO = [
    (FRASE_PRODUTO, "(nome do produto) transgênico"),
    (FRASE_INGREDIENTES, "contém (nome do ingrediente ou ingredientes) transgênico(s)"),
    (FRASE_DERIVADO, "produto produzido a partir de (nome do produto) transgênico"),
]

_MODELO_PRODUTO = "{nome} transgênico"
_MODELO_INGREDIENTE_UM = "contém {nome} transgênico"
_MODELO_INGREDIENTES_VARIOS = "contém {nome} transgênicos"
_MODELO_DERIVADO = "produto produzido a partir de {nome} transgênico"

_TIPOS_VALIDOS = {valor for valor, _ in TIPOS_FRASE_TRANSGENICO}


def _lista_em_portugues(nomes: list[str]) -> str:
    """['A'] -> 'A'; ['A', 'B'] -> 'A e B'; ['A', 'B', 'C'] -> 'A, B e C'."""
    if len(nomes) <= 1:
        return "".join(nomes)
    return ", ".join(nomes[:-1]) + " e " + nomes[-1]


def montar_frase_transgenico(
    tipo: str, nome_produto: str | None, nomes_ingredientes: list[str]
) -> str:
    """Texto sugerido para a frase do transgênico.

    nome_produto: nome da ficha. nomes_ingredientes: nome (sem marca nem fonte)
    dos ingredientes marcados como transgênicos. Devolve "" quando falta o dado
    que a frase pede. A pessoa pode editar o texto depois.
    """
    if tipo not in _TIPOS_VALIDOS:
        raise ValueError(f"Tipo de frase transgênica desconhecido: {tipo!r}")

    if tipo in (FRASE_PRODUTO, FRASE_DERIVADO):
        produto = (nome_produto or "").strip()
        if not produto:
            return ""
        modelo = _MODELO_PRODUTO if tipo == FRASE_PRODUTO else _MODELO_DERIVADO
        return modelo.format(nome=produto)

    nomes = []
    for nome in nomes_ingredientes or []:
        nome = (nome or "").strip()
        if nome and nome not in nomes:  # sem repetir, mantendo a ordem
            nomes.append(nome)
    if not nomes:
        return ""
    modelo = _MODELO_INGREDIENTE_UM if len(nomes) == 1 else _MODELO_INGREDIENTES_VARIOS
    return modelo.format(nome=_lista_em_portugues(nomes))


def frase_transgenico_a_gravar(
    tipo: str | None, texto: str | None, exibir_simbolo: bool
) -> tuple[str, str]:
    """(tipo, texto) que vai para a ficha. Ficha sem transgênico acima de 1% não tem frase."""
    if not exibir_simbolo:
        return "", ""
    texto = (texto or "").strip()
    if not tipo or not texto:
        return "", ""
    if tipo not in _TIPOS_VALIDOS:
        raise ValueError(f"Tipo de frase transgênica desconhecido: {tipo!r}")
    return tipo, texto