# YouTube Uploader — демон для загрузки видео

## Настройка (один раз)

1. Google Cloud Console → создать проект
2. Включить YouTube Data API v3
3. OAuth consent screen → Test users → добавить себя
4. Credentials → Create OAuth client → Desktop app → скачать JSON → переименовать в `client_secrets.json` и положить рядом с этим файлом
5. Верифицировать проект (телефонная верификация в OAuth consent screen) — нужно для видео >1 часа
6. `python main.py` — откроется браузер для логина