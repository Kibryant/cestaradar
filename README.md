# 🛒 CestaRadar

**Monitoramento e análise de preços da cesta básica no Brasil.**

O CestaRadar coleta preços de alimentos da cesta básica em supermercados, armazena em banco de dados, processa os dados e disponibiliza dashboards interativos para análise de preços e inflação local.

---

## 📑 Índice

- [Arquitetura](#-arquitetura)
- [Tecnologias](#-tecnologias)
- [Estrutura do Projeto](#-estrutura-do-projeto)
- [Como Rodar](#-como-rodar)
- [API](#-api)
- [Dashboard](#-dashboard)
- [Dados Coletados](#-dados-coletados)
- [Como Contribuir](#-como-contribuir)

---

## 🏗️ Arquitetura

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Scraper    │────▶│  PostgreSQL  │◀────│   FastAPI    │◀────│  Streamlit   │
│   (Scrapy)   │     │   Database   │     │     API      │     │  Dashboard   │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
       │                    ▲
       │              ┌─────┴──────┐
       └─────────────▶│  Pipeline  │
                      │  (Pandas)  │
                      └────────────┘
```

**Fluxo:**

1. O **Scraper** coleta preços de supermercados e salva no **PostgreSQL**
2. O **Pipeline** limpa, padroniza e transforma os dados
3. A **API** expõe os dados via endpoints REST
4. O **Dashboard** consome a API e exibe visualizações interativas

---

## 🛠️ Tecnologias

| Componente     | Tecnologia             |
| -------------- | ---------------------- |
| Web Scraping   | Scrapy, BeautifulSoup  |
| Processamento  | Pandas, NumPy          |
| Banco de Dados | PostgreSQL, SQLAlchemy |
| API            | FastAPI, Uvicorn       |
| Dashboard      | Streamlit, Plotly      |
| Infraestrutura | Docker, Docker Compose |

---

## 📁 Estrutura do Projeto

```
cestaradar/
├── api/                        # FastAPI backend
│   ├── main.py                 # App entry point, CORS, lifespan
│   └── routes.py               # Endpoints REST
├── scraper/                    # Web scraping com Scrapy
│   ├── spiders/
│   │   └── cestabasica_spider.py  # Spider principal
│   ├── items.py                # Definição de items
│   ├── pipelines.py            # Limpeza + persistência
│   └── settings.py             # Configurações Scrapy
├── data_pipeline/              # Processamento de dados
│   ├── clean_data.py           # Limpeza e deduplicação
│   └── transform_data.py       # Agregações e análises
├── database/                   # Camada de dados
│   ├── models.py               # Modelos SQLAlchemy (ORM)
│   ├── connection.py           # Engine + Session
│   └── init_db.py              # Criação de tabelas + seed
├── dashboards/                 # Visualizações
│   └── dashboard.py            # Dashboard Streamlit
├── scripts/                    # Automação
│   ├── run_scraper.py          # Executar scraper
│   └── run_pipeline.py         # Executar pipeline
├── docker/                     # Infraestrutura
│   ├── Dockerfile
│   └── docker-compose.yml
├── requirements.txt
├── scrapy.cfg
├── .env.example
└── README.md
```

---

## 🚀 Como Rodar

### Pré-requisitos

- **Docker** e **Docker Compose** instalados

### 1. Clone o repositório

```bash
git clone https://github.com/seu-usuario/cestaradar.git
cd cestaradar
```

### 2. Configure o ambiente

```bash
cp .env.example .env
# Edite .env se necessário
```

### 3. Suba todos os serviços

```bash
docker compose -f docker/docker-compose.yml up --build
```

Isso vai iniciar:

- **PostgreSQL** na porta `5432`
- **Scraper** (coleta dados e encerra)
- **API** em `http://localhost:8000`
- **Dashboard** em `http://localhost:8501`

### 4. Acesse

| Serviço    | URL                        |
| ---------- | -------------------------- |
| API Docs   | http://localhost:8000/docs |
| Dashboard  | http://localhost:8501      |
| API Health | http://localhost:8000/     |

---

### Rodando localmente (sem Docker)

```bash
# Crie um virtualenv
python -m venv venv
source venv/bin/activate

# Instale dependências
pip install -r requirements.txt

# Configure o PostgreSQL local no .env
# POSTGRES_HOST=localhost

# Inicialize o banco e rode o scraper
python scripts/run_scraper.py --days 30

# Rode a API
uvicorn api.main:app --reload --port 8000

# Rode o dashboard (em outro terminal)
streamlit run dashboards/dashboard.py
```

---

## 📡 API

### Endpoints disponíveis

| Método | Endpoint               | Descrição                        |
| ------ | ---------------------- | -------------------------------- |
| GET    | `/`                    | Health check                     |
| GET    | `/products`            | Lista todos os produtos          |
| GET    | `/stores`              | Lista todos os supermercados     |
| GET    | `/prices`              | Preços com filtros opcionais     |
| GET    | `/price-history`       | Histórico de preços              |
| GET    | `/analytics/inflation` | Índice de inflação local         |
| GET    | `/analytics/cheapest`  | Ranking de supermercados baratos |
| GET    | `/analytics/alerts`    | Alertas de variação de preço     |

### Exemplos

```bash
# Listar produtos
curl http://localhost:8000/products

# Preços do arroz em São Paulo
curl "http://localhost:8000/prices?product=arroz&city=São Paulo"

# Histórico de 60 dias
curl "http://localhost:8000/price-history?days=60"

# Top 5 supermercados mais baratos
curl "http://localhost:8000/analytics/cheapest?top=5"

# Alertas com variação > 5%
curl "http://localhost:8000/analytics/alerts?threshold=5"
```

Documentação interativa completa: **http://localhost:8000/docs**

---

## 📊 Dashboard

O dashboard oferece 6 páginas interativas:

| Página                      | Descrição                                   |
| --------------------------- | ------------------------------------------- |
| 📊 Visão Geral              | KPIs, preço médio por produto, distribuição |
| 📈 Histórico de Preços      | Evolução temporal com filtros               |
| 🏙️ Preços por Cidade        | Comparação entre cidades + heatmap          |
| 🏪 Ranking de Supermercados | Supermercados mais baratos                  |
| 🔔 Alertas de Preço         | Produtos com variação significativa         |
| 📉 Índice de Inflação       | Inflação local baseada na cesta básica      |

---

## 📦 Dados Coletados

### Produtos monitorados

| Produto                | Categoria  |
| ---------------------- | ---------- |
| Arroz (5kg)            | Grãos      |
| Feijão Carioca (1kg)   | Grãos      |
| Óleo de Soja (900ml)   | Óleos      |
| Açúcar Cristal (1kg)   | Doces      |
| Café em Pó (500g)      | Bebidas    |
| Leite Integral (1L)    | Laticínios |
| Farinha de Trigo (1kg) | Farinhas   |
| Macarrão Espaguete     | Massas     |
| Sal Refinado (1kg)     | Temperos   |
| Manteiga (200g)        | Laticínios |
| Pão Francês (kg)       | Padaria    |
| Carne Bovina (kg)      | Carnes     |

### Cidades cobertas

São Paulo, Rio de Janeiro, Belo Horizonte, Curitiba, Porto Alegre, Salvador, Recife, Brasília, Fortaleza, Manaus.

### Exemplo de dado coletado

```json
{
  "product_name": "Arroz (5kg)",
  "price": 24.9,
  "store_name": "Carrefour",
  "city": "São Paulo",
  "state": "SP",
  "collected_at": "2026-03-10"
}
```

---

## 🤝 Como Contribuir

1. **Fork** o repositório
2. Crie uma branch: `git checkout -b feature/nova-funcionalidade`
3. Faça suas alterações e commit: `git commit -m 'feat: adiciona nova funcionalidade'`
4. Push para a branch: `git push origin feature/nova-funcionalidade`
5. Abra um **Pull Request**

### Sugestões de contribuição

- 🕷️ Adicionar novos spiders para supermercados específicos
- 🏙️ Incluir mais cidades no monitoramento
- 📊 Criar novas visualizações no dashboard
- 🧪 Adicionar testes unitários e de integração
- 📱 Criar notificações (Telegram, email) para alertas de preço
- 🗺️ Implementar mapa geográfico interativo

### Convenções

- Use **type hints** em todo código Python
- Siga **PEP 8** para estilo de código
- Docstrings em todas as funções públicas
- Commits seguindo [Conventional Commits](https://www.conventionalcommits.org/)

---

## 🚀 Como Fazer o Deploy

Como o projeto já está **100% containerizado com Docker**, o deploy é muito simples em qualquer provedor de Cloud que suporte VPS (Virtual Private Server).

### Recomendação de Hospedagem (VPS)

- **DigitalOcean** (Droplet básico - US$ 6 a US$ 12/mês)
- **Hetzner** (Cloud V-Server - € 4 a € 7/mês) - _Melhor custo-benefício_
- **Linode / Akamai** ou **Vultr**
- **AWS EC2** (Instância `t3.small` ou `t3.medium`)

> **Importante:** Como os scrapers utilizam **Playwright/Chromium** em modo headless para renderizar as páginas pesadas do Pão de Açúcar, Extra e Assaí, recomenda-se um servidor com pelo menos **2GB de RAM** (idealmente 4GB) para evitar travamentos por falta de memória durante a coleta.

### Passo a Passo (Linux Ubuntu/Debian)

1. **Acesse sua VPS via SSH:**

   ```bash
   ssh root@seu_ip_aqui
   ```

2. **Instale o Git, Docker e o Docker Compose:**

   ```bash
   apt update && apt upgrade -y
   apt install git docker.io docker-compose-v2 -y
   systemctl enable --now docker
   ```

3. **Clone o seu repositório:**

   ```bash
   git clone https://github.com/SEU_USUARIO/cestaradar.git
   cd cestaradar
   ```

4. **Configure as Variáveis de Ambiente:**

   ```bash
   cp .env.example .env
   nano .env
   # Troque as senhas padrão do PostgreSQL para senhas fortes.
   ```

5. **Inicie os Serviços:**

   ```bash
   docker compose -f docker/docker-compose.yml up -d --build
   ```

6. **Liberar Portas no Firewall (Opcional, porém recomendado):**
   Certifique-se de que o firewall da sua VPS (ou AWS Security Group) permite acesso às portas:
   - `8000` (API FastAPI)
   - `8501` (Dashboard Streamlit)

### Configurando Domínio e HTTPS (Produção Real)

Para colocar a aplicação em produção profissionalmente com um domínio (ex: `cestaradar.com.br`) e HTTPS seguro:

1. Aponte o DNS do seu domínio para o IP da sua VPS.
2. Instale o **Nginx** na frente do Docker e configure-o como **Reverse Proxy** para redirecionar o tráfego da porta `80/443` para a porta `8501` do Streamlit e `8000` da API.
3. Instale o **Certbot (Let's Encrypt)** para gerar um certificado SSL gratuito:
   ```bash
   apt install nginx certbot python3-certbot-nginx
   certbot --nginx -d cestaradar.com.br
   ```

---

## 📄 Licença

Este projeto é open source sob a licença **MIT**.

---

<p align="center">
  Feito com ❤️ para ajudar brasileiros a economizar na cesta básica.
</p>
