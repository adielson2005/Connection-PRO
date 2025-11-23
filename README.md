# ConnectionPro

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0+-000000?logo=flask&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-7952B3?logo=bootstrap&logoColor=white)

> Plataforma social-profissional construída em Flask e preparada para escalar para milhões de usuários com experiências em tempo real, marketplace e recursos avançados de IA.

## Sumário
- [Visão Geral](#visão-geral)
- [Principais Diferenciais](#principais-diferenciais)
- [Stack Técnica](#stack-técnica)
- [Arquitetura Modular](#arquitetura-modular)
- [Funcionalidades por Domínio](#funcionalidades-por-domínio)
- [Preparando o Ambiente](#preparando-o-ambiente)
- [Comandos Essenciais](#comandos-essenciais)
- [Variáveis de Ambiente](#variáveis-de-ambiente)
- [Estrutura de Diretórios](#estrutura-de-diretórios)
- [Fluxos Críticos](#fluxos-críticos)
- [Qualidade, Segurança e Escalabilidade](#qualidade-segurança-e-escalabilidade)
- [Roadmap](#roadmap)
- [Contribuindo](#contribuindo)
- [Recursos Adicionais](#recursos-adicionais)

## Visão Geral
ConnectionPro é um ecossistema social-profissional completo com feed interativo, mensagens privadas, marketplace, vagas, cursos, eventos e painel analítico — tudo integrado a um sistema robusto de notificações e preferências do usuário. A aplicação combina uma arquitetura modular em Flask com Bootstrap 5 para entregar uma UI moderna, responsiva e extensível.

## Principais Diferenciais
- **Autenticação completa** com registro, login, verificação por e-mail e reset de senha.@app/__init__.py#9-63
- **Notificações centralizadas** com preferências individuais, contagem em tempo real e SSE para atualização instantânea.@README.md#125-134
- **Integração de IA** com provedores configuráveis (OpenRouter, Ollama ou automático), permitindo respostas assistidas dentro do produto.@config.py#34-39
- **Marketplace completo** com anúncios, compras e chat com vendedores.
- **Módulos de economia da atenção**: feed rico, comentários encadeados, sugestões de conexão e contagem de engajamento.@app/feed/routes.py#12-121
- **Painel administrativo CLI** para criação e promoção rápida de administradores via comando `flask create-admin`.@app/__init__.py#106-129

## Stack Técnica
### Backend
- Flask (fábrica de aplicação com blueprints, context processors e error handlers dedicados).@app/__init__.py#9-130
- Flask-SQLAlchemy e Flask-Migrate para ORM e controle de esquema.@app/extensions.py#1-12
- Flask-Login + Flask-WTF + CSRFProtect para segurança e UX fluida.@app/extensions.py#1-12
- Flask-Mail e email-validator para fluxo transacional de e-mails.@requirements.txt#1-10

### Frontend
- Bootstrap 5 com componentes customizados via templates Jinja2.
- Serviço de SSE para indicadores em tempo real (badge de notificações).

### Infra & Observabilidade
- Configurações hierarquizadas (`config.py`) com suporte a múltiplos ambientes e fallback seguro.@config.py#8-52
- Criação automática da base SQLite em dev e diretório de uploads versionado.@app/__init__.py#87-105
- Hooks CLI para administração e tarefas repetitivas com Click.@app/__init__.py#106-129

## Arquitetura Modular
```
┌──────────────┐
│ run.py       │  → ponto de entrada dev
└──────┬───────┘
       ↓
┌──────────────┐        ┌────────────────────────┐
│ create_app() │  →     │ Blueprints por domínio │
└──────┬───────┘        └────────────────────────┘
       ↓                  feed, messages, jobs, courses,
┌──────────────┐          marketplace, analytics, etc.
│ Extensions   │
└──────────────┘
```
- Fábrica `create_app` inicializa extensões e registra blueprints de forma desacoplada.@app/__init__.py#9-63
- Context processors enriquecem templates com dados globais (notificações não lidas, etc.).@app/__init__.py#64-77
- Tratadores de erro dedicados garantem UX consistente para 404/500.@app/__init__.py#78-105

## Funcionalidades por Domínio
- **Feed**: publicação com upload de imagem, curtidas, comentários em árvore e respostas encadeadas com notificações contextualizadas.@app/feed/routes.py#12-218
- **Mensagens**: threads 1:1 com alertas instantâneos para destinatários.
- **Conexões**: convites, aceite/rejeição, contagem dinâmica e sugestões de networking.
- **Marketplace**: anúncios, compra e chat com vendedor.
- **Vagas, Cursos, Eventos**: gestão de oportunidades com notificações automáticas ao criador.
- **Billing & Analytics**: estrutura pronta para monetização e métricas avançadas.
- **Notifications Service**: orquestra preferências, SSE e emissão de mensagens (@`app/notifications/service.py`).

## Preparando o Ambiente
### Requisitos
- Python 3.10+
- Pip
- (Opcional) SQLite pré-instalado para ambiente local

### Setup rápido
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Criando arquivo `.env`
```dotenv
FLASK_ENV=development
SECRET_KEY=dev-secret-change-me
SECURITY_PASSWORD_SALT=change-me-salt
SQLALCHEMY_DATABASE_URI=sqlite:///instance/app.db
MAIL_SERVER=smtp.example.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=seu-usuario
MAIL_PASSWORD=seu-segredo
MAIL_DEFAULT_SENDER=noreply@example.com
AI_PROVIDER=auto
```

## Comandos Essenciais
- **Iniciar a aplicação**: `python run.py` → http://127.0.0.1:5000.@run.py#1-6
- **Banco de dados**:
  ```powershell
  flask db init      # primeira vez
  flask db migrate -m "mensagem"
  flask db upgrade
  ```
- **Criar/atualizar administrador**:
  ```powershell
  flask create-admin --email admin@example.com --password "forte" --verify
  ```
  Atualiza senha e privilégios se usuário já existir, mantendo o fluxo seguro.@app/__init__.py#106-129

## Variáveis de Ambiente
| Variável | Descrição |
| --- | --- |
| `SECRET_KEY` | Assinatura de sessões e CSRF. |
| `SQLALCHEMY_DATABASE_URI` | URL do banco (SQLite, Postgres, etc.). |
| `MAIL_*` | Configurações SMTP para envio transacional.@config.py#16-24 |
| `SECURITY_PASSWORD_SALT` | Salt para tokens de e-mail seguro.@config.py#25-26 |
| `UPLOAD_FOLDER` | Diretório para uploads versionados.@config.py#27-29 |
| `AUTO_CREATE_DB` | Criação automática do banco em dev.@config.py#31-32 |
| `AI_PROVIDER`, `OPENROUTER_*`, `OLLAMA_*` | Seleção e credenciais para provedores de IA.@config.py#34-39 |

## Estrutura de Diretórios
```
CONNECTION PRO/
├── app/
│   ├── __init__.py
│   ├── extensions.py
│   ├── models.py
│   ├── <domínio>/routes.py
│   └── notifications/service.py
├── templates/
├── static/
├── migrations/
├── config.py
├── requirements.txt
├── run.py
└── README.md
```

## Fluxos Críticos
- **Autenticação & Sessão**: gerida por Flask-Login com carregamento lazy do usuário e segurança CSRF embutida.@app/__init__.py#19-31
- **Publicação e engajamento no feed**: operações transacionais com commits explícitos e notificações automáticas via `create_notification`.@app/feed/routes.py#12-193
- **Streaming de notificações**: SSE acessível em `/notifications/stream`, fornecendo contagem de não lidas com fallback seguro.@README.md#125-134

## Qualidade, Segurança e Escalabilidade
- **Segurança**: CSRF global, proteção por login e tokens assinados para operações sensíveis.@app/extensions.py#1-12
- **Boas práticas de banco**: uso de migrações versionadas com orientação para SQLite e Postgres.@README.md#145-158
- **Escalabilidade horizontal**: arquitetura modular e compatível com backends async via SSE e service worker opcional.@app/__init__.py#98-105
- **Observabilidade**: logs centralizados (Flask) e hooks CLI para ajustes rápidos.

## Roadmap
1. Notificações push (Web Push) e WebSockets em produção.
2. Preferências por canal (e-mail/push/in-app) e horários de silêncio.
3. Ferramentas de moderação e relatórios avançados.
4. Testes automatizados end-to-end e integração contínua.

## Contribuindo
1. Faça fork e crie um branch: `git checkout -b feature/sua-feature`.
2. Garanta que lint/migrações estejam consistentes.
3. Abra um PR descrevendo motivação, screenshots (se aplicável) e passos para testar.

## Recursos Adicionais
- [CHANGELOG](CHANGELOG.md): histórico de evolução.
- `app/utils.py`: utilitários de upload e helpers.
- `migrations/`: histórico completo do schema.
"# connectionpron"  
"# connectionpro"  
