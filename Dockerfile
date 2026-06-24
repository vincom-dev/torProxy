FROM python:3.11-alpine

RUN apk add --no-cache tor privoxy curl

# Tor config
RUN cat > /etc/tor/torrc << 'TORRC'
SOCKSPort 0.0.0.0:9050
ControlPort 9051
HashedControlPassword 16:06017BAF364B1E2D34AE5A0B84CF6109D83BF24D60A70DEB38D5D35C4C
CookieAuthentication 0
DataDirectory /var/lib/tor
ExitRelay 0
TORRC

# Privoxy -> Tor
RUN cat > /etc/privoxy/config << 'PRIVOXY'
listen-address 0.0.0.0:8118
forward-socks5t / 127.0.0.1:9050 .
PRIVOXY

# Python proxy server
COPY server.py /app/server.py
WORKDIR /app

EXPOSE 8080 8118 9050

CMD ["python3", "/app/server.py"]
