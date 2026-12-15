#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Cena: guichê de atendimento com azulejos, janela de madeira, balcão
e sino de latão (elemento animado do GIF, balançando com "ding!").
Dados reais da demo do agente.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from api_planilhas import core  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..")
L, A = 820, 460


def fonte(tamanho, negrito=False):
    nomes = ["DejaVuSerif-Bold.ttf" if negrito else "DejaVuSerif.ttf",
             "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"]
    for nome in nomes:
        for pasta in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/"):
            caminho = pasta + nome
            if os.path.exists(caminho):
                return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def cena(angulo_sino, senha, ding, quadro=0):
    d = core.demo()
    consulta = d["consulta_exemplo"]
    img = Image.new("RGB", (L, A), (220, 235, 226))
    dr = ImageDraw.Draw(img)
    # parede de azulejos
    for x in range(0, L, 48):
        dr.line([(x, 0), (x, A)], fill=(185, 207, 196), width=2)
    for y in range(0, A, 48):
        dr.line([(0, y), (L, y)], fill=(185, 207, 196), width=2)
    for x in range(24, L, 96):
        for y in range(24, A, 96):
            dr.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(160, 190, 175))
    # placa
    dr.rounded_rectangle([150, 12, 670, 84], 8, fill=(247, 239, 218),
                         outline=(138, 90, 51), width=3)
    dr.text((410, 22), "ARA 674 · API para Planilhas", font=fonte(26, True),
            fill=(38, 52, 59), anchor="ma")
    dr.text((410, 56), "guichê de atendimento — toque o sino",
            font=fonte(14), fill=(90, 106, 114), anchor="ma")
    # janela de madeira com vidro
    dr.rectangle([90, 100, 730, 356], fill=(253, 250, 242),
                 outline=(138, 90, 51), width=14)
    dr.line([(410, 100), (410, 356)], fill=(138, 90, 51), width=10)
    # senha de atendimento
    dr.rounded_rectangle([120, 126, 380, 196], 6, fill=(38, 52, 59),
                         outline=(107, 68, 35), width=3)
    dr.text((250, 136), "SENHA DE ATENDIMENTO", font=fonte(12, True),
            fill=(220, 235, 226), anchor="ma")
    dr.text((250, 154), senha, font=fonte(32, True), fill=(242, 193, 78),
            anchor="ma")
    dr.text((120, 212), f"{d['total_linhas']} produtos na planilha",
            font=fonte(16, True), fill=(38, 52, 59))
    dr.text((120, 238), "filtro: categoria=papelaria, preco>=10",
            font=fonte(14), fill=(90, 106, 114))
    dr.text((120, 262), "ordenar: -preco · token mascarado (***)",
            font=fonte(14), fill=(90, 106, 114))
    dr.text((120, 300), "127.0.0.1:6740 · nada sai da máquina",
            font=fonte(14), fill=(46, 125, 107))
    # tabela do resultado (dados reais da demo)
    dr.text((440, 126), f"{consulta['total']} linha(s) devolvidas",
            font=fonte(16, True), fill=(38, 52, 59))
    y = 156
    for linha in consulta["linhas"]:
        dr.rounded_rectangle([440, y, 700, y + 52], 6,
                             fill=(255, 253, 246), outline=(201, 180, 138),
                             width=2)
        dr.text((452, y + 7), linha["produto"], font=fonte(16, True),
                fill=(38, 52, 59))
        preco = f"R$ {linha['preco']:.2f}".replace(".", ",")
        dr.text((452, y + 29), f"{preco} · estoque {linha['estoque']} · "
                f"token {linha['token_interno']}", font=fonte(13),
                fill=(90, 106, 114))
        y += 64
    dr.text((440, y + 4), "busca 'bolsa': 2 linhas",
            font=fonte(13), fill=(90, 106, 114))
    # balcão de madeira
    dr.rectangle([60, 356, 760, 372], fill=(160, 106, 59))
    dr.rectangle([60, 372, 760, 448], fill=(138, 90, 51))
    for x in range(60, 760, 122):
        dr.line([(x, 372), (x, 448)], fill=(107, 68, 35), width=4)
    dr.text((84, 398), "atendimento local · família ARA 6xx",
            font=fonte(15), fill=(247, 239, 218))
    for i in range(12):  # pontinhos do atendimento (quadro do GIF)
        cor = (242, 193, 78) if i <= quadro else (107, 68, 35)
        dr.ellipse([84 + i * 18, 428, 94 + i * 18, 438], fill=cor)
    # sino de latão sobre o balcão (balança no GIF)
    cx, cy, r = 648, 318, 42
    dx = math.sin(math.radians(angulo_sino)) * 10
    if ding:
        dr.text((cx - 84, cy - 74), "ding!", font=fonte(20, True),
                fill=(181, 83, 60))
    dr.ellipse([cx - r + dx, cy - r, cx + r + dx, cy + r],
               fill=(224, 170, 62), outline=(138, 109, 31), width=3)
    dr.ellipse([cx - 26 + dx, cy - 30, cx - 4 + dx, cy - 8],
                fill=(255, 233, 163))
    dr.rounded_rectangle([cx - 12 + dx, cy - r - 14, cx + 12 + dx, cy - r + 2],
                         6, fill=(38, 52, 59))
    dr.text((cx, cy + r + 4), "toque o sino", font=fonte(12),
            fill=(247, 239, 218), anchor="ma")
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena(0, "A-001", True).save(os.path.join(RAIZ, "assets", "print.png"))
    quadros = []
    for i in range(12):
        angulo = 14 * math.sin(i / 11 * math.pi * 3) * (1 - i / 14)
        senha = "A-001" if i < 6 else "A-002"
        quadros.append(cena(angulo, senha, i in (1, 2, 7, 8), quadro=i))
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=140, loop=0)
    print("print.png e demo.gif gerados (820x460, 12 quadros)")


if __name__ == "__main__":
    main()
