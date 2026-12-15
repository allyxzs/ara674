"""Página do guichê de atendimento (sem CDN, tudo inline)."""
from .core import CSV_DEMO

PAGINA = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 674 · API para Planilhas — guichê de atendimento</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; font-family: Georgia, 'Times New Roman', serif;
    color:#26343b;
    background:
      repeating-linear-gradient(0deg, transparent 0 46px, #b9cfc4 46px 48px),
      repeating-linear-gradient(90deg, transparent 0 46px, #b9cfc4 46px 48px),
      #dcebe2; }
  .parede { max-width: 880px; margin: 0 auto; padding: 26px 16px 0; }
  .placa { text-align:center; background:#f7efda; border:3px solid #8a5a33;
    border-radius:6px; padding:14px 18px 10px;
    box-shadow: 0 3px 0 #6b4423; }
  .placa h1 { margin:0; font-size:30px; letter-spacing:.5px; }
  .placa p { margin:4px 0 2px; color:#5a6a72; font-style:italic; }
  .janela { margin-top:22px; background:#fdfaf2;
    border:14px solid #8a5a33; border-bottom:none;
    border-radius:10px 10px 0 0; position:relative;
    box-shadow: inset 0 0 0 3px #6b4423; padding:20px 22px 8px; }
  .janela::before { content:""; position:absolute; top:0; bottom:0;
    left:50%; width:10px; margin-left:-5px; background:#8a5a33; }
  .vidro { position:relative; display:grid;
    grid-template-columns: 1fr 1fr; gap:28px; }
  @media (max-width:640px){ .vidro{grid-template-columns:1fr}
    .janela::before{display:none} }
  label { display:block; font-size:13px; letter-spacing:1px;
    text-transform:uppercase; color:#6b4423; margin:12px 0 4px; }
  textarea, input { width:100%; padding:8px 10px; font:inherit;
    font-size:14px; background:#fffdf6; border:2px solid #c9b48a;
    border-radius:4px; }
  textarea { font-family: ui-monospace, Menlo, monospace; font-size:12.5px;
    min-height:170px; resize:vertical; }
  .senha-painel { background:#26343b; color:#f2c14e; border-radius:6px;
    text-align:center; padding:10px; border:3px solid #6b4423; }
  .senha-painel small { display:block; color:#dcebe2; letter-spacing:3px;
    font-size:11px; }
  .senha-painel strong { font-size:34px; letter-spacing:4px;
    font-family: ui-monospace, Menlo, monospace; }
  .resultado { margin-top:14px; font-size:14px; overflow-x:auto; }
  table { border-collapse:collapse; width:100%; background:#fffdf6; }
  th, td { border:1px solid #c9b48a; padding:5px 8px; text-align:left;
    font-size:13px; }
  th { background:#efe3c2; }
  .erro { color:#b5533c; font-weight:bold; }
  .balcao { height:86px; border-radius:0 0 8px 8px; position:relative;
    background:
      repeating-linear-gradient(90deg, #7c4f2a 0 118px, #6b4423 118px 122px),
      #8a5a33;
    border-top:16px solid #a06a3b;
    box-shadow: 0 10px 18px rgba(38,52,59,.35); }
  .balcao span { position:absolute; left:18px; top:22px; color:#f7efda;
    font-style:italic; font-size:14px; }
  .sino-wrap { position:absolute; right:56px; top:-58px; text-align:center; }
  .sino { width:86px; height:86px; border-radius:50%; cursor:pointer;
    border:3px solid #8a6d1f; position:relative;
    background: radial-gradient(circle at 35% 30%, #ffe9a3, #e0aa3e 55%,
      #b8860b);
    box-shadow: 0 6px 10px rgba(38,52,59,.4); }
  .sino::after { content:""; position:absolute; left:50%; top:-13px;
    width:22px; height:16px; margin-left:-11px; border-radius:8px 8px 0 0;
    background:#26343b; }
  .sino.tocando { animation: balanca .55s ease-in-out; }
  @keyframes balanca {
    0%,100%{transform:rotate(0)} 20%{transform:rotate(-9deg)}
    40%{transform:rotate(8deg)} 60%{transform:rotate(-5deg)}
    80%{transform:rotate(3deg)} }
  .ding { position:absolute; right:-6px; top:-30px; font-weight:bold;
    color:#b5533c; opacity:0; pointer-events:none; }
  .ding.mostra { animation: sobe .9s ease-out; }
  @keyframes sobe { 0%{opacity:0; transform:translateY(8px)}
    25%{opacity:1} 100%{opacity:0; transform:translateY(-16px)} }
  .sino-wrap small { display:block; margin-top:4px; color:#f7efda;
    font-size:12px; font-style:italic; text-shadow:0 1px 2px #26343b; }
  footer { text-align:center; color:#46605a; font-size:13px;
    padding:16px 0 26px; font-style:italic; }
</style></head><body>
<div class="parede">
  <div class="placa">
    <h1>ARA 674 · API para Planilhas</h1>
    <p>guichê de atendimento — toque o sino, sua planilha vira API consultável</p>
  </div>
  <div class="janela">
    <div class="vidro">
      <div>
        <label for="csv">Sua planilha (CSV , ; ou tab)</label>
        <textarea id="csv">__CSV_DEMO__</textarea>
        <label for="filtro">Filtro (coluna op valor)</label>
        <input id="filtro" value="categoria=papelaria" placeholder="preco&gt;=10">
      </div>
      <div>
        <div class="senha-painel"><small>SENHA DE ATENDIMENTO</small>
          <strong id="senha">A-000</strong></div>
        <label for="busca">Busca textual</label>
        <input id="busca" placeholder="ex.: caderno">
        <label for="ordenar">Ordenar (ex.: -preco)</label>
        <input id="ordenar" value="-preco">
        <label for="colunas">Colunas (separadas por vírgula, vazio = todas)</label>
        <input id="colunas" placeholder="id,produto,preco">
        <div class="resultado" id="resultado">
          <p><em>Toque o sino no balcão para ser atendido. Colunas de
          senha/token saem mascaradas (***).</em></p>
        </div>
      </div>
    </div>
  </div>
  <div class="balcao">
    <span>atendimento local · 127.0.0.1:6740 · nada sai da máquina</span>
    <div class="sino-wrap">
      <div class="ding" id="ding">ding!</div>
      <button class="sino" id="sino" title="Tocar o sino e consultar"
        aria-label="Tocar o sino e consultar a planilha"></button>
      <small>toque o sino</small>
    </div>
  </div>
  <footer>família ARA 6xx · Automação &amp; Integrações · Python só com
  biblioteca padrão</footer>
</div>
<script>
let senha = 0;
const $ = id => document.getElementById(id);
function esc(v){ return String(v === null ? "—" : v)
  .replace(/&/g,"&amp;").replace(/</g,"&lt;"); }
async function atender(){
  const sino = $("sino"), ding = $("ding");
  sino.classList.remove("tocando"); void sino.offsetWidth;
  sino.classList.add("tocando");
  ding.classList.remove("mostra"); void ding.offsetWidth;
  ding.classList.add("mostra");
  senha += 1;
  $("senha").textContent = "A-" + String(senha).padStart(3, "0");
  const filtro = $("filtro").value.trim();
  const corpo = { csv: $("csv").value,
    filtros: filtro ? [filtro] : [],
    busca: $("busca").value.trim(),
    ordenar: $("ordenar").value.trim() || null,
    pagina: 1, por_pagina: 20,
    colunas: $("colunas").value.trim() || null };
  try {
    const r = await fetch("/api/consultar", { method:"POST",
      headers:{"Content-Type":"application/json"},
      body: JSON.stringify(corpo) });
    const d = await r.json();
    if (!r.ok) throw new Error(d.erro || "erro na consulta");
    let html = "<p><strong>" + d.total + "</strong> linha(s) · página " +
      d.pagina + " de " + d.paginas + "</p><table><tr>" +
      d.colunas.map(c => "<th>" + esc(c) + "</th>").join("") + "</tr>";
    for (const linha of d.linhas)
      html += "<tr>" + d.colunas.map(c =>
        "<td>" + esc(linha[c]) + "</td>").join("") + "</tr>";
    $("resultado").innerHTML = html + "</table>";
  } catch (e) {
    $("resultado").innerHTML =
      '<p class="erro">' + esc(e.message) + "</p>";
  }
}
$("sino").addEventListener("click", atender);
</script></body></html>
""".replace("__CSV_DEMO__", CSV_DEMO.strip())
