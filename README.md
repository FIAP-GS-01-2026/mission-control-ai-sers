# Mission Control AI — Monitoramento Energético (SERS)

**FIAP · Global Solution 2026.1 · Turmas 1CCR**
**Disciplina: Soluções em Energias Renováveis e Sustentáveis**

---

## Equipe

**GTG Solutions**

| Nome | RM |
|---|---|
| Gabriel Fagundes | 569074 |
| Glauco Kelly | 572840 |
| Thiago Renatino | 569073 |

---

## Descrição

Este módulo implementa um sistema inteligente de monitoramento dos sistemas energéticos de uma missão espacial experimental. O sistema recebe dados simulados de sensores da nave, aplica cálculos físicos de energia e potência, classifica o estado de cada ciclo operacional, gera alertas automáticos e produz recomendações de ação baseadas nas condições identificadas.

A solução é desenvolvida em Python, sem dependências obrigatórias externas, e aplica conceitos de energias renováveis (geração fotovoltaica solar), sustentabilidade energética e inteligência artificial introdutória (regressão linear para previsão de falhas).

---

## Conceitos de Energia Aplicados

### Geração Fotovoltaica

A potência gerada pelos painéis solares da nave é calculada pela fórmula:

```
P = G × A × η
```

| Variável | Significado | Unidade |
|---|---|---|
| G | Irradiância solar incidente nos painéis | W/m² |
| A | Área total dos painéis fotovoltaicos da nave | m² |
| η | Eficiência de conversão dos painéis | % |

**Parâmetros da nave simulada:** 40 m² de painéis, eficiência nominal de 22%, capacidade de bateria de 18.000 Wh, duração simulada de cada ciclo de monitoramento de 1,5 h.

### Balanço Energético

```
B = P_gerada − P_consumida  (W)
```

- **B > 0** → Superávit: a geração solar cobre o consumo e o excedente é armazenado na bateria.
- **B < 0** → Déficit: a bateria supre a diferença entre consumo e geração.

### Índice de Cobertura Renovável

Percentual do consumo total da nave coberto diretamente pela geração solar no ciclo:

```
Cobertura (%) = min(100, (P_gerada / P_consumida) × 100)
```

---

## Funcionalidades

- **Monitoramento de 6 variáveis por ciclo:** temperatura interna, sinal de comunicação, irradiância solar, eficiência dos painéis, consumo total dos módulos e nível de bateria.
- **Classificação automática em 3 níveis:** NORMAL, ATENÇÃO e CRÍTICO para cada indicador.
- **Detalhamento do consumo por módulo:** distribuição da potência consumida entre os 5 módulos operacionais da nave (suporte à vida, comunicação, propulsão/atitude, instrumentação científica e sistemas térmicos).
- **Priorização de módulos:** em situações de déficit energético, módulos não essenciais são candidatos a restrição antes dos módulos críticos.
- **Geração automática de alertas:** alertas `[ALERTA CRÍTICO]`, `[ALERTA]` e `[OK]` emitidos por ciclo conforme o estado de cada indicador.
- **Tomada de decisão automatizada:** resposta prioritária recomendada para o ciclo, da emergência total até a operação sustentável.
- **Análise de tendência:** comparação entre o primeiro e o último ciclo para indicar se a missão está melhorando, estável ou piorando.
- **Previsão do próximo ciclo (IA introdutória):** regressão linear simples (mínimos quadrados, sem bibliotecas externas) sobre os balanços energéticos e níveis de bateria para estimar o ciclo N+1 e antecipar falhas.
- **Visualização ASCII no terminal:** barras de progresso proporcionais para cada indicador.
- **Gráficos com matplotlib** (opcional): 4 painéis — Geração vs Consumo, Nível de Bateria, Cobertura Renovável e Eficiência dos Painéis — salvos automaticamente como `relatorio_energetico.png`.
- **Exportação CSV:** todos os indicadores de todos os ciclos exportados para `relatorio_energetico.csv`, compatível com Excel, LibreOffice e pandas.
- **Modo interativo:** permite ao usuário digitar manualmente os valores de um novo ciclo e obter a análise completa em tempo real.

---

## Estrutura dos Dados Simulados

```python
# [irradiância (W/m²), eficiência (%), consumo (W), bateria (%), temperatura (°C), comunicação (%)]
dados_energia = [
    [1361, 22.0, 3200, 88, 24, 92],  # Ciclo 1 — Início da missão
    [1190, 21.0, 3450, 72, 27, 80],  # Ciclo 2 — Estabilização
    [ 940, 19.0, 3700, 58, 31, 65],  # Ciclo 3 — Queda de comunicação
    [ 610, 16.0, 4100, 38, 36, 42],  # Ciclo 4 — Alerta de energia
    [ 305, 13.0, 4400, 19, 39, 28],  # Ciclo 5 — Risco operacional
    [ 880, 18.0, 3650, 32, 34, 55],  # Ciclo 6 — Tentativa de recuperação
]
```

---

## Regras de Classificação

| Indicador | NORMAL | ATENÇÃO | CRÍTICO |
|---|---|---|---|
| Temperatura (°C) | < 30 | 30–35 | > 35 |
| Comunicação (%) | ≥ 60 | 30–59 | < 30 |
| Bateria (%) | ≥ 40 | 20–39 | < 20 |
| Eficiência dos painéis (%) | ≥ 21 | ≥ 15 e < 21 | < 15 |
| Balanço energético (W) | ≥ 0 | < 0 e > −1500 | ≤ −1500 |

---

## Como Executar

### Pré-requisitos

- Python 3.10 ou superior
- `matplotlib` para geração dos gráficos (opcional)

```bash
pip install matplotlib
```

Ou instale todas as dependências listadas no arquivo de requisitos:

```bash
pip install -r requirements.txt
```

### Execução

A partir da raiz do projeto:

```bash
python sers/monitoramento_energia.py
```

Ou a partir da própria pasta `sers/`:

```bash
cd sers
python monitoramento_energia.py
```

Ao final da execução dos ciclos simulados, o sistema pergunta se o usuário deseja inserir valores manualmente para análise de um ciclo personalizado.

---

## Arquivos Gerados

| Arquivo | Descrição |
|---|---|
| `relatorio_energetico.png` | Gráfico com 4 painéis de análise energética (gerado se matplotlib estiver instalado) |
| `relatorio_energetico.csv` | Exportação completa dos indicadores de todos os ciclos |

---

## Organização do Código

| Seção | Funções | Responsabilidade |
|---|---|---|
| Cálculo físico | `calcular_geracao_solar`, `calcular_balanco_energetico`, `calcular_indice_cobertura_renovavel`, `detalhar_consumo_por_modulo` | Aplicação das fórmulas de energia e potência |
| Classificação | `analisar_temperatura`, `analisar_comunicacao`, `analisar_bateria`, `analisar_eficiencia_paineis`, `analisar_balanco_energetico` | Classificação NORMAL / ATENÇÃO / CRÍTICO por indicador |
| Módulos | `classificar_modulos` | Priorização operacional dos módulos em situação de déficit |
| Alertas e decisão | `gerar_alertas_energeticos`, `tomar_decisao_automatizada` | Geração de alertas e resposta automatizada |
| Exibição | `desenhar_barra`, `exibir_status_ciclo` | Visualização ASCII no terminal |
| Relatório | `analisar_tendencia_energetica`, `identificar_ciclo_mais_critico`, `prever_proximo_ciclo`, `gerar_relatorio_final` | Consolidação, tendência e previsão por regressão linear |
| Gráficos | `gerar_graficos` | Visualização gráfica com matplotlib |
| Exportação | `exportar_relatorio_csv` | Persistência dos dados em CSV |
| Modo interativo | `explicar_variaveis_energeticas`, `explicar_calculo_de_alertas`, `ler_valor_usuario`, `executar_modo_interativo`, `perguntar_modo_interativo` | Análise de ciclos informados pelo usuário |

---

*Projeto desenvolvido no âmbito da Global Solution 2026.1 — FIAP · Ciência da Computação · Turmas 1CCR.*
*Prazo de entrega: 09 de junho de 2026 às 23h55.*
