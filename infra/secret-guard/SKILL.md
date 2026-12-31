---
name: secret-guard
description: "Gate перед push: секрет-скан + identity. fail-closed."
version: 1.0.0
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Git, Secret Scan, Identity, Pre-push, Quality Gate, Publishing]
---

# Secret Guard — gейт перед push (секреты + identity)

Автоматический `pre-push`-хук для Git: блокирует публикацию, если в выносимых
коммитах есть секреты/привязки личного контура **или** в author/committer email
утекла личная почта. fail-closed: любая находка → push отменён.

## When to Use

- Перед любой выкладкой наружу (публичный/open-source репо, чужой контур).
- Как постоянная страховка на репо, которые заведомо будут публиковаться.
- Аудит уже утёкшей истории (разово, через тот же скрипт без установки).

## Что ловит (два слоя)

1. **Secret scan** — позитивный grep по диффу новых коммитов: токены
   (`ghp_`, `gho_`, `github_pat_`, `AKIA`/`ASIA`, `AIza`, `sk-`, `xox*`, `password=`),
   внутренние IP (`10.x`, `192.168.x`, `100.x`), пути `~/.hermes`, `<host>.ts.net`.
2. **Identity gate** — `author`/`committer` email каждого нового коммита сверяется
   с allowlist. Личная почта (gmail/yandex/icloud/outlook/protonmail) блокируется.

Ключевой сдвиг от «сканировать файлы»: commit-metadata (`user.email`) — ТОТ ЖЕ
канал утечки, что и содержимое. Почта уходит в историю навсегда; фильтрация
веб-интерфейсом («Keep my email private») её не переписывает.

## Установка

На один репо:

```bash
ln -s /abs/path/scripts/pre-push .git/hooks/pre-push
```

Глобально на все репо (осторожно — зацепит и личные/приватные):

```bash
git config --global core.hooksPath /abs/path/git-hooks
```

## Конфигурация

- По умолчанию разрешён только GitHub noreply (`*.users.noreply.github.com`).
- Репо-локально расширить allowlist:
  ```bash
  git config secrets.allowedIdentityDomains "users.noreply.github.com your.corp"
  ```
- Временный осознанный обход (только по вердикту владельца):
  ```bash
  git push --no-verify
  ```

## Исправление при блокировке

Личная почта в новых коммитах:

```bash
git -C <repo> config user.email "<id>+<user>@users.noreply.github.com"
git -C <repo> config user.name  "<публичный-псевдоним>"
# переоформить ещё не запущенные коммиты, либо начать ветку заново
```

Почта уже утекла в историю: правки истории (`filter-repo` + force-push) **недостаточно** —
форки/клоны/кэш GitHub хранят старое дерево. Лечится пересозданием репо с чистого дерева.

## Pitfalls

1. **Секрет-скан по файлам НЕ ловит утечку через git-историю.** Почта уходит в
   commit-metadata из `git config`, это не grep по содержимому — потому здесь два слоя.
2. **Не отсеивай «шум» чёрным списком** (`grep -viE 'placeholder|your-|…'`). Такой фильтр
   вырезает и реальные привязки (пути, cron-id, хеши). Сканируй позитивным grep —
   совпадение и есть находка, разбор «секрет vs плейсхолдер» вручную по каждому.
3. **Ложный 0 — повод перепроверить паттерн, а не вывод «чисто».** При сомнении
   прочитай 1–2 самых рискованных файла целиком.
4. **`--no-verify` — не штатный путь.** Обход только осознанный и задокументированный;
   регулярный обход = гейт не работает.
5. **Windows: symlink для хука не работает в Git for Windows.** Копировать файл
   (`cp scripts/pre-push .git/hooks/pre-push`), а не линковать.

## Verification

- [ ] `bash -n pre-push` без ошибок синтаксиса
- [ ] `chmod +x` (linux/macos) установлен
- [ ] Коммит с `ghp_…`/`AKIA…`/`192.168.x`/`~/.hermes` → push заблокирован (exit 1)
- [ ] Коммит с `*.users.noreply.github.com` → push пропущен (exit 0)
- [ ] Коммит с личной почтой (gmail и т.п.) → push заблокирован (exit 1)
