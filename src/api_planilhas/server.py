import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import core
from .web import PAGINA


def fazer_handler():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def do_GET(self):
            if self.path == "/":
                self._enviar(200, PAGINA, "text/html; charset=utf-8")
            elif self.path == "/api/health":
                self._enviar(200, json.dumps(
                    {"ok": True, "agente": "ara674", "porta": 6740},
                    ensure_ascii=False))
            elif self.path == "/api/demo":
                self._enviar(200, json.dumps(core.demo(), ensure_ascii=False))
            else:
                self._enviar(404, json.dumps(
                    {"erro": "rota não encontrada"}, ensure_ascii=False))

        def do_POST(self):
            if self.path != "/api/consultar":
                self._enviar(404, json.dumps(
                    {"erro": "rota não encontrada"}, ensure_ascii=False))
                return
            try:
                tamanho = int(self.headers.get("Content-Length", 0))
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
                if not isinstance(corpo, dict):
                    raise core.ErroPlanilha("corpo deve ser um objeto JSON")
                csv_texto = corpo.get("csv", "")
                if not str(csv_texto).strip():
                    raise core.ErroPlanilha("envie o campo csv com a planilha")
                resultado = core.consultar(
                    csv_texto,
                    filtros=corpo.get("filtros") or [],
                    busca=corpo.get("busca") or "",
                    ordenar=corpo.get("ordenar"),
                    pagina=corpo.get("pagina", 1),
                    por_pagina=corpo.get("por_pagina", 20),
                    colunas=corpo.get("colunas"))
                self._enviar(200, json.dumps(resultado, ensure_ascii=False))
            except (ValueError, core.ErroPlanilha) as e:
                self._enviar(400, json.dumps({"erro": str(e)},
                                             ensure_ascii=False))

    return Handler


def servir(porta=6740):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), fazer_handler())
    print(f"ARA 674 · API para Planilhas em http://127.0.0.1:{porta} "
          "(Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
