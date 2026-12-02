// Os momentos da competição, anunciados no placar ao vivo.
//
// O placar mostra o estado; os momentos mostram o que acabou de acontecer: uma
// fase nova da investigação entrando no SIEM, o primeiro a resolver um desafio,
// a troca de líder, uma equipe que concluiu tudo. Cada um é deduzido comparando
// duas leituras seguidas do placar, e a primeira leitura só serve de referência:
// abrir a tela não pode anunciar como novidade o que já tinha acontecido.
(function () {
  const root = document.querySelector("[data-live-board]");
  const palco = root && root.querySelector("[data-live-momentos]");
  if (!palco) {
    return;
  }

  const DURACAO_MS = 9000;
  const VISIVEIS = 3;
  const SVG_NS = "http://www.w3.org/2000/svg";
  const milhar = new Intl.NumberFormat("pt-BR");
  let anterior = null;
  const fila = [];
  // Quanto menor, antes entra: a fase nova e a troca de líder mudam a prova para
  // todos; um primeiro acerto é notícia de uma equipe.
  const PRIORIDADE = { fase: 0, lider: 1, concluiu: 2, primeiro: 3 };

  function insignia(nome) {
    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("class", "insignia live-momento-insignia");
    svg.setAttribute("aria-hidden", "true");
    const uso = document.createElementNS(SVG_NS, "use");
    uso.setAttribute("href", `#insignia-${nome}`);
    svg.append(uso);
    return svg;
  }

  function texto(tag, classe, conteudo) {
    const elemento = document.createElement(tag);
    elemento.className = classe;
    elemento.textContent = conteudo;
    return elemento;
  }

  function anunciar(momento) {
    const cartao = document.createElement("article");
    cartao.className = `live-momento live-momento--${momento.tipo}`;
    const corpo = document.createElement("div");
    corpo.append(texto("span", "live-momento-rotulo", momento.rotulo),
                 texto("strong", "live-momento-titulo", momento.titulo),
                 texto("span", "live-momento-detalhe", momento.detalhe));
    cartao.append(insignia(momento.insignia), corpo);
    palco.append(cartao);
    window.setTimeout(() => {
      cartao.classList.add("live-momento--saindo");
      cartao.addEventListener("animationend", () => {
        cartao.remove();
        mostrarProximos();
      }, { once: true });
    }, DURACAO_MS);
  }

  // Nenhum momento se perde: o que não cabe na tela espera a vez.
  function mostrarProximos() {
    while (palco.children.length < VISIVEIS && fila.length) {
      anunciar(fila.shift());
    }
  }

  function enfileirar(momentos) {
    fila.push(...momentos);
    fila.sort((um, outro) => PRIORIDADE[um.tipo] - PRIORIDADE[outro.tipo]);
    mostrarProximos();
  }

  function fasesNovas(antes, agora) {
    return agora.waves.released.slice(antes.waves.released.length).map((onda) => ({
      tipo: "fase",
      insignia: "fase",
      rotulo: `Fase ${onda.phase} de ${agora.waves.total} liberada`,
      titulo: onda.team_name ? `${onda.team_name} abriu uma nova fase da investigação` : "Nova fase da investigação",
      detalhe: `${milhar.format(onda.event_count)} eventos acabaram de entrar no SIEM para todas as equipes`,
    }));
  }

  function primeirosAcertos(antes, agora) {
    const vistos = new Set(antes.recent_solves.map((acerto) => `${acerto.occurred_at}|${acerto.challenge_name}`));
    return agora.recent_solves
      .filter((acerto) => acerto.first_blood && !vistos.has(`${acerto.occurred_at}|${acerto.challenge_name}`))
      .map((acerto) => ({
        tipo: "primeiro",
        insignia: "primeiro",
        rotulo: "Primeiro a resolver",
        titulo: acerto.challenge_name,
        detalhe: acerto.team_name ? `${acerto.user_name} · ${acerto.team_name}` : acerto.user_name,
      }));
  }

  function trocaDeLider(antes, agora) {
    const lider = agora.team_standings[0];
    const antigo = antes.team_standings[0];
    if (!lider || lider.score <= 0 || (antigo && antigo.account_id === lider.account_id && antigo.score > 0)) {
      return [];
    }
    return [{
      tipo: "lider",
      insignia: "trofeu",
      rotulo: antigo && antigo.score > 0 ? "Nova liderança" : "Primeiro ponto da competição",
      titulo: lider.name,
      detalhe: antigo && antigo.score > 0
        ? `passa ${antigo.name} e assume a ponta com ${milhar.format(lider.score)} pts`
        : `abre o placar com ${milhar.format(lider.score)} pts`,
    }];
  }

  function concluiram(antes, agora) {
    const total = agora.published_challenges;
    const jaConcluidas = new Set(antes.team_standings.filter((linha) => linha.solves >= total).map((linha) => linha.account_id));
    return agora.team_standings
      .filter((linha) => total && linha.solves >= total && !jaConcluidas.has(linha.account_id))
      .map((linha) => ({
        tipo: "concluiu",
        insignia: "medalha",
        rotulo: "Investigação concluída",
        titulo: linha.name,
        detalhe: `resolveu todos os ${total} desafios, em ${linha.position}º lugar`,
      }));
  }

  root.addEventListener("hikari:placar", (evento) => {
    const agora = evento.detail;
    if (anterior) {
      enfileirar([...fasesNovas(anterior, agora), ...trocaDeLider(anterior, agora),
                  ...concluiram(anterior, agora), ...primeirosAcertos(anterior, agora)]);
    }
    anterior = agora;
  });
})();
