# Backend / nginx
### Django server
Для debug:
```shell
poetry run python manage.py runserver 8008 
```
Для production:
```shell
gunicorn app_project.wsgi:application --bind 127.0.0.1:8008 --workers 3
```
### Celery
```shell
set PYTHONPATH=C:\Users\your_user\PycharmProjects\work_backend\backend
cd backend
celery -A celery_config:app worker -l info
```
Или (для debug)
```shell
celery -A celery_config:app worker -l info -P solo
celery -A celery_config:app worker -l info --pool=solo
```
---
### Важные замечания по настройке Let’s Encrypt через Certbot в Docker
1. Контейнер `certbot` внутри `docker-compose` сам добавит сертификаты в нужную папку и у вас заработает HTTPS-подключение,
но для этого сначала понадобится закомментировать строки `49-55` внутри `nginx.conf`, а уже после первого запуска 
docker-compose раскомментировать их обратно и перезапустить docker-compose командой 
`docker-compose down && docker-compose up -d --build`.
2. То, что контейнер `certbot` будет лежать после первого запуска и спрашивать о необходимости обновления сертификатов
в логах, это нормально поведение, вам всего-лишь надо прописать следующие команды в консоль сервера:
```shell
sudo crontab -e
0 3 * * * docker-compose -f ~/your_path/docker-compose.yml run --rm certbot renew --quiet
```
И ваш сервер будет проверять необходимость обновлять сертификаты каждый день в три часа утра.

### Реализованная защита
- HTTPS
- SQL-инъекция
- XSS
- CSRF
- Brute force, weak hashes
- SSRF
- DoS
- DDoS

