// Mantém a classificação completa atualizada sem perder a busca de quem lê.
(function () {
  const raiz = document.querySelector("[data-classificacao]");
  if (!raiz) {
    return;
  }
  const busca = raiz.querySelector("[data-classificacao-busca]");
  const equipes = raiz.querySelector("[data-classificacao-equipes]");
  const competidores = raiz.querySelector("[data-classificacao-competidores]");
  const INTERVALO_MS = 15000;
  const IDIOMA = document.documentElement.lang;
  const milhar = new Intl.NumberFormat(IDIOMA);
  const traduzir = window.hikariTexto;

  function celula(texto, classe) {
    const td = document.createElement("td");
    td.textContent = texto;
    if (classe) td.className = classe;
    return td;
  }

  function linha(item, minhaId, prefixo) {
    const tr = document.createElement("tr");
    tr.id = `${prefixo}-${item.account_id}`;
    if (item.account_id === minhaId) tr.className = "classificacao-minha";
    tr.append(celula(traduzir("place", { n: item.position }), "classificacao-posicao"), celula(item.name, "classificacao-nome"),
              celula(milhar.format(item.score), "classificacao-pontos"), celula(String(item.solves)));
    return tr;
  }

  function preencher(recipiente, itens, minhaId, vazio, prefixo) {
    const corpo = recipiente.querySelector("tbody");
    const pontuaram = itens.filter((item) => item.solves > 0);
    if (!pontuaram.length) {
      const tr = document.createElement("tr");
      const td = celula(vazio, "classificacao-vazia");
      td.colSpan = 4;
      tr.append(td);
      corpo.replaceChildren(tr);
      return;
    }
    corpo.replaceChildren(...pontuaram.map((item) => linha(item, minhaId, prefixo)));
  }

  function filtrar() {
    const termo = busca.value.trim().toLocaleLowerCase(IDIOMA);
    raiz.querySelectorAll("tbody tr[id]").forEach((tr) => {
      const nome = tr.querySelector(".classificacao-nome").textContent.toLocaleLowerCase(IDIOMA);
      tr.hidden = Boolean(termo) && !nome.includes(termo);
    });
  }

  async function atualizar() {
    const resposta = await fetch("/hikari/live/classificacao/data", { credentials: "same-origin" });
    if (!resposta.ok) return;
    const ranking = await resposta.json();
    preencher(equipes, ranking.teams, ranking.my_team_id, traduzir("no_team_scored"), "equipe");
    preencher(competidores, ranking.competitors, ranking.my_user_id, traduzir("no_competitor_scored"), "competidor");
    filtrar();
  }

  busca.addEventListener("input", filtrar);
  window.setInterval(atualizar, INTERVALO_MS);
})();
