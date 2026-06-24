#!/usr/bin/env python3
import os, sys, json, socket, time, subprocess, threading
import urllib.request

PORT = int(os.environ.get('PORT', 8080))

def rotate_tor():
    """Send NEWNYM signal to Tor control port"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect(('127.0.0.1', 9051))
        s.sendall(b'AUTHENTICATE "vinfilm"\r\n')
        resp = s.recv(1024)
        s.sendall(b'SIGNAL NEWNYM\r\n')
        resp = s.recv(1024)
        s.sendall(b'QUIT\r\n')
        s.close()
        return True, resp.decode()
    except Exception as e:
        return False, str(e)

def fetch_through_tor(url, method='GET', body=None, headers=None, timeout=30):
    """Make request through Privoxy HTTP proxy (which forwards to Tor)"""
    proxy_handler = urllib.request.ProxyHandler({
        'http': 'http://127.0.0.1:8118',
        'https': 'http://127.0.0.1:8118',
    })
    opener = urllib.request.build_opener(proxy_handler)
    
    req = urllib.request.Request(url, method=method)
    if headers:
        for k, v in headers.items():
            req.add_header(k, v)
    if body:
        req.data = body.encode() if isinstance(body, str) else body
    if not req.has_header('User-Agent'):
        req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36')
    
    resp = opener.open(req, timeout=timeout)
    return resp.status, resp.read().decode('utf-8', errors='replace')

def handle_request(conn):
    try:
        data = conn.recv(8192).decode()
        if not data:
            conn.close()
            return
        
        first_line = data.split('\r\n')[0]
        method, path, _ = first_line.split(' ', 2)
        
        if method == 'POST' and path == '/fetch':
            body_start = data.find('\r\n\r\n') + 4
            req_body = data[body_start:]
            params = json.loads(req_body)
            
            target_url = params.get('url')
            if not target_url:
                conn.sendall(b'HTTP/1.1 400\r\nContent-Type: application/json\r\n\r\n{"error":"url required"}')
                conn.close()
                return
            
            t_method = params.get('method', 'GET')
            t_body = params.get('body')
            t_headers = params.get('headers', {})
            should_rotate = params.get('rotate', True)
            t_timeout = params.get('timeout', 30)
            
            if should_rotate:
                rotate_tor()
                time.sleep(1.5)
            
            try:
                status, content = fetch_through_tor(target_url, t_method, t_body, t_headers, t_timeout)
                resp = f'HTTP/1.1 {status}\r\nContent-Type: application/json\r\nAccess-Control-Allow-Origin: *\r\n\r\n{content}'
                conn.sendall(resp.encode())
            except Exception as e:
                err = json.dumps({'error': str(e), 'status': 'proxy_error'})
                conn.sendall(f'HTTP/1.1 502\r\nContent-Type: application/json\r\n\r\n{err}'.encode())
        
        elif path == '/rotate':
            ok, msg = rotate_tor()
            result = json.dumps({'rotated': ok, 'message': msg})
            conn.sendall(f'HTTP/1.1 200\r\nContent-Type: application/json\r\n\r\n{result}'.encode())
        
        elif path == '/':
            conn.sendall(b'HTTP/1.1 200\r\nContent-Type: application/json\r\n\r\n{"status":"ok","name":"vinfilm-tor-proxy"}')
        
        else:
            conn.sendall(b'HTTP/1.1 404\r\nContent-Type: text/plain\r\n\r\nnot found')
        
    except Exception as e:
        try:
            conn.sendall(f'HTTP/1.1 500\r\nContent-Type: text/plain\r\n\r\nError: {e}'.encode())
        except:
            pass
    finally:
        conn.close()

def start_server():
    # Start Tor in background
    subprocess.Popen(['tor', '-f', '/etc/tor/torrc'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(5)
    
    # Start Privoxy in background  
    subprocess.Popen(['privoxy', '--no-daemon', '/etc/privoxy/config'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    
    # Start HTTP server
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', PORT))
    server.listen(10)
    print(f'VinFilm Tor Proxy ready on port {PORT}')
    
    while True:
        conn, addr = server.accept()
        threading.Thread(target=handle_request, args=(conn,), daemon=True).start()

if __name__ == '__main__':
    start_server()
