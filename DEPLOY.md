# Развертывание Tor прокси для VinFilm

Вариант 1 (рекомендуемый): Railway + GitHub
=============================================

1. Создай репозиторий на GitHub
2. Загрузи туда файлы: Dockerfile, server.py, railway.json
3. Зайди на https://railway.com → войди через GitHub
4. New Project → Deploy from GitHub → выбери репозиторий
5. Дождись деплоя (Railway сам соберёт Docker образ)
6. Settings → Networking → Add port → 8080 (TCP)
7. Скопируй URL (вида vinfilm-proxy.up.railway.app)

Вариант 2: Railway без GitHub (Docker Hub)
==========================================

1. Зайди на railway.com → New Project → Deploy from Docker image
2. Введи: dperson/torproxy
3. Deploy
4. Settings → Networking → Add port → 8118 (TCP)
   (без rotation API, но HTTP proxy будет работать)

Настройка в VinFilm
===================

В config.php укажи URL своего прокси:

   define('TOR_PROXY_URL', 'http://ТВОЙ-RAILWAY-URL:8080');

Или для варианта 2 (dperson/torproxy):

   define('PROXY', 'http://ТВОЙ-RAILWAY-URL:8118');
