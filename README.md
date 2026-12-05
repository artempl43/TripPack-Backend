# TripPack

REST API для планирования поездок и составления списков вещей.

## Возможности

- Создание и редактирование поездок.
- Управление списками вещей.
- Отслеживание прогресса сборов.
- Копирование предыдущих поездок.

## Запуск

Скачивание Docker-образа:

```bash
docker pull ghcr.io/artempl43/trippack-backend:latest
```

Запуск контейнера:

```bash
docker run -d --name trippack -p 127.0.0.1:8000:8000 -v trippack_data:/data -e DATABASE_URL=sqlite:////data/trippack.sqlite3 ghcr.io/artempl43/trippack-backend:latest
```

Данные сохраняются в именованном томе `trippack_data`.

Для Git Bash на Windows перед командой `docker run` необходимо добавить `MSYS_NO_PATHCONV=1`.


## Документация API

- [Публичная документация](https://artempl43.github.io/TripPack-Backend/)
- [Swagger UI запущенного сервера](http://localhost:8000/docs)