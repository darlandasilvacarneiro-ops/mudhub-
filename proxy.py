#!/usr/bin/env python3
# Proxy local para o ModHub do FS22 (PC).
# A Giants so entrega o zip quando a requisicao traz o cabeçalho "Referer" do site,
# e o downloader do jogo nao manda esse cabecalho. Este script recebe o pedido do
# jogo (http://127.0.0.1:8765/?u=<link do zip>), busca o arquivo na Giants com o
# cabecalho certo e repassa para o jogo.
#
# Uso (Termux):   python proxy.py      <- deixe esta sessao aberta enquanto baixa mods
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PROXY_PORT", "8765"))
ALLOW = os.environ.get("PROXY_ALLOW", "giants-software.com")  # so busca nesses sites
REF = "https://www.farming-simulator.com/"
UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[proxy] " + (fmt % args) + "\n")

    def _target(self):
        query = urllib.parse.urlparse(self.path).query
        url = urllib.parse.parse_qs(query).get("u", [""])[0]
        parts = urllib.parse.urlparse(url)
        host = parts.hostname or ""
        if parts.scheme not in ("http", "https") or not (host == ALLOW or host.endswith("." + ALLOW)):
            return None
        return url

    def _serve(self, head_only):
        url = self._target()
        if url is None:
            self.send_error(400, "endereco nao permitido")
            return
        req = urllib.request.Request(url, headers={"Referer": REF, "User-Agent": UA})
        if self.headers.get("Range"):
            req.add_header("Range", self.headers["Range"])
        try:
            resp = urllib.request.urlopen(req, timeout=30)
        except urllib.error.HTTPError as err:
            self.log_message("giants respondeu %s para %s", err.code, url)
            self.send_error(err.code)
            return
        except Exception as err:  # sem internet, DNS, etc.
            self.log_message("erro: %s", err)
            self.send_error(502, "falha ao falar com o servidor")
            return
        with resp:
            self.send_response(resp.status)
            for name in ("Content-Length", "Content-Range", "Accept-Ranges", "Content-Type"):
                if resp.headers.get(name):
                    self.send_header(name, resp.headers[name])
            self.send_header("Connection", "close")
            self.end_headers()
            if head_only:
                return
            self.log_message("enviando %s", url)
            try:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("o jogo fechou a conexao")

    def do_GET(self):
        self._serve(False)

    def do_HEAD(self):
        self._serve(True)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print("Proxy rodando em http://127.0.0.1:%d  (Ctrl+C para parar)" % PORT)
    print("Deixe esta sessao do Termux aberta enquanto baixa mods no jogo.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nProxy parado.")
