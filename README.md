# IPFS на Flask и PostgreSQL

## Структура проекта

- `ipfs_node/` — HTTP API, хранение блоков и репликация.
- `uploader/` — Flask-приложение и страница загрузки файлов.
- `tests/` — модульные и интеграционные тесты.
- `docs/` — OpenAPI для [IPFS-ноды](docs/ipfs_node.yaml) и [Uploader](docs/uploader.yaml).

## Запуск

Запустите Docker и выполните из корня проекта:

```bash
docker compose up --build -d
```

Три ноды доступны на портах `8001`, `8002` и `8003`. Чтобы загрузить файлы через браузер, откройте [Uploader](http://127.0.0.1:8000) и перетащите их на страницу.

## Работа с API

Выполняйте команды в одном терминале.

**1. Загрузить файл на первую ноду**

```bash
curl -fsS -X PUT -F 'file=@README.md' http://127.0.0.1:8001/files
```

**2. Скачать файл со второй ноды**

Вместо `...` подставьте значение поля `cid` из ответа.

```bash
CID='...'
curl -fsS "http://127.0.0.1:8002/files/$CID" -o copy.md
cmp README.md copy.md && echo "Файлы совпадают"
```

**3. Получить манифест**

```bash
curl -fsS "http://127.0.0.1:8002/manifests/$CID"
```

**4. Скачать блок**

Вместо `...` подставьте один из CID из массива `chunks` в манифесте.

```bash
BLOCK='...'
curl -fsS "http://127.0.0.1:8002/blocks/$BLOCK" -o block.bin
```

## Тесты

Установите `uv`. Для интеграционных тестов включите Docker. Тесты сами запустят контейнеры.

```bash
uv run pytest -v                            # Все тесты
uv run pytest tests/test_storage.py -v      # Модульные
uv run pytest tests/test_replication.py -v  # Интеграционные
```

## Добавление ноды

1. В разделе `services` файла `compose.yaml` скопируйте сервисы `ipfs-node-3` и `postgres-3`.
2. В копиях замените `ipfs-node-3`, `postgres-3` и `data-3` на `ipfs-node-4`, `postgres-4` и `data-4`. Оставьте `IPFS_PEER` без изменений.
3. Укажите порт `127.0.0.1:8004:5000` и добавьте `data-4:` в общий раздел `volumes`.
4. Повторите `docker compose up --build -d`.

Для автообнаружения нумеруйте ноды подряд, без пропусков.

## Остановка

```bash
docker compose down
```

Данные сохранятся в томах PostgreSQL.
