# Changelog

Todas as mudanças relevantes neste repositório.

## [Unreleased]
- Melhorias contínuas de UX/UI e performance.

## [2025-11-11] Notificações robustas + Comentários encadeados
- Feed:
  - Curtir comentários (`comment_like`).
  - Responder comentários com threads (`parent_id`).
  - Contagem de curtidas em comentários.
- Notificações:
  - Emissão centralizada para: `post_like`, `post_comment`, `comment_like`, `comment_reply`, `connection_request`, `connection_accepted`, `connection_rejected`, `message_new`, `purchase`, `marketplace_message`, `event_registration`, `job_application`, `course_enrollment`.
  - Campo `Notification.url` para links contextuais.
  - Preferências por tipo via `NotificationPreference` (opt‑in/out por usuário).
  - Botão "Marcar todas como lidas".
  - SSE (Server‑Sent Events) para atualizar badge de notificações em tempo real no navbar.
- Migrações:
  - Ajustes para SQLite (FK nomeadas, guardas para colunas já existentes, limpeza de `_alembic_tmp_*`).
  - Migração idempotente para `notification.url` e criação condicional de `notification_preference`.
- UI:
  - Badge de não lidas no menu principal com atualização em tempo real.
  - Lista de notificações com links contextuais.

## [2025-10] Base do projeto
- Autenticação (registro, login, logout), verificação de e‑mail, reset de senha.
- Páginas iniciais e estrutura de blueprints.
- Configuração do Alembic/Flask‑Migrate.
