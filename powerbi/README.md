# Power BI

O pipeline exporta o modelo em estrela para `data/exports/powerbi/` em Parquet. Os tipos
(datas, decimais, inteiros) vêm definidos no ficheiro, por isso não há surpresas com
separadores decimais nem formatos de data ao importar.

## Obter os ficheiros

Com Docker, os ficheiros ficam no volume. Para os copiar para a pasta `exports/`:

```bash
docker compose cp pipeline:/data/exports/powerbi ./exports
```

Sem Docker, depois de `python -m quantum run`, estão em `data/exports/powerbi/`.

## Montar o relatório

1. **Obter dados > Parquet** e importar os sete ficheiros.
2. Em **Vista de modelo**, criar as relações (todas um-para-muitos, filtro num só sentido):

   | De (um)                              | Para (muitos)                       |
   |--------------------------------------|-------------------------------------|
   | `dim_date[date_key]`                 | `fct_sales[date_key]`               |
   | `dim_store[store_id]`                | `fct_sales[store_id]`               |
   | `dim_product[product_id]`            | `fct_sales[product_id]`             |
   | `dim_customer[customer_id]`          | `fct_sales[customer_id]`            |
   | `dim_customer[customer_id]`          | `ml_customer_segments[customer_id]` (um-para-um) |
   | `dim_date[date]`                     | `ml_forecast[date]`                 |

3. Marcar `dim_date` como tabela de datas (coluna `date`), para as funções de
   inteligência temporal funcionarem.
4. Criar as medidas de [`medidas.dax`](medidas.dax).
5. **Ver > Temas > Procurar temas** e escolher [`tema-quantum.json`](tema-quantum.json), que
   usa a mesma paleta do dashboard (segura para daltonismo).

## Tabelas

| Tabela                 | Grão                          | Notas |
|------------------------|-------------------------------|-------|
| `fct_sales`            | linha de encomenda            | valores sem IVA; `customer_id` vazio em vendas sem cartão de cliente |
| `dim_date`             | dia                           | feriados, saldos, Black Friday |
| `dim_store`            | loja                          | inclui coordenadas para mapas |
| `dim_product`          | produto                       | categoria, preço de tabela, custo, escalão de preço |
| `dim_customer`         | cliente                       | sem email; mês da primeira compra e escalão etário |
| `ml_customer_segments` | cliente                       | segmento RFM |
| `ml_forecast`          | dia futuro                    | previsão com intervalo de 80 % |
