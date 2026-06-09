"""
Mission Control AI — Soluções em Energias Renováveis e Sustentáveis (SERS)
Monitoramento do sistema energético de uma missão espacial experimental.

O sistema simula a operação dos painéis solares e da bateria da nave ao longo
dos mesmos 6 ciclos de monitoramento descritos no case norteador (CLAUDE.md §4),
aplicando conceitos de energia, potência, eficiência de conversão fotovoltaica
e sustentabilidade para gerar alertas e decisões automatizadas.

Conceitos físicos aplicados:
  - Potência gerada pelos painéis solares:  P = G x A x eta
      G   = irradiância solar incidente (W/m²)
      A   = área total dos painéis fotovoltaicos (m²)
      eta = eficiência de conversão dos painéis (%)
  - Balanço energético do ciclo:  B = P_gerada - P_consumida (W)
  - Índice de cobertura renovável: percentual do consumo da nave suprido
    diretamente pela geração solar no ciclo.

Conformidade com docs/GS2026.1 - SERS.txt (REQUISITOS TÉCNICOS MÍNIMOS):
  - Monitoramento de dados simulados ......... dados_energia / exibir_status_ciclo
    (incluindo temperatura, comunicação, energia e status dos módulos)
  - Geração de alertas ........................ gerar_alertas_energeticos
    (inclui alerta de tendência integrado ao relatório final)
  - Tomada de decisão básica .................. tomar_decisao_automatizada
  - Visualização dos dados .................... desenhar_barra / gerar_relatorio_final
                                               / gerar_graficos (seção 9)
  - Persistência dos dados .................... exportar_relatorio_csv (seção 10)
  - Inteligência artificial introdutória ...... prever_proximo_ciclo (seção 8)
    (regressão linear simples sobre balanços e bateria para estimativa do ciclo N+1)
"""

import csv
import os
import sys

try:
    import matplotlib.pyplot as plt
    MATPLOTLIB_DISPONIVEL = True
except ImportError:
    MATPLOTLIB_DISPONIVEL = False

# Garante acentuação correta no console do Windows (cp1252 por padrão).
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------
# 1) Identificação da equipe (mesma identificação usada nas demais entregas)
# ---------------------------------------------------------------------------
NOME_MISSAO = "Mission Control AI"
NOME_EQUIPE = "GTG Solutions"
INTEGRANTES = [
    "RM: 569074 - Gabriel Fagundes",
    "RM: 572840 - Glauco Kelly",
    "RM: 569073 - Thiago Renatino",
]

# ---------------------------------------------------------------------------
# 2) Constantes do sistema fotovoltaico da nave
# ---------------------------------------------------------------------------
AREA_PAINEIS_M2 = 40.0          # área total dos painéis solares (m²)
EFICIENCIA_NOMINAL = 22.0       # eficiência de conversão dos painéis em condição ideal (%)
CAPACIDADE_BATERIA_WH = 18000   # capacidade total de armazenamento da bateria (Wh)
DURACAO_CICLO_H = 1.5           # duração simulada de cada ciclo de monitoramento (h)

# Distribuição do consumo elétrico entre os módulos da nave (soma = 100%)
PROPORCAO_CONSUMO_MODULOS = {
    "Suporte à vida": 0.30,
    "Comunicação": 0.15,
    "Propulsão / Atitude": 0.20,
    "Instrumentação científica": 0.20,
    "Sistemas térmicos": 0.15,
}

# Prioridade operacional de cada módulo (1 = mais essencial).
# Em situações de déficit energético, os módulos de maior número são
# os primeiros a receber restrições ou serem desligados.
PRIORIDADE_MODULOS = {
    "Suporte à vida": 1,
    "Comunicação": 2,
    "Propulsão / Atitude": 3,
    "Instrumentação científica": 4,
    "Sistemas térmicos": 4,
}

# ---------------------------------------------------------------------------
# 3) Dados simulados do sistema energético (um registro por ciclo)
#    Estrutura: [irradiância solar (W/m²), eficiência dos painéis (%),
#                consumo total dos módulos (W), nível de bateria (%),
#                temperatura interna (°C), sinal de comunicação (%)]
#
#    Os valores de irradiância, eficiência, consumo e bateria acompanham
#    a narrativa do case norteador. Os valores de temperatura e comunicação
#    são idênticos aos de `dados_missao` no script Python (CLAUDE.md §4),
#    garantindo coerência narrativa entre as disciplinas.
# ---------------------------------------------------------------------------
dados_energia = [
    [1361, 22.0, 3200, 88, 24, 92],  # Ciclo 1 — Início da missão: painéis a pleno desempenho
    [1190, 21.0, 3450, 72, 27, 80],  # Ciclo 2 — Estabilização: leve perda de incidência solar
    [940,  19.0, 3700, 58, 31, 65],  # Ciclo 3 — Queda parcial de comunicação: orientação subótima
    [610,  16.0, 4100, 38, 36, 42],  # Ciclo 4 — Alerta de energia: painéis parcialmente sombreados
    [305,  13.0, 4400, 19, 39, 28],  # Ciclo 5 — Risco operacional: avaria estrutural nos painéis
    [880,  18.0, 3650, 32, 34, 55],  # Ciclo 6 — Tentativa de recuperação: reorientação parcial
]

AREAS_MONITORADAS = ["temperatura", "comunicacao", "irradiancia", "eficiencia", "consumo", "bateria"]


# ---------------------------------------------------------------------------
# 4) Funções de cálculo físico-energético
# ---------------------------------------------------------------------------
def calcular_geracao_solar(irradiancia: float, area: float, eficiencia: float) -> float:
    """Aplica P = G x A x eta e retorna a potência gerada pelos painéis (W)."""
    return irradiancia * area * (eficiencia / 100)


def calcular_balanco_energetico(geracao: float, consumo: float) -> float:
    """Retorna o saldo de potência do ciclo (W): positivo = superávit, negativo = déficit."""
    return geracao - consumo


def calcular_indice_cobertura_renovavel(geracao: float, consumo: float) -> float:
    """Retorna o percentual do consumo da nave coberto diretamente pela geração solar."""
    if consumo <= 0:
        return 100.0
    return min(100.0, (geracao / consumo) * 100)


def detalhar_consumo_por_modulo(consumo_total: float) -> dict:
    """Distribui o consumo total (W) entre os módulos da nave conforme as proporções definidas."""
    return {modulo: consumo_total * proporcao for modulo, proporcao in PROPORCAO_CONSUMO_MODULOS.items()}


# ---------------------------------------------------------------------------
# 5) Funções de análise e classificação (NORMAL / ATENÇÃO / CRÍTICO)
# ---------------------------------------------------------------------------
def analisar_temperatura(valor: float) -> tuple[str, str]:
    """Classifica a temperatura interna da nave conforme as faixas do case norteador."""
    if valor > 35:
        return "CRÍTICO", "Temperatura interna crítica — risco de dano térmico aos componentes"
    elif valor >= 30:
        return "ATENÇÃO", "Temperatura elevada — monitorar dissipação de calor"
    else:
        return "NORMAL", "Temperatura interna dentro do intervalo operacional"


def analisar_comunicacao(percentual: float) -> tuple[str, str]:
    """Classifica o sinal de comunicação com a base em terra."""
    if percentual < 30:
        return "CRÍTICO", "Falha severa de comunicação — risco de perda total do link"
    elif percentual < 60:
        return "ATENÇÃO", "Sinal de comunicação degradado — verificar antenas e orientação"
    else:
        return "NORMAL", "Comunicação estável com a base"


def analisar_bateria(percentual: float) -> tuple[str, str]:
    """Classifica o nível de carga da bateria e retorna (classificação, mensagem)."""
    if percentual < 20:
        return "CRÍTICO", "Bateria em nível crítico — autonomia comprometida"
    elif percentual < 40:
        return "ATENÇÃO", "Bateria abaixo do recomendado — priorizar recarga"
    else:
        return "NORMAL", "Nível de carga estável"


def analisar_eficiencia_paineis(eficiencia: float) -> tuple[str, str]:
    """Classifica a eficiência de conversão dos painéis solares no ciclo."""
    if eficiencia < 15:
        return "CRÍTICO", "Eficiência muito abaixo do nominal — possível avaria estrutural"
    elif eficiencia < EFICIENCIA_NOMINAL - 1:
        return "ATENÇÃO", "Eficiência reduzida — sugestão de limpeza/reorientação dos painéis"
    else:
        return "NORMAL", "Painéis operando próximo da eficiência nominal"


def analisar_balanco_energetico(balanco: float) -> tuple[str, str]:
    """Classifica o saldo de potência (geração - consumo) do ciclo."""
    if balanco <= -1500:
        return "CRÍTICO", "Déficit energético severo — consumo muito acima da geração"
    elif balanco < 0:
        return "ATENÇÃO", "Déficit energético leve — geração abaixo do consumo"
    else:
        return "NORMAL", "Superávit energético — geração cobre o consumo da nave"


# ---------------------------------------------------------------------------
# 6) Geração de alertas e tomada de decisão automatizada
# ---------------------------------------------------------------------------
def classificar_modulos(status_balanco: str, status_bateria: str) -> dict:
    """
    Classifica o status operacional (NORMAL / ATENÇÃO / CRÍTICO) de cada módulo
    da nave com base na severidade do déficit energético.

    Módulos de menor prioridade (instrumentação, sistemas térmicos) recebem
    restrições primeiro; módulos essenciais (suporte à vida, comunicação)
    só são afetados em situações de emergência total.

    Returns:
        Dict {nome_módulo: (classificação, mensagem)}
    """
    resultado = {}
    for modulo, prioridade in PRIORIDADE_MODULOS.items():
        if status_balanco == "CRÍTICO" or status_bateria == "CRÍTICO":
            if prioridade >= 4:
                classificacao = ("CRÍTICO", "Candidato a desligamento — preservar energia para módulos essenciais")
            elif prioridade == 3:
                classificacao = ("ATENÇÃO", "Reduzir operação — déficit energético severo detectado")
            else:
                classificacao = ("NORMAL", "Módulo essencial — mantido em operação prioritária")
        elif status_balanco == "ATENÇÃO" or status_bateria == "ATENÇÃO":
            if prioridade >= 4:
                classificacao = ("ATENÇÃO", "Monitorar consumo — considerar redução de operação")
            else:
                classificacao = ("NORMAL", "Operação dentro dos parâmetros")
        else:
            classificacao = ("NORMAL", "Operação dentro dos parâmetros")
        resultado[modulo] = classificacao
    return resultado


def gerar_alertas_energeticos(
    status_bateria: str,
    status_eficiencia: str,
    status_balanco: str,
    status_temperatura: str,
    status_comunicacao: str,
) -> list:
    """Constrói a lista de alertas automáticos do ciclo a partir das classificações dos sensores."""
    alertas = []

    if status_temperatura == "CRÍTICO":
        alertas.append("[ALERTA CRÍTICO] Temperatura interna crítica — risco de dano térmico aos sistemas")
    elif status_temperatura == "ATENÇÃO":
        alertas.append("[ALERTA] Temperatura elevada — verificar dissipação de calor dos módulos")

    if status_comunicacao == "CRÍTICO":
        alertas.append("[ALERTA CRÍTICO] Falha severa de comunicação — link com a base em risco")
    elif status_comunicacao == "ATENÇÃO":
        alertas.append("[ALERTA] Sinal de comunicação degradado — verificar antenas")

    if status_bateria == "CRÍTICO":
        alertas.append("[ALERTA CRÍTICO] Bateria em nível crítico — risco de perda de sistemas essenciais")
    elif status_bateria == "ATENÇÃO":
        alertas.append("[ALERTA] Bateria abaixo do recomendado — iniciar plano de recarga")

    if status_eficiencia == "CRÍTICO":
        alertas.append("[ALERTA CRÍTICO] Eficiência dos painéis solares em colapso — inspecionar estrutura")
    elif status_eficiencia == "ATENÇÃO":
        alertas.append("[ALERTA] Queda de eficiência dos painéis solares — possível sujeira/sombreamento")

    if status_balanco == "CRÍTICO":
        alertas.append("[ALERTA CRÍTICO] Déficit energético severo — consumo superando muito a geração")
    elif status_balanco == "ATENÇÃO":
        alertas.append("[ALERTA] Déficit energético — consumo acima da geração solar")

    if not alertas:
        alertas.append("[OK] Sistema energético operando dentro dos parâmetros normais")
    return alertas


def tomar_decisao_automatizada(
    status_bateria: str,
    status_eficiencia: str,
    status_balanco: str,
    status_temperatura: str,
    status_comunicacao: str,
) -> str:
    """
    Estrutura lógica de decisão automatizada (resposta a situações críticas).
    Combina o estado da temperatura, comunicação, bateria, painéis e balanço
    energético para recomendar a ação prioritária do ciclo — da mais crítica
    para a mais branda.
    """
    if status_temperatura == "CRÍTICO" and status_bateria == "CRÍTICO":
        return ("EMERGÊNCIA TOTAL: temperatura crítica com bateria esgotada — desligar módulos não "
                "vitais imediatamente, acionar sistema de resfriamento de emergência e priorizar "
                "suporte à vida e estabilização térmica.")
    if status_comunicacao == "CRÍTICO":
        return ("PROTOCOLO DE COMUNICAÇÃO: reorientar antenas e aumentar potência do transmissor. "
                "Reduzir consumo de módulos secundários para garantir energia ao link com a base.")
    if status_temperatura == "CRÍTICO":
        return ("CONTROLE TÉRMICO: acionar dissipadores e reduzir carga dos módulos que geram "
                "mais calor (propulsão e instrumentação) até estabilizar a temperatura interna.")
    if status_bateria == "CRÍTICO" and status_balanco != "NORMAL":
        return ("MODO DE EMERGÊNCIA: desligar sistemas não essenciais (instrumentação científica "
                "e sistemas térmicos) e redirecionar toda a energia disponível para suporte à "
                "vida e comunicação até a recarga da bateria.")
    if status_eficiencia == "CRÍTICO":
        return ("PROTOCOLO DE MANUTENÇÃO: acionar reorientação automática da nave em direção ao "
                "Sol e agendar inspeção/limpeza dos painéis solares na próxima janela segura.")
    if status_balanco == "CRÍTICO" or (status_balanco == "ATENÇÃO" and status_bateria == "ATENÇÃO"):
        return ("MODO DE ECONOMIA: reduzir o consumo dos módulos de menor prioridade e ativar "
                "o uso da energia armazenada na bateria até o reequilíbrio da geração solar.")
    if status_balanco == "NORMAL" and status_bateria == "NORMAL":
        return ("OPERAÇÃO SUSTENTÁVEL: manter a configuração atual, priorizando o armazenamento "
                "do excedente de energia solar gerado para os próximos ciclos.")
    return "MONITORAMENTO CONTÍNUO: manter acompanhamento do sistema energético sem ação corretiva imediata."


# ---------------------------------------------------------------------------
# 7) Visualização simplificada dos dados monitorados
# ---------------------------------------------------------------------------
def desenhar_barra(valor: float, valor_maximo: float, tamanho: int = 30) -> str:
    """Gera uma barra de caracteres proporcional a `valor` em relação a `valor_maximo`."""
    if valor_maximo <= 0:
        proporcao = 0.0
    else:
        proporcao = max(0.0, min(1.0, valor / valor_maximo))
    preenchido = round(proporcao * tamanho)
    return "█" * preenchido + "░" * (tamanho - preenchido)


def exibir_status_ciclo(numero_ciclo, registro: list) -> dict:
    """
    Processa um ciclo completo: calcula geração, balanço e cobertura renovável,
    classifica os indicadores, exibe o status no terminal e retorna um resumo
    do ciclo (usado depois no relatório final e na análise de tendência).
    """
    irradiancia, eficiencia, consumo, bateria, temperatura, comunicacao = registro

    geracao = calcular_geracao_solar(irradiancia, AREA_PAINEIS_M2, eficiencia)
    balanco = calcular_balanco_energetico(geracao, consumo)
    cobertura = calcular_indice_cobertura_renovavel(geracao, consumo)
    consumo_modulos = detalhar_consumo_por_modulo(consumo)

    status_temperatura, msg_temperatura = analisar_temperatura(temperatura)
    status_comunicacao, msg_comunicacao = analisar_comunicacao(comunicacao)
    status_bateria, msg_bateria = analisar_bateria(bateria)
    status_eficiencia, msg_eficiencia = analisar_eficiencia_paineis(eficiencia)
    status_balanco, msg_balanco = analisar_balanco_energetico(balanco)

    status_modulos = classificar_modulos(status_balanco, status_bateria)

    alertas = gerar_alertas_energeticos(
        status_bateria, status_eficiencia, status_balanco,
        status_temperatura, status_comunicacao,
    )
    decisao = tomar_decisao_automatizada(
        status_bateria, status_eficiencia, status_balanco,
        status_temperatura, status_comunicacao,
    )

    print(f"\n--- Ciclo {numero_ciclo} ---")
    print(f"  Temperatura interna ............ {temperatura:6.1f} °C  [{status_temperatura:8s}] {msg_temperatura}")
    print(f"  Sinal de comunicação ........... {comunicacao:6.1f} %   [{status_comunicacao:8s}] {msg_comunicacao}")
    print(f"  Irradiância solar incidente .... {irradiancia:6.0f} W/m²")
    print(f"  Eficiência dos painéis ......... {eficiencia:6.1f} %   [{status_eficiencia:8s}] {msg_eficiencia}")
    print(f"  Potência gerada (P = G x A x η)  {geracao:6.0f} W   {desenhar_barra(geracao, 6000)}")
    print(f"  Consumo total dos módulos ...... {consumo:6.0f} W   {desenhar_barra(consumo, 6000)}")
    print(f"  Balanço energético (ger.-cons.)  {balanco:+7.0f} W  [{status_balanco:8s}] {msg_balanco}")
    print(f"  Cobertura renovável do consumo .. {cobertura:5.1f} %   {desenhar_barra(cobertura, 100)}")
    print(f"  Nível de bateria ................ {bateria:5.1f} %   {desenhar_barra(bateria, 100)}  [{status_bateria:8s}] {msg_bateria}")

    print("  Status dos módulos operacionais:")
    for modulo, potencia in consumo_modulos.items():
        status_mod, msg_mod = status_modulos[modulo]
        print(f"    - {modulo:<26s} {potencia:6.0f} W  {desenhar_barra(potencia, 1500, tamanho=18)}  [{status_mod:8s}] {msg_mod}")

    print("  Alertas automáticos:")
    for alerta in alertas:
        print(f"    {alerta}")

    print(f"  Decisão automatizada: {decisao}")

    return {
        "ciclo": numero_ciclo,
        "geracao": geracao,
        "consumo": consumo,
        "balanco": balanco,
        "cobertura": cobertura,
        "bateria": bateria,
        "eficiencia": eficiencia,
        "irradiancia": irradiancia,
        "temperatura": temperatura,
        "comunicacao": comunicacao,
        "status_temperatura": status_temperatura,
        "status_comunicacao": status_comunicacao,
        "status_bateria": status_bateria,
        "status_eficiencia": status_eficiencia,
        "status_balanco": status_balanco,
        "status_modulos": status_modulos,
        "alertas": alertas,
    }


# ---------------------------------------------------------------------------
# 8) Análise de tendência e relatório final
# ---------------------------------------------------------------------------
def analisar_tendencia_energetica(resumos: list) -> str:
    """Compara o balanço energético do primeiro e do último ciclo para indicar a tendência da missão."""
    balanco_inicial = resumos[0]["balanco"]
    balanco_final = resumos[-1]["balanco"]

    if balanco_final > balanco_inicial + 100:
        return "MELHORANDO — o balanço energético da missão está se recuperando ao longo dos ciclos"
    elif balanco_final < balanco_inicial - 100:
        return "PIORANDO — o déficit energético da missão está se agravando ao longo dos ciclos"
    else:
        return "ESTÁVEL — o balanço energético se manteve aproximadamente constante entre os ciclos"


def identificar_ciclo_mais_critico(resumos: list) -> dict:
    """Retorna o resumo do ciclo com o pior (mais negativo) balanço energético."""
    return min(resumos, key=lambda resumo: resumo["balanco"])


def prever_proximo_ciclo(resumos: list) -> dict:
    """
    Regressão linear simples (sem bibliotecas externas) sobre os balanços
    energéticos e níveis de bateria dos ciclos registrados para estimar os
    valores do ciclo seguinte — técnica introdutória de aprendizado de máquina
    aplicada à previsão de falhas energéticas da missão.

    Método: calcula coeficiente angular (m) e intercepto (b) pela fórmula
    analítica de mínimos quadrados, depois projeta y = m*(N+1) + b.
    """
    n = len(resumos)
    xs = list(range(1, n + 1))
    balancos = [r["balanco"] for r in resumos]
    baterias = [r["bateria"] for r in resumos]

    def _regressao(ys):
        soma_x = sum(xs)
        soma_y = sum(ys)
        soma_xy = sum(x * y for x, y in zip(xs, ys))
        soma_x2 = sum(x ** 2 for x in xs)
        denom = n * soma_x2 - soma_x ** 2
        if denom == 0:
            return 0.0, soma_y / n
        m = (n * soma_xy - soma_x * soma_y) / denom
        b = (soma_y - m * soma_x) / n
        return m, b

    m_bal, b_bal = _regressao(balancos)
    m_bat, b_bat = _regressao(baterias)
    proximo = n + 1
    balanco_previsto = m_bal * proximo + b_bal
    bateria_prevista = max(0.0, min(100.0, m_bat * proximo + b_bat))

    if balanco_previsto <= -1500:
        risco = "CRÍTICO"
    elif balanco_previsto < 0:
        risco = "ATENÇÃO"
    else:
        risco = "NORMAL"

    return {
        "ciclo_previsto": proximo,
        "balanco_previsto": balanco_previsto,
        "bateria_prevista": bateria_prevista,
        "inclinacao_balanco": m_bal,
        "risco": risco,
    }


def gerar_relatorio_final(resumos: list) -> None:
    """Consolida os indicadores de todos os ciclos em um relatório final de sustentabilidade."""
    total_energia_gerada_wh = sum(resumo["geracao"] for resumo in resumos) * DURACAO_CICLO_H
    total_energia_consumida_wh = sum(resumo["consumo"] for resumo in resumos) * DURACAO_CICLO_H
    cobertura_media = sum(resumo["cobertura"] for resumo in resumos) / len(resumos)
    eficiencia_media = sum(resumo["eficiencia"] for resumo in resumos) / len(resumos)
    ciclos_deficit = [resumo["ciclo"] for resumo in resumos if resumo["balanco"] < 0]
    ciclo_critico = identificar_ciclo_mais_critico(resumos)
    tendencia = analisar_tendencia_energetica(resumos)

    print("\n" + "=" * 62)
    print(f"RELATÓRIO FINAL — SISTEMA ENERGÉTICO — {NOME_MISSAO}")
    print("=" * 62)
    print(f"Equipe: {NOME_EQUIPE}")
    for integrante in INTEGRANTES:
        print(f"  - {integrante}")

    print(f"\nGeração solar acumulada ............. {total_energia_gerada_wh:9.0f} Wh")
    print(f"Consumo acumulado dos módulos ........ {total_energia_consumida_wh:9.0f} Wh")
    print(f"  (base: {DURACAO_CICLO_H:.1f} h por ciclo × {len(resumos)} ciclos)")
    print(f"Cobertura renovável média ............ {cobertura_media:8.1f} %")
    print(f"Eficiência média dos painéis ......... {eficiencia_media:8.1f} %")
    print(f"Ciclos em déficit energético ......... {ciclos_deficit if ciclos_deficit else 'nenhum'}")
    print(f"Ciclo mais crítico (pior balanço) .... Ciclo {ciclo_critico['ciclo']} "
          f"(balanço de {ciclo_critico['balanco']:+.0f} W, bateria em {ciclo_critico['bateria']:.0f}%)")
    print(f"Tendência da missão .................. {tendencia}")

    print("\nRecomendação de sustentabilidade:")
    if cobertura_media >= 80:
        print("  A nave mantém alta dependência da energia solar — sistema sustentável.")
        print("  Recomenda-se preservar a rotina de orientação dos painéis para o Sol.")
    elif cobertura_media >= 50:
        print("  A nave depende parcialmente da bateria para suprir o consumo.")
        print("  Recomenda-se revisar a eficiência dos painéis e reduzir consumos não essenciais")
        print(f"  especialmente nos ciclos {ciclos_deficit}, identificados em déficit energético.")
    else:
        print("  A geração solar está muito abaixo do consumo da missão — risco à sustentabilidade")
        print("  energética da operação. Recomenda-se manutenção emergencial dos painéis solares")
        print("  e revisão do perfil de consumo dos módulos operacionais.")

    previsao = prever_proximo_ciclo(resumos)
    print(f"\nPrevisão para o Ciclo {previsao['ciclo_previsto']} (regressão linear — IA introdutória):")
    print(f"  Balanço energético estimado ...... {previsao['balanco_previsto']:+.0f} W  [{previsao['risco']}]")
    print(f"  Nível de bateria estimado ........ {previsao['bateria_prevista']:.1f} %")
    print(f"  Inclinação da tendência .......... {previsao['inclinacao_balanco']:+.0f} W/ciclo")
    if previsao["risco"] in ("CRÍTICO", "ATENÇÃO"):
        print(f"  [ALERTA DE TENDÊNCIA] Modelo prevê condição {previsao['risco']} no Ciclo "
              f"{previsao['ciclo_previsto']} — intervenção recomendada antes da degradação projetada.")
    else:
        print(f"  [TENDÊNCIA POSITIVA] Modelo prevê recuperação energética no Ciclo "
              f"{previsao['ciclo_previsto']} se a trajetória atual for mantida.")
    print("=" * 62)


# ---------------------------------------------------------------------------
# 9) Visualização gráfica dos dados energéticos
# ---------------------------------------------------------------------------
def gerar_graficos(resumos: list) -> None:
    if not MATPLOTLIB_DISPONIVEL:
        print("\n[AVISO] matplotlib não encontrado — visualização gráfica desativada.")
        print("  Para ativar: pip install matplotlib")
        return
    ciclos = [f"Ciclo {r['ciclo']}" for r in resumos]
    geracoes = [r["geracao"] for r in resumos]
    consumos = [r["consumo"] for r in resumos]
    baterias = [r["bateria"] for r in resumos]
    coberturas = [r["cobertura"] for r in resumos]
    eficiencias = [r["eficiencia"] for r in resumos]
    x = range(len(ciclos))

    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    fig.suptitle("Mission Control AI — Análise Energética da Missão", fontsize=14)

    ax1 = axes[0, 0]
    largura = 0.35
    ax1.bar([i - largura / 2 for i in x], geracoes, width=largura, label="Geração", color="green")
    ax1.bar([i + largura / 2 for i in x], consumos, width=largura, label="Consumo", color="red")
    ax1.set_title("Geração vs Consumo por Ciclo")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(ciclos, rotation=15)
    ax1.set_ylabel("Potência (W)")
    ax1.legend()

    ax2 = axes[0, 1]
    ax2.plot(list(x), baterias, marker="o", color="steelblue")
    ax2.axhline(40, linestyle="--", color="orange", label="Limiar ATENÇÃO (40%)")
    ax2.axhline(20, linestyle="--", color="red", label="Limiar CRÍTICO (20%)")
    ax2.set_title("Nível de Bateria ao Longo dos Ciclos")
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(ciclos, rotation=15)
    ax2.set_ylabel("Bateria (%)")
    ax2.set_ylim(0, 100)
    ax2.legend()

    ax3 = axes[1, 0]
    ax3.bar(list(x), coberturas, color="steelblue")
    ax3.axhline(100, linestyle="--", color="green", label="100% de cobertura")
    ax3.set_title("Cobertura Renovável por Ciclo")
    ax3.set_xticks(list(x))
    ax3.set_xticklabels(ciclos, rotation=15)
    ax3.set_ylabel("Cobertura Renovável (%)")
    ax3.set_ylim(0, 110)
    ax3.legend()

    ax4 = axes[1, 1]
    ax4.plot(list(x), eficiencias, marker="o", color="darkorange")
    ax4.axhline(22, linestyle="--", color="green", label="Eficiência nominal (22%)")
    ax4.axhline(15, linestyle="--", color="red", label="Limiar CRÍTICO (15%)")
    ax4.set_title("Eficiência dos Painéis por Ciclo")
    ax4.set_xticks(list(x))
    ax4.set_xticklabels(ciclos, rotation=15)
    ax4.set_ylabel("Eficiência (%)")
    ax4.set_ylim(0, 30)
    ax4.legend()

    plt.tight_layout()
    caminho_grafico = os.path.join(os.path.dirname(os.path.abspath(__file__)), "relatorio_energetico.png")
    plt.savefig(caminho_grafico, dpi=150, bbox_inches="tight")
    print(f"\n  Gráfico salvo em: {caminho_grafico}")
    plt.show(block=False)
    plt.pause(0.1)


# ---------------------------------------------------------------------------
# 10) Exportação de dados para CSV
# ---------------------------------------------------------------------------
def exportar_relatorio_csv(resumos: list) -> str:
    """
    Persiste os indicadores energéticos de todos os ciclos analisados em um
    arquivo CSV dentro do diretório do script. O arquivo pode ser importado
    diretamente em planilhas (Excel, LibreOffice) ou bibliotecas de análise
    (pandas, numpy) para análise posterior da missão.

    Campos exportados por ciclo: identificador do ciclo, temperatura,
    comunicação, irradiância, eficiência dos painéis, potência gerada,
    consumo, balanço energético, cobertura renovável, nível de bateria,
    classificação de cada indicador e lista de alertas gerados.

    Returns:
        Caminho absoluto do arquivo CSV gerado.
    """
    caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "relatorio_energetico.csv")
    campos = [
        "ciclo",
        "temperatura_C",
        "comunicacao_pct",
        "irradiancia_Wm2",
        "eficiencia_pct",
        "geracao_W",
        "consumo_W",
        "balanco_W",
        "cobertura_renovavel_pct",
        "bateria_pct",
        "status_temperatura",
        "status_comunicacao",
        "status_bateria",
        "status_eficiencia",
        "status_balanco",
        "alertas",
    ]
    with open(caminho, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos)
        escritor.writeheader()
        for r in resumos:
            escritor.writerow({
                "ciclo": r["ciclo"],
                "temperatura_C": r["temperatura"],
                "comunicacao_pct": r["comunicacao"],
                "irradiancia_Wm2": r["irradiancia"],
                "eficiencia_pct": r["eficiencia"],
                "geracao_W": round(r["geracao"], 1),
                "consumo_W": round(r["consumo"], 1),
                "balanco_W": round(r["balanco"], 1),
                "cobertura_renovavel_pct": round(r["cobertura"], 1),
                "bateria_pct": r["bateria"],
                "status_temperatura": r["status_temperatura"],
                "status_comunicacao": r["status_comunicacao"],
                "status_bateria": r["status_bateria"],
                "status_eficiencia": r["status_eficiencia"],
                "status_balanco": r["status_balanco"],
                "alertas": " | ".join(r["alertas"]),
            })
    return caminho


# ---------------------------------------------------------------------------
# 11) Modo interativo — leitura de valores digitados pelo usuário
# ---------------------------------------------------------------------------
def explicar_variaveis_energeticas() -> None:
    """
    Apresenta, antes da digitação, o que cada variável do ciclo energético
    significa fisicamente e como ela é classificada (NORMAL / ATENÇÃO / CRÍTICO),
    para que o usuário saiba o que está digitando e o que esperar do resultado.
    """
    print("\nVariáveis do ciclo — o que cada uma significa e como é avaliada:")

    print("\n  1) Temperatura interna da nave (°C)")
    print("     O que é: temperatura medida dentro do módulo central da espaçonave.")
    print("     Afetada pela geração de calor dos componentes eletrônicos, irradiação")
    print("     solar e eficiência dos sistemas térmicos de dissipação.")
    print("     Status NORMAL  : temperatura entre 18 °C e 29 °C")
    print("     Status ATENÇÃO : temperatura entre 30 °C e 35 °C")
    print("     Status CRÍTICO : temperatura > 35 °C (risco de dano térmico)")

    print("\n  2) Sinal de comunicação com a base em terra (%)")
    print("     O que é: qualidade/intensidade do link de rádio entre a nave e o centro")
    print("     de controle. Cai com orientação subótima das antenas, interferências ou")
    print("     falhas de hardware no transmissor.")
    print("     Status NORMAL  : sinal >= 60 %")
    print("     Status ATENÇÃO : sinal entre 30 % e 59 %")
    print("     Status CRÍTICO : sinal < 30 % (risco de perda total do link)")

    print("\n  3) Irradiância solar incidente (W/m²)")
    print("     O que é: quantidade de energia solar que chega aos painéis fotovoltaicos")
    print("     da nave por metro quadrado. Varia com a orientação da espaçonave, a")
    print("     distância do Sol e eventuais sombreamentos/eclipses.")
    print("     Status: não é classificada sozinha — junto da eficiência e da área dos")
    print("     painéis (P = G x A x η), ela determina a potência gerada, que por sua vez")
    print("     define o status do BALANÇO ENERGÉTICO (item 6).")

    print("\n  4) Eficiência dos painéis solares (%)")
    print(f"     O que é: percentual da energia solar incidente que os painéis convertem")
    print(f"     de fato em eletricidade (eficiência nominal de projeto: {EFICIENCIA_NOMINAL:.0f}%).")
    print( "     Cai por sujeira, sombreamento, degradação ou avarias estruturais.")
    print(f"     Status NORMAL  : eficiência >= {EFICIENCIA_NOMINAL - 1:.0f} %  (operação próxima do nominal)")
    print(f"     Status ATENÇÃO : eficiência entre 15 % e {EFICIENCIA_NOMINAL - 1:.0f} % (sujeira/sombreamento leve)")
    print( "     Status CRÍTICO : eficiência < 15 %             (possível avaria estrutural)")

    print("\n  5) Consumo total dos módulos (W)")
    print("     O que é: soma da potência elétrica exigida, no momento, por todos os")
    print("     módulos da nave (suporte à vida, comunicação, propulsão/atitude,")
    print("     instrumentação científica e sistemas térmicos).")
    print("     Status: também não é classificado isoladamente — é comparado à potência")
    print("     gerada para calcular o BALANÇO ENERGÉTICO (geração − consumo).")

    print("\n  6) Balanço energético — calculado automaticamente (geração − consumo, em W)")
    print("     Status NORMAL  : balanço >= 0 W            (superávit: geração cobre o consumo)")
    print("     Status ATENÇÃO : balanço entre -1 e -1500 W (déficit leve)")
    print("     Status CRÍTICO : balanço <= -1500 W         (déficit severo)")

    print("\n  7) Nível de bateria (%)")
    print("     O que é: percentual de carga armazenada na bateria da nave")
    print(f"     (capacidade total simulada: {CAPACIDADE_BATERIA_WH} Wh) — a reserva consumida")
    print("     sempre que o consumo dos módulos supera a geração solar instantânea.")
    print("     Status NORMAL  : bateria >= 40 %            (nível de carga estável)")
    print("     Status ATENÇÃO : bateria entre 20 % e 39 %  (priorizar recarga)")
    print("     Status CRÍTICO : bateria < 20 %             (autonomia comprometida)")

    print("\n  Observação: você digitará os valores dos itens 1, 2, 3, 4, 5 e 7 — o balanço")
    print("  energético (item 6) e a cobertura renovável são calculados automaticamente.")


def explicar_calculo_de_alertas() -> None:
    """Explica, em linguagem simples, como os alertas automáticos do ciclo são gerados."""
    print("\nComo os alertas automáticos são calculados:")
    print("  1. Cada indicador do ciclo é classificado individualmente em NORMAL,")
    print("     ATENÇÃO ou CRÍTICO, usando as faixas explicadas acima:")
    print("       - temperatura interna    -> analisar_temperatura()")
    print("       - sinal de comunicação   -> analisar_comunicacao()")
    print("       - nível de bateria       -> analisar_bateria()")
    print("       - eficiência dos painéis -> analisar_eficiencia_paineis()")
    print("       - balanço energético     -> analisar_balanco_energetico()")
    print("  2. A função gerar_alertas_energeticos() percorre essas cinco classificações")
    print("     e monta a lista de avisos do ciclo:")
    print("       - status CRÍTICO  -> gera um '[ALERTA CRÍTICO]' específico para aquele indicador;")
    print("       - status ATENÇÃO  -> gera um '[ALERTA]' de menor severidade;")
    print("       - se os cinco indicadores estiverem NORMAL, gera apenas a mensagem '[OK]'.")
    print("  3. As mesmas cinco classificações alimentam tomar_decisao_automatizada(), que")
    print("     escolhe a resposta automatizada prioritária do ciclo — da mais urgente")
    print("     (modo de emergência) até a mais branda (monitoramento contínuo).")


def ler_valor_usuario(rotulo: str, unidade: str, minimo: float = 0.0, maximo: float = None) -> float:
    """Lê um número digitado pelo usuário, repetindo a pergunta até receber um valor válido na faixa esperada."""
    while True:
        bruto = input(f"  Digite o valor de {rotulo} ({unidade}): ").strip().replace(",", ".")
        try:
            valor = float(bruto)
        except ValueError:
            print("    -> Valor inválido. Digite apenas um número (ex.: 850 ou 850.5).")
            continue
        if valor < minimo or (maximo is not None and valor > maximo):
            faixa = f"entre {minimo:g} e {maximo:g}" if maximo is not None else f"maior ou igual a {minimo:g}"
            print(f"    -> Fora da faixa esperada para esta variável (deve ser {faixa} {unidade}). Tente novamente.")
            continue
        return valor


def executar_modo_interativo() -> None:
    """
    Permite ao usuário digitar manualmente os valores de um novo ciclo
    energético. Antes de cada entrada, explica o significado da variável e
    seus status possíveis; ao final, reaproveita o mesmo pipeline de análise
    usado nos ciclos simulados (exibir_status_ciclo) para classificar os
    valores informados, gerar alertas e indicar a decisão automatizada.
    """
    print("\n" + "=" * 62)
    print("MODO INTERATIVO — análise de um ciclo informado pelo usuário")
    print("=" * 62)

    explicar_variaveis_energeticas()
    explicar_calculo_de_alertas()

    print("\nAgora digite os valores observados para o novo ciclo:")
    temperatura = ler_valor_usuario("temperatura interna da nave", "°C", minimo=-50.0, maximo=150.0)
    comunicacao = ler_valor_usuario("sinal de comunicação com a base", "%", minimo=0.0, maximo=100.0)
    irradiancia = ler_valor_usuario("irradiância solar incidente", "W/m²", minimo=0.0, maximo=1400.0)
    eficiencia = ler_valor_usuario("eficiência dos painéis solares", "%", minimo=0.0, maximo=100.0)
    consumo = ler_valor_usuario("consumo total dos módulos", "W", minimo=0.0, maximo=None)
    bateria = ler_valor_usuario("nível de bateria", "%", minimo=0.0, maximo=100.0)

    exibir_status_ciclo(
        "personalizado (informado pelo usuário)",
        [irradiancia, eficiencia, consumo, bateria, temperatura, comunicacao],
    )
    print("\n[Ciclo personalizado analisado com os valores informados pelo usuário.]")


def perguntar_modo_interativo() -> bool:
    """Pergunta ao usuário se deseja digitar valores próprios para um novo ciclo energético."""
    resposta = input("\nDeseja digitar valores próprios para analisar um novo ciclo energético? (s/n): ")
    return resposta.strip().lower() in ("s", "sim", "y", "yes")


# ---------------------------------------------------------------------------
# 12) Execução principal
# ---------------------------------------------------------------------------
def main() -> None:
    print("=" * 62)
    print(f"{NOME_MISSAO} — Monitoramento do Sistema Energético (SERS)")
    print(f"Equipe: {NOME_EQUIPE}")
    print("=" * 62)
    print(f"Painéis solares: área de {AREA_PAINEIS_M2:.0f} m² | "
          f"eficiência nominal de {EFICIENCIA_NOMINAL:.0f} % | "
          f"bateria com capacidade de {CAPACIDADE_BATERIA_WH} Wh")
    print(f"Áreas monitoradas: {AREAS_MONITORADAS}")
    print(f"Total de ciclos simulados: {len(dados_energia)}")

    resumos = []
    for indice, registro in enumerate(dados_energia, start=1):
        resumos.append(exibir_status_ciclo(indice, registro))

    gerar_relatorio_final(resumos)
    gerar_graficos(resumos)

    caminho_csv = exportar_relatorio_csv(resumos)
    print(f"\n  Dados exportados para: {caminho_csv}")

    if perguntar_modo_interativo():
        executar_modo_interativo()


if __name__ == "__main__":
    main()
