import json
import os
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from api_planilhas import core  # noqa: E402
from api_planilhas.server import fazer_handler  # noqa: E402

CSV = core.CSV_DEMO


class TestParseEInferência(unittest.TestCase):
    def test_delimitadores(self):
        self.assertEqual(core.detectar_delimitador("a;b\n1;2"), ";")
        self.assertEqual(core.detectar_delimitador("a,b\n1,2"), ",")
        self.assertEqual(core.detectar_delimitador("a\tb\n1\t2"), "\t")
        self.assertEqual(core.detectar_delimitador('a;"b;c"\n1;2'), ";")

    def test_tipos_inferidos(self):
        t = core.parse_csv(CSV)
        self.assertEqual(t["tipos"], {
            "id": "int", "produto": "texto", "categoria": "texto",
            "preco": "float", "estoque": "int", "ativo": "bool",
            "atualizado_em": "data", "token_interno": "texto"})

    def test_valores_convertidos(self):
        t = core.parse_csv("n;preco;ok;quando\n1;1.234,56;sim;05/12/2026\n")
        linha = t["linhas"][0]
        self.assertEqual(linha, {"n": 1, "preco": 1234.56, "ok": True,
                                 "quando": "2026-12-05"})

    def test_int_e_float_vira_float_e_mistura_vira_texto(self):
        t = core.parse_csv("a,b\n1,1\n2.5,x\n")
        self.assertEqual(t["tipos"], {"a": "float", "b": "texto"})
        self.assertEqual(t["linhas"][0]["a"], 1.0)

    def test_nulos_e_aspas(self):
        t = core.parse_csv('nome,obs\n"Ana, Maria",\nBeto,NULL\n')
        self.assertEqual(t["linhas"][0]["nome"], "Ana, Maria")
        self.assertIsNone(t["linhas"][0]["obs"])
        self.assertIsNone(t["linhas"][1]["obs"])

    def test_esquema(self):
        esc = {c["nome"]: c for c in core.esquema(core.parse_csv(CSV))}
        self.assertEqual(esc["preco"]["min"], 2.9)
        self.assertEqual(esc["preco"]["max"], 249.0)
        self.assertEqual(esc["estoque"]["nulos"], 1)
        self.assertEqual(esc["categoria"]["distintos"], 3)
        self.assertEqual(esc["atualizado_em"]["max"], "2026-12-05")

    def test_erros_de_parse(self):
        with self.assertRaises(core.ErroPlanilha):
            core.parse_csv("   ")
        with self.assertRaises(core.ErroPlanilha):
            core.parse_csv("a,a\n1,2\n")
        with self.assertRaises(core.ErroPlanilha):
            core.parse_csv("a,b\n1,2,3\n")


class TestConsulta(unittest.TestCase):
    def test_filtros_todos_operadores(self):
        casos = [("preco>100", 3), ("preco>=129,90", 3), ("preco<5", 2),
                 ("preco<=4,50", 2), ("categoria=cozinha", 2),
                 ("categoria!=papelaria", 4), ("produto~bolsa", 1),
                 ("ativo=false", 1), ("atualizado_em>=2026-12-03", 3)]
        for filtro, total in casos:
            with self.subTest(filtro=filtro):
                self.assertEqual(
                    core.consultar(CSV, filtros=[filtro])["total"], total)

    def test_filtros_combinados_e_dict(self):
        r = core.consultar(CSV, filtros=[
            {"coluna": "categoria", "op": "=", "valor": "papelaria"},
            "preco>=10"])
        self.assertEqual([l["id"] for l in r["linhas"]], [1, 7])

    def test_busca_textual(self):
        r = core.consultar(CSV, busca="BOLSA")
        self.assertEqual([l["id"] for l in r["linhas"]], [3, 8])
        # busca não enxerga coluna sensível
        self.assertEqual(core.consultar(CSV, busca="tok-aaa")["total"], 0)

    def test_ordenacao_asc_desc_nulos_no_fim(self):
        asc = core.consultar(CSV, ordenar="preco")["linhas"]
        self.assertEqual(asc[0]["produto"], "Lápis grafite")
        desc = core.consultar(CSV, ordenar="-estoque")["linhas"]
        self.assertEqual(desc[0]["estoque"], 2000)
        self.assertIsNone(desc[-1]["estoque"])
        self.assertEqual(
            core.consultar(CSV, ordenar="preco:desc")["linhas"][0]["id"], 6)

    def test_paginacao(self):
        p1 = core.consultar(CSV, ordenar="id", pagina=1, por_pagina=3)
        p3 = core.consultar(CSV, ordenar="id", pagina=3, por_pagina=3)
        self.assertEqual((p1["total"], p1["paginas"]), (8, 3))
        self.assertEqual([l["id"] for l in p3["linhas"]], [7, 8])
        self.assertEqual(core.consultar(CSV, pagina=9, por_pagina=3)
                         ["linhas"], [])

    def test_selecao_de_colunas(self):
        r = core.consultar(CSV, colunas="id,produto", por_pagina=1)
        self.assertEqual(r["colunas"], ["id", "produto"])
        self.assertEqual(set(r["linhas"][0]), {"id", "produto"})

    def test_mascara_sensivel(self):
        r = core.consultar(CSV)
        self.assertTrue(all(l["token_interno"] == "***"
                            for l in r["linhas"]))
        esc = {c["nome"]: c for c in core.esquema(core.parse_csv(CSV))}
        self.assertTrue(esc["token_interno"]["sensivel"])
        self.assertEqual(esc["token_interno"]["min"], "***")
        self.assertTrue(core.eh_sensivel("senha_usuario"))
        self.assertFalse(core.eh_sensivel("produto"))

    def test_erros_de_consulta(self):
        for kwargs in ({"filtros": ["inexistente=1"]},
                       {"filtros": ["preco>>1"]},
                       {"filtros": ["preco>=abc"]},
                       {"filtros": ["sem-operador"]},
                       {"ordenar": "inexistente"},
                       {"colunas": "id,inexistente"},
                       {"pagina": 0}, {"por_pagina": 9999}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(core.ErroPlanilha):
                    core.consultar(CSV, **kwargs)


class TestDocsDemoGrafico(unittest.TestCase):
    def test_docs_openapi_e_markdown(self):
        docs = core.gerar_docs(CSV, nome="produtos")
        props = (docs["openapi"]["paths"]["/api/consultar"]["post"]
                 ["responses"]["200"]["schema"]["properties"])
        self.assertEqual(props["preco"]["type"], "number")
        self.assertEqual(props["atualizado_em"]["format"], "date")
        self.assertIn("mascarada", props["token_interno"]["description"])
        self.assertIn("| preco | float |", docs["markdown"])
        self.assertNotIn("tok-aaa", docs["markdown"])

    def test_demo_deterministica_e_valores(self):
        d1, d2 = core.demo(), core.demo()
        self.assertEqual(d1, d2)
        self.assertEqual(d1["data_referencia"], "2026-12-15")
        self.assertEqual(d1["total_linhas"], 8)
        consulta = d1["consulta_exemplo"]
        self.assertEqual(consulta["total"], 2)
        self.assertEqual([l["produto"] for l in consulta["linhas"]],
                         ["Agenda 2027", "Caderno pautado"])
        self.assertEqual(d1["busca_exemplo"]["total"], 2)

    def test_grafico_deterministico(self):
        g1, g2 = core.grafico_svg(), core.grafico_svg()
        self.assertEqual(g1, g2)
        self.assertIn("ARA 674", g1)
        self.assertIn("token_interno (texto)", g1)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0),
                                           fazer_handler())
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _get(self, caminho):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.porta}{caminho}") as r:
            return r.status, r.read().decode("utf-8")

    def test_health(self):
        _, corpo = self._get("/api/health")
        self.assertEqual(json.loads(corpo),
                         {"ok": True, "agente": "ara674", "porta": 6740})

    def test_demo_e_pagina(self):
        _, corpo = self._get("/api/demo")
        self.assertEqual(json.loads(corpo)["total_linhas"], 8)
        _, pagina = self._get("/")
        self.assertIn("guichê", pagina)
        self.assertIn('id="sino"', pagina)
        self.assertIn("SENHA DE ATENDIMENTO", pagina)

    def test_post_consultar(self):
        dados = json.dumps({"csv": CSV, "filtros": ["categoria=bolsas"],
                            "ordenar": "-preco",
                            "colunas": "id,produto,preco"}).encode()
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/consultar", data=dados,
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            resultado = json.loads(r.read())
        self.assertEqual(resultado["total"], 2)
        self.assertEqual(resultado["linhas"][0]["produto"],
                         "Mochila urbana")

    def test_post_erro_400(self):
        dados = json.dumps({"csv": ""}).encode()
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/consultar", data=dados,
            headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
