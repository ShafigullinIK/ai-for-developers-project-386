# Работа с проектом

- Команды установки, запуска и проверок находятся в [README.md](README.md).
- Django обслуживает страницы и API. Контракт API меняется в `api/main.tsp`, а клиентский SDK обновляется командой сборки.
- Для сборки используй `mise run build`, для проверки типов после сборки — `mise exec -- npm run typecheck`. Тесты входят в `mise run check`. Запусти эту задачу перед завершением изменений.
- Для коммитов используй Conventional Commits, например `feat: add booking form`.

## Agent skills

- **Задачи и готовность** — [GitHub Issues и критерии старта](docs/agents/issue-tracker.md).
- **Метки** — [словарь ролей GitHub Issues](docs/agents/triage-labels.md).
- **Термины и решения** — [правила работы с глоссарием и ADR](docs/agents/domain.md).
- **Выбор навыка** — [каталог навыков проекта](.agents/README.md).
