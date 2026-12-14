# Energia como arma

Página do projeto final de Visualização de Dados (Pós-Graduação 2026.2): **quem ganha, quem paga e quem manda nas guerras Rússia × Ucrânia e EUA × Irã**. São sete visões coordenadas, em quatro capítulos (Quem ganha, Quem paga, Quem manda e Brasil), com dados abertos do Anuário Estatístico 2026 da ANP, o Brent diário da EIA e uma linha do tempo de 41 ações codificadas por tipo.

O código dos gráficos é um notebook do **Observable** no formato aberto do [Notebook Kit](https://observablehq.com/notebook-kit/) (Notebooks 2.0), escrito com **D3.js v7** e **d3-sankey**. O mesmo arquivo é editado como notebook e publicado como site estático no **GitHub Pages**.

## Estrutura

```
docs/index.html            o notebook: dados, estado compartilhado, as 7 visões e o texto
docs/template.html         moldura da página (cabeçalho HTML, fontes)
docs/estilo.css            estilos da página e dos gráficos
docs/data/                 dados tratados que a página lê (gerados pelo script abaixo)
prep/preparar_dados.py     pipeline em pandas: tabelas da ANP → docs/data/*.json
prep/transcrito/           transcrição provisória das tabelas da ANP (ver "Dados")
prep/anp/                  lugar dos CSVs oficiais da ANP (ver LEIA-ME.txt)
prep/fontes/               Brent diário, geometrias Natural Earth e pontos de rótulo
prep/eventos.csv           linha do tempo de ações (protocolo abaixo)
build.mjs                  gera dist/ com d3, Inputs e d3-sankey empacotados, sem CDN
.github/workflows/pages.yml  publica no GitHub Pages a cada push na branch main
```

## Rodar no seu computador

Requer Node.js 22.12 ou mais recente.

```sh
npm install
npm run dev      # pré-visualização ao vivo: abra o endereço mostrado no terminal
npm run build    # gera o site em dist/
python3 -m http.server -d dist 8000   # para ver o site gerado em http://localhost:8000
```

`npm run dev` usa o servidor do Notebook Kit, que busca d3 e Inputs no CDN esm.sh; `npm run build` os empacota a partir de `node_modules`, para que a página publicada não dependa de CDN no dia da apresentação.

## Editar o notebook

Cada célula é um `<script>` dentro de `<notebook>`, com o conteúdo recuado em quatro espaços: `type="module"` para JavaScript e `type="text/markdown"` para texto. As variáveis declaradas no nível de cima de uma célula ficam visíveis nas outras, e as células reagem às mudanças, como no Observable. No macOS, o [Observable Desktop](https://observablehq.com/notebook-kit/desktop) abre `docs/index.html` diretamente (Arquivo > Abrir).

O estado compartilhado entre as visões fica em `estado` (país, energético, anos, período, tipos de ação e filtro do perfil). Para mudar algo de qualquer célula: `estado.set("pais", "RUS")`.

## Publicar no GitHub Pages

1. Crie um repositório no GitHub (por exemplo, `energia-como-arma`) e envie estes arquivos para a branch `main`.
2. No repositório, vá em **Settings > Pages** e, em *Build and deployment*, escolha **Source: GitHub Actions**.
3. Cada push na `main` roda o workflow, que instala as dependências, gera `dist/` e publica em `https://<seu-usuário>.github.io/energia-como-arma/`. O andamento aparece na aba **Actions**.

## Dados

Os arquivos de `prep/transcrito/` foram montados por leitura automatizada dos CSVs da ANP em 22/10/2026 e 24/11/2026; as duas leituras coincidem nos 396 valores em comum. Antes da entrega, troque-os pelos oficiais:

1. Baixe os CSVs listados em `prep/anp/LEIA-ME.txt` para `prep/anp/`, com os nomes originais.
2. Rode:

   ```sh
   pip install -r prep/requirements.txt
   python3 prep/preparar_dados.py --baixar-brent
   ```

3. Confira em `docs/data/metadados.json` se `fontes_anp` mostra `oficial` para todas as tabelas e faça o push.

O script calcula o saldo (produção − consumo), deixa fora das visões de saldo os produtores cujo consumo a ANP agrega por região (Nigéria, Angola, Líbia etc.) e trata como zero a produção não discriminada de países consumidores (Japão, Coreia do Sul, Alemanha etc.). As Tabelas 2.43, 2.59, 2.60 e 2.64, usadas só no capítulo Brasil, vêm de `prep/transcrito/brasil_series.csv` e `tabela2-59_diesel_2025.csv`.

## Linha do tempo (`prep/eventos.csv`)

| Coluna | Conteúdo |
| --- | --- |
| `id` | número estável do evento |
| `data` | AAAA-MM-DD |
| `evento`, `descricao` | título curto e uma frase |
| `ator` | quem agiu |
| `eua` | 1 se os EUA são o ator ou uma das partes; 0 se não |
| `conflito` | Rússia × Ucrânia, EUA × Irã, Ambos, Energia em geral ou Mercado |
| `instrumento` | militar, sanção, tarifa, isenção, acordo ou estoques |
| `tipo` | `unilateral`, `bilateral` ou `multilateral` (definições na página, seção Método) |
| `fonte`, `url` | referência e link |
| `status` | `proposta` (os 11 da proposta), `rascunho` (a revisar) ou `revisado` |

Todos os 41 eventos estão `revisado`. O autor codificou o tipo de ação e a participação dos EUA às cegas, e a codificação preliminar, feita pelo Claude Opus, serviu de revisão: kappa de Cohen de 0,72 no tipo (34 de 41 iguais) e de 0,77 na participação dos EUA (37 de 41). As 10 divergências foram resolvidas pelas definições do protocolo. As duas codificações e a decisão de cada divergência estão em `prep/codificacao_kappa.csv`; `python3 prep/kappa.py` refaz o kappa, o indicador de H2 e os recortes por critério de inclusão.

**Critério de inclusão.** Entram ações de Estados, coalizões ou organizações internacionais entre 24/02/2022 e 17/11/2026, de três classes: (1) ações militares dos dois conflitos ou com efeito declarado sobre petróleo e gás; (2) decisões sobre petróleo e gás — sanções, tetos de preço, tarifas e isenções, cotas de produção, estoques e controle de rotas; (3) marcos de negociação — tréguas, cúpulas, propostas e recusas. Cada evento precisa de fonte identificável. Ficam de fora movimentos de mercado sem decisão de um Estado e declarações sem ato. A lista não é um censo, e sim uma seleção orientada por esse critério, e o resultado de H2 depende dela: a queda das decisões multilaterais com participação dos EUA aparece em todos os recortes, mas só é estatisticamente significativa quando as ações militares entram. Com os 41 eventos, a parcela cai de 43% para 5% (Fisher, p = 0,042); só com os eventos ligados aos dois conflitos, de 50% para 6% (p = 0,046); sem as ações militares, de 50% para 7% (p = 0,061); só com sanções, tarifas, isenções e estoques, de 50% para 12% (p = 0,25).

A página lê o arquivo a cada build: basta editar, rodar `python3 prep/preparar_dados.py` e publicar.

## Decisões em relação à proposta

- **Dispersão.** A proposta cruzava saldo com ganho estimado, mas o ganho é calculado a partir do próprio saldo; os pontos cairiam numa reta por construção, e a visão não poderia refutar H4. Ela passou a comparar o saldo no início e no fim do período, e a renda estimada ficou nas barras ④.
- **Um notebook, não vários iframes.** Embutir células do observablehq.com em iframes separaria as visões em runtimes diferentes, e a coordenação entre elas deixaria de funcionar. Com o Notebook Kit, as sete visões compartilham um só estado.
- **Narrativa guiada sem Scrollama.** Os botões com seta em cada hipótese ajustam o estado e levam à visão correspondente; o modo exploração esconde o texto.

## Fontes

ANP, Anuário Estatístico 2026 — Dados Abertos. EIA, Europe Brent Spot Price FOB (RBRTE), via [datasets/oil-prices](https://github.com/datasets/oil-prices). Natural Earth, Admin 0 — Countries 1:110m (pacote `world-atlas`). Eventos: fontes listadas em `prep/eventos.csv`.
