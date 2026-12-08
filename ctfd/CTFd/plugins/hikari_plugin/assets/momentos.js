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
  const milhar = new Intl.NumberFormat(document.documentElement.lang);
  const traduzir = window.hikariTexto;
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
      rotulo: traduzir("moment_phase_label", { fase: onda.phase, total: agora.waves.total }),
      titulo: onda.team_name ? traduzir("moment_phase_opened_by", { equipe: onda.team_name }) : traduzir("moment_phase_new"),
      detalhe: traduzir("moment_phase_events", { eventos: milhar.format(onda.event_count) }),
    }));
  }

  function primeirosAcertos(antes, agora) {
    const vistos = new Set(antes.recent_solves.map((acerto) => `${acerto.occurred_at}|${acerto.challenge_name}`));
    return agora.recent_solves
      .filter((acerto) => acerto.first_blood && !vistos.has(`${acerto.occurred_at}|${acerto.challenge_name}`))
      .map((acerto) => ({
        tipo: "primeiro",
        insignia: "primeiro",
        rotulo: traduzir("first_blood"),
        titulo: acerto.challenge_name,
        detalhe: acerto.team_name ? `${acerto.user_name} · ${acerto.team_name}` : acerto.user_name,
      }));
  }

  function trocaDeLider(antes, agora) {
    // Lidera quem acertou: o saldo de pontos iniciais do treino não conta.
    const lider = agora.team_standings.find((equipe) => equipe.solves > 0);
    const antigo = antes.team_standings.find((equipe) => equipe.solves > 0);
    if (!lider || (antigo && antigo.account_id === lider.account_id)) {
      return [];
    }
    return [{
      tipo: "lider",
      insignia: "trofeu",
      rotulo: traduzir(antigo ? "moment_new_leader" : "moment_first_point"),
      titulo: lider.name,
      detalhe: antigo
        ? traduzir("moment_overtakes", { equipe: antigo.name, pontos: milhar.format(lider.score) })
        : traduzir("moment_opens_score", { pontos: milhar.format(lider.score) }),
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
        rotulo: traduzir("moment_completed"),
        titulo: linha.name,
        detalhe: traduzir("moment_completed_detail", { total, lugar: linha.position }),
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
