# reclaim

CLI-инструмент forensic-класса для безопасного восстановления данных с SD-карт, USB-флешек и SSD на Linux.

Проект родился из реального кейса: восстановление фото и видео с повреждённой SD-карты Android. Ручной процесс был осмыслен, задокументирован и превращён в воспроизводимый автоматизированный пайплайн.

> **Принцип**: после создания образа инструмент никогда не работает напрямую с устройством. Только образ. Только read-only.

---

## Что умеет

- Проверяет готовность системы перед запуском (preflight): права, зависимости, место на диске, защита от случайного выбора системного диска
- Создаёт побайтовый образ устройства через `ddrescue` — устойчиво к ошибкам чтения
- Анализирует структуру разделов через `fdisk` и монтирует образ в read-only режиме
- Извлекает файлы по двум профилям:
  - `MEDIA_ONLY` — фото и видео (jpg, png, heic, mp4, mov и др.)
  - `MEDIA_DOCS` — медиа + документы (pdf, txt, json и др.)
- Запускает PhotoRec как fallback если файловая система повреждена
- Дедуплицирует результат по SHA256
- Генерирует Markdown-отчёт по итогам каждого кейса
- Изолирует каждый запуск в отдельную директорию с временной меткой

---

## Стек

- **Python 3.12+**
- [Pydantic](https://docs.pydantic.dev/) + [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) — модели данных и конфиг из `.env`
- [uv](https://github.com/astral-sh/uv) — управление зависимостями
- Системные утилиты: `ddrescue`, `fdisk`, `lsblk`, `mount`, `umount`, `file`, `photorec` (опционально)

---

## Требования

- Linux (Ubuntu 22.04+)
- Python 3.12+
- Запуск от root (`sudo`)
- Установленные утилиты:

```bash
sudo apt install gddrescue fdisk util-linux
# Опционально для PhotoRec fallback:
sudo apt install testdisk
```

---

## Установка

```bash
git clone https://github.com/Evil2997/reclaim.git
cd reclaim
uv sync
```

---

## Настройка

Скопируй `.env.example` в `.env` и заполни:

```bash
cp .env.example .env
```

```env
RECLAIM_DEVICE_PATH=/dev/mmcblk0
RECLAIM_CASE_TAG=my_sdcard
RECLAIM_PROFILE=MEDIA_ONLY          # или MEDIA_DOCS
RECLAIM_STRICT_MODE=true
RECLAIM_PHOTOREC_FALLBACK=true
RECLAIM_BASE_CASES_DIR=/home/user/reclaim_cases
RECLAIM_COPY_MAX_BYTES=0            # 0 = без лимита
```

---

## Запуск

```bash
sudo uv run python main.py
```

Скрипт требует прав root — они нужны для монтирования образа и чтения блочного устройства.

---

## Структура вывода

Каждый запуск создаёт изолированный кейс:

```
~/reclaim_cases/
└── 2026-03-15_120530_my_sdcard/
    └── mmcblk0_Samsung_ABC123/
        ├── image/
        │   ├── disk.img          # образ устройства
        │   └── ddrescue.log      # лог ddrescue
        ├── mount/                # точка монтирования (временная)
        ├── extracted/
        │   ├── READY/            # файлы готовые к использованию
        │   └── TRY_REPAIR/       # файлы требующие проверки
        ├── photorec/             # результат PhotoRec (если запускался)
        ├── report/
        │   └── REPORT.md         # итоговый отчёт
        └── tmp/
```

---

## Пайплайн

```
PREFLIGHT → IMAGING → MOUNTING → EXTRACTION → PHOTOREC → DEDUPE → REPORT
```

Каждая стадия независима. Оркестрация только в `reclaim.py`. Сервисы не управляют пайплайном — только выполняют свою задачу.

Если монтирование не удалось — PhotoRec запускается как fallback и ищет файлы по сигнатурам напрямую в образе, игнорируя повреждённую файловую систему.

---

## Профили извлечения

| Профиль | Что извлекается |
|---|---|
| `MEDIA_ONLY` | Фото и видео: `image/*`, `video/*` |
| `MEDIA_DOCS` | Медиа + документы: pdf, json, txt, xml и др. |

---

## Структура проекта

```
main.py
reclaim__app/
    constants.py          # константы, MIME-типы, имена директорий
    models.py             # Pydantic-модели (Preflight, Pipeline, Stages)
    paths.py              # единственный источник truth по структуре путей
    settings.py           # конфиг из .env
    preflight.py          # проверки перед запуском
    reclaim.py            # оркестратор пайплайна
    services/
        imaging.py        # ddrescue, lsblk, размонтирование
        mounting.py       # fdisk, loop mount
        extraction.py     # копирование файлов, SHA256 дедупликация
        photorec_runner.py
        report.py         # генерация REPORT.md
```

---

## Предупреждения

- Инструмент требует `sudo`. Убедитесь что указываете правильное устройство — скрипт проверяет, что цель не является системным диском, но финальная ответственность на пользователе.
- Свободное место на диске должно быть не менее **2× размера восстанавливаемого устройства** (для образа + извлечённых файлов).
- PhotoRec запускается в интерактивном режиме — потребуется ручное подтверждение настроек.
