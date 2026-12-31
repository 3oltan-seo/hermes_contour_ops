# Навыки для Hermes Agent

Девять независимых инструкций. Выбери нужные папки и скопируй каждую вместе с вложенными файлами.

| Навык | Что делает | Что понадобится |
|---|---|---|
| infra/reading-threshold | Помогает читать большие файлы по частям и проверять результаты делегирования | Для команд в примере нужна Unix-оболочка |
| infra/backup-infrastructure | Помогает выбрать схему копирования и проверить восстановление | По задаче — macOS, NAS, SSH, restic или клиент БД |
| infra/secret-guard | Блокирует `git push` при секретах или личной почте в коммитах | Git, bash (без внешних сканеров) |
| content/doodle-maker | Рисует иллюстрации на Canvas и проверяет PNG | Python, Playwright, Chromium, Pillow |
| content/markdown-to-pdf | Готовит HTML и печатает PDF с необязательным футером | Python 3.9+, Chrome или Chromium |
| content/russian-text-normalization | Приводит русские названия событий к именительному падежу | Python, pymorphy3 и русские словари |
| biz/lean-canvas-pitch | Собирает одностраничный питч из заметок | Для печати можно использовать Chrome |
| biz/upstream-engagement | Помогает разобрать обсуждение и подготовить ответ | Для команд нужен авторизованный GitHub CLI |
| meta/open-source-publish | Проверяет материалы перед открытой публикацией | Для проверки истории нужен Git |

## Установка

Распакуй архив и открой терминал в каталоге с этим README. Для стандартного профиля
пример использует `~/.hermes/skills`. Для другого профиля заранее укажи его каталог
навыков в SKILLS_DIR. Пример для Bash копирует один навык и пропускает существующие папки.

```bash
dest="${SKILLS_DIR:-${HERMES_HOME:-$HOME/.hermes}/skills}"
mkdir -p "$dest" && (
  for src in infra/reading-threshold; do
    target="$dest/${src##*/}"
    if [ -e "$target" ] || [ -L "$target" ]; then
      echo "Уже существует: $target"
      continue
    fi
    cp -R "$src" "$target" || exit 1
  done
)
```

Для установки всего набора замени `infra/reading-threshold` в цикле на `infra/* content/* biz/* meta/*`.
Начни новую сессию Hermes и проверь список навыков через `hermes skills list`.
Например, попроси агента применить reading-threshold для поиска ошибок в большом журнале.
Копирование не устанавливает внешние программы. Команды для отдельных задач приведены в SKILL.md.
Для удаления убери только добавленную папку навыка из каталога профиля.

## Лицензия

[MIT](LICENSE)
