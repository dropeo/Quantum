<p align="center">
  <img src="app/logo.svg" height="40" alt="Quantum" />
</p>

<p align="center">
  Pipeline de dados, modelos de previsão e dashboard para uma cadeia de retalho.<br />
  Python · SQL (DuckDB) · Pandas · scikit-learn · Streamlit · Power BI · Docker
</p>

<p align="center">
  <img src="docs/screenshots/overview.png" alt="Visão geral do Quantum" width="900" />
</p>

---

O Quantum pega nos ficheiros que os sistemas de uma cadeia de lojas exportam (vendas das
lojas físicas e da loja online, catálogo, ficha de clientes) e transforma-os num modelo
analítico em que se pode confiar. Em cima desse modelo corre três análises: previsão da
receita para os próximos 90 dias, segmentação de clientes e deteção de dias anómalos por
loja. Os resultados ficam num dashboard e num modelo em estrela pronto a abrir no Power BI.

Os dados são de uma cadeia fictícia, com seis lojas em Portugal e uma loja online, entre
janeiro de 2023 e novembro de 2026: 344 mil encomendas, 550 mil linhas de venda e 15 mil
clientes. Gerei-os eu, de propósito com os defeitos que aparecem em exportações reais, para
que a limpeza tivesse trabalho a sério e para saber de antemão o que os modelos deviam
encontrar. Isso permite que os testes verifiquem se os resultados estão certos, e não só se
o código corre.

## Experimentar

Só é preciso ter o [Docker](https://docs.docker.com/get-docker/).

```bash
git clone https://github.com/dropeo/Quantum.git
cd Quantum
docker compose up --build
```

O primeiro arranque gera os dados e corre o pipeline completo (cerca de um minuto). Depois
o dashboard fica em **http://localhost:8501**. Se a porta estiver ocupada:
`PORT=8600 docker compose up --build`.

## O que se encontra no dashboard

**Visão geral.** Receita, margem, encomendas, ticket médio e clientes, com variação face ao
mesmo período do ano anterior. Evolução mensal, receita por categoria e por loja, e um mapa
de calor que mostra quando se vende (dia da semana × mês). Filtros por período, loja e
categoria.

**Clientes.** Quatro segmentos com uma ação sugerida para cada um, o peso de cada segmento
em clientes e em receita, e a retenção por coorte: dos clientes que compraram pela primeira
vez num mês, quantos voltaram nos meses seguintes.

**Previsão.** Receita diária prevista para os próximos 90 dias, com intervalo de 80 %, e a
avaliação do modelo num período de teste contra duas previsões ingénuas.

**Anomalias.** Dias em que uma loja vendeu muito abaixo ou muito acima do habitual, com o
valor esperado ao lado do real.

**Qualidade dos dados.** O que a limpeza encontrou e fez, regra a regra.

**Analisar ficheiro.** Carregar um CSV qualquer e ver o perfil de cada coluna: tipo
detetado, valores em falta, distintos, mínimo e máximo, distribuição.

<table>
  <tr>
    <td><img src="docs/screenshots/customers.png" alt="Segmentos e coortes" /></td>
    <td><img src="docs/screenshots/forecast.png" alt="Previsão de receita" /></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/anomalies.png" alt="Anomalias por loja" /></td>
    <td><img src="docs/screenshots/quality.png" alt="Qualidade dos dados" /></td>
  </tr>
</table>

## Como funciona

```
 data/raw/                 limpeza (pandas)            warehouse (DuckDB)              saídas
 ─────────                 ────────────────            ──────────────────              ──────
 orders.csv          ┐                                 stg_*  ─►  dim_date             dashboard
 order_items.csv     │     23 regras, cada uma         (SQL)      dim_store            (Streamlit)
 customers.json      ├──►  regista o que fez     ──►              dim_product
 products.csv        │                                            dim_customer   ──►   Parquet
 stores.csv          ┘                                            fct_sales            para Power BI
                                                                  mart_*
                                                                  ml_*  ◄── previsão, segmentos,
                                                                            anomalias (Python)
```

O pipeline corre com `python -m quantum run`. Constrói o warehouse num ficheiro temporário e
só no fim o troca pelo atual, para que o dashboard nunca leia dados a meio da construção.

### Limpeza

Os ficheiros de origem trazem os problemas habituais. Cada um tem uma regra que o corrige ou
remove e regista quantas linhas afetou:

| Problema                                             | O que é feito |
|------------------------------------------------------|---------------|
| Exportação duplicada (encomendas e linhas repetidas) | Removidas |
| Datas em `AAAA-MM-DD`, `DD/MM/AAAA` e com hora       | Convertidas para data |
| `LISBOA CHIADO`, `lisboa - chiado`, ` Lisboa Chiado ` | Associadas à loja certa |
| Preços com vírgula decimal ou em falta               | Convertidos; os em falta calculados pelo preço de tabela e desconto |
| Quantidades zero, negativas ou absurdas (999)        | Linhas removidas |
| Linhas de encomendas que não existem                 | Removidas |
| A mesma pessoa registada duas vezes no CRM           | Registos fundidos; as compras passam para o registo original |
| Referências a clientes que não existem               | Venda tratada como anónima |
| Datas de nascimento impossíveis, nomes e cidades mal escritos | Corrigidos ou esvaziados |

O gerador de dados regista quantos defeitos de cada tipo introduziu, e há um teste por regra
que exige que a limpeza encontre exatamente esse número, nem mais nem menos.

### Modelo de dados

Modelo em estrela, escrito em SQL em [`sql/`](sql). Os ficheiros correm por ordem:
dimensões, facto, e depois os *marts* que alimentam o dashboard (vendas diárias, RFM por
cliente, desempenho por produto, coortes). O email dos clientes não entra no warehouse,
porque não é necessário para análise.

### Previsão

A receita diária tem tendência de crescimento, sazonalidade semanal e anual, e picos em
datas conhecidas (saldos, Black Friday, Natal). O modelo trabalha em dois passos: uma
tendência linear em escala logarítmica, porque os modelos de árvores não extrapolam
crescimento, e um gradient boosting sobre os resíduos com variáveis de calendário. Os
feriados portugueses, incluindo os móveis, são calculados.

Para avaliar, o modelo é treinado sem os últimos 90 dias e comparado com o que aconteceu,
ao lado de duas referências que qualquer pessoa faria numa folha de cálculo:

| Método                         | Erro (WAPE) |
|--------------------------------|-------------|
| **Modelo**                     | **9,9 %**   |
| Mesmo dia há 52 semanas        | 15,7 %      |
| Média das últimas 4 semanas    | 16,1 %      |

O intervalo de 80 % vem dos erros observados nesse período de teste.

### Segmentação de clientes

Recência, frequência e valor de cada cliente, transformados com logaritmo e normalizados,
agrupados com k-means em quatro segmentos. Os nomes (Campeões, Leais, Ocasionais, Inativos)
são atribuídos pelo perfil de cada grupo, e não pela ordem que o algoritmo devolve. O
resultado é o esperado neste tipo de negócio: 22 % dos clientes geram 66 % da receita
identificada.

### Anomalias

Cada dia é comparado com a mediana do mesmo dia da semana nas seis semanas anteriores. As
quedas medem-se pelo número de encomendas, com a probabilidade de Poisson de ver tão poucas;
os picos medem-se pela receita. Feriados, Black Friday e as semanas antes do Natal ficam de
fora, e também não servem de referência para os dias seguintes.

Nos quatro anos de dados o detetor encontra os quatro eventos que lá pus (três semanas de
obras numa loja, uma falha de pagamentos, uma manhã com o site em baixo e uma encomenda de
empresa) e assinala apenas um dia que não corresponde a nenhum evento.

## Power BI

O pipeline exporta o modelo em estrela para Parquet. Em [`powerbi/`](powerbi) estão as
relações a criar, as medidas DAX (receita, margem, variação homóloga, acumulado no ano…) e um
tema com a mesma paleta do dashboard.

## Desenvolvimento

Requer Python 3.12.

```bash
pip install -r requirements-dev.txt
python -m quantum run              # gera dados (se não existirem) e corre o pipeline
streamlit run app/main.py          # dashboard em http://localhost:8501
pytest                             # 72 testes
ruff check . && ruff format --check .
```

`python -m quantum run --fresh` volta a gerar os dados de origem.

### Testes

- **Limpeza:** cada regra encontra exatamente os defeitos injetados; integridade referencial
  e intervalos válidos no resultado.
- **Warehouse:** o facto bate certo com os dados limpos, os *marts* reconciliam com o facto,
  as quotas por categoria somam 100 %.
- **Modelos:** a previsão bate as referências em dados sintéticos com tendência e
  sazonalidade; a segmentação recupera grupos conhecidos com mais de 95 % de acerto; o
  detetor encontra uma falha e um pico injetados e fica em silêncio numa loja normal.
- **Pipeline:** corre de ponta a ponta e encontra as obras de Braga e a falha de Faro.
- **Dashboard:** todas as páginas abrem sem erros sobre um warehouse real, e os filtros
  alteram os números.

O GitHub Actions corre o lint e os testes, e depois sobe o projeto com Docker Compose e
verifica que o dashboard responde.

### Estrutura

```
src/quantum/
├── generate.py      dados de origem, com sazonalidade, eventos e defeitos
├── clean.py         leitura e limpeza, com relatório de qualidade
├── warehouse.py     carga no DuckDB e execução dos modelos SQL
├── calendar.py      feriados portugueses, saldos, Black Friday
├── ml/              previsão, segmentação, anomalias
├── export.py        Parquet para Power BI
├── profiling.py     perfil de CSVs carregados no dashboard
└── pipeline.py      orquestração
sql/                 dimensões, facto e marts
app/                 dashboard (Streamlit + Plotly)
tests/
```

## Próximos passos

- Carregamento incremental em vez de reconstruir o warehouse a cada execução
- Previsão por loja e categoria, com reconciliação com o total
- Orquestração agendada (Airflow ou Dagster) e alertas quando uma anomalia é detetada
- Ligação a uma fonte real através de um conector, mantendo o mesmo contrato de colunas

## Licença

[MIT](LICENSE)
