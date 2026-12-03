#!/usr/bin/env python3
"""LAB 24 - lab-only fake attacker server for the Module 06 incident.

Plays the "external infrastructure" on the isolated host-only network:
  GET  /static/update.ps1   delivery: a harmless PowerShell script (prints a line)
  GET  /api/v1/ping         the fake implant checks in; answers "sleep"
  POST /api/v1/sync         receives a file (simulated exfiltration); stores
                            nothing, only prints its size and SHA-256.

Run on Kali only, inside the lab network. Never expose it.
"""
import hashlib
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORTA = 8080

PAYLOAD = (
    "# LAB 24 - harmless stand-in for a malicious script\r\n"
    "Write-Output 'lab24 implant started (nothing else happens)'\r\n"
).encode()


def agora():
    return datetime.now(timezone.utc).strftime("%H:%M:%S UTC")


class Servidor(BaseHTTPRequestHandler):
    server_version = "nginx"   # pretend to be an ordinary web server
    sys_version = ""

    def log_message(self, *args):
        pass  # keep the terminal quiet; we print our own lines

    def responder(self, corpo, tipo="text/plain"):
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        ip = self.client_address[0]
        if self.path == "/static/update.ps1":
            print(f"{agora()} download de {ip}: update.ps1 "
                  f"({len(PAYLOAD)} bytes, sha256 {hashlib.sha256(PAYLOAD).hexdigest()})",
                  flush=True)
            self.responder(PAYLOAD, "application/octet-stream")
        elif self.path.startswith("/api/v1/ping"):
            print(f"{agora()} beacon de {ip}", flush=True)
            self.responder(b"sleep\n")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path.startswith("/api/v1/sync"):
            tamanho = int(self.headers.get("Content-Length", 0))
            h = hashlib.sha256()
            falta = tamanho
            while falta > 0:
                bloco = self.rfile.read(min(65536, falta))
                if not bloco:
                    break
                h.update(bloco)
                falta -= len(bloco)
            print(f"{agora()} upload de {self.client_address[0]}: "
                  f"{tamanho} bytes, sha256 {h.hexdigest()}", flush=True)
            self.responder(b"ok\n")
        else:
            self.send_error(404)


if __name__ == "__main__":
    print(f"servidor ouvindo na porta {PORTA}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORTA), Servidor).serve_forever()
