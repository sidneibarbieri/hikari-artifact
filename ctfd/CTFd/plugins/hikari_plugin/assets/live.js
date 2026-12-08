(function () {
  const root = document.querySelector("[data-live-board]");
  if (!root) {
    return;
  }

  const selectors = {
    generated: root.querySelector("[data-live-generated]"),
    lider: root.querySelector("[data-live-lider]"),
    geral: root.querySelector("[data-live-geral]"),
    teams: root.querySelector("[data-live-teams]"),
    users: root.querySelector("[data-live-users]"),
    solves: root.querySelector("[data-live-solves]"),
    timeline: root.querySelector("[data-live-timeline]"),
    timelineLegend: root.querySelector("[data-live-timeline-legend]"),
    countdown: root.querySelector("[data-live-countdown]"),
    countdownValue: root.querySelector("[data-live-countdown-value]"),
    podio: root.querySelector("[data-live-podio]"),
    podioTitulo: root.querySelector("[data-live-podio-titulo]"),
    podioDesfecho: root.querySelector("[data-live-podio-desfecho]"),
    degraus: root.querySelector("[data-live-degraus]"),
    destaques: root.querySelector("[data-live-destaques]"),
    minha: root.querySelector("[data-live-minha]"),
  };

  // O relógio da prova fica sempre à vista. Nos últimos dez minutos ele muda de
  // tom, e no último minuto pulsa: é quando a plateia precisa sentir o fim.
  const RETA_FINAL_SECONDS = 600;
  const UM_DIA_SECONDS = 24 * 60 * 60;
  const ULTIMO_MINUTO_SECONDS = 60;
  const AUTENTICADO = root.dataset.liveAutenticado === "true";
  const ACERTOS_VISIVEIS = 8;
  let publicados = 0;

  // Positions and solves seen in the previous refresh, so the board can show
  // what just changed instead of redrawing everything as if it were new.
  let previousPositions = new Map();
  let knownSolves = new Set();
  let firstRender = true;
  let deadline = null;

  const estiloDaRaiz = getComputedStyle(document.documentElement);
  const timelineColors = ["--hikari-primary", "--hikari-accent", "--hikari-info", "--hikari-text", "--hikari-text-muted"]
    .map(token => estiloDaRaiz.getPropertyValue(token).trim());
  const IDIOMA = document.documentElement.lang;
  const milhar = new Intl.NumberFormat(IDIOMA);
  const traduzir = window.hikariTexto;

  function pontos(valor) {
    return traduzir("points_short", { pontos: milhar.format(valor) });
  }

  function desafios(quantidade) {
    return traduzir(quantidade === 1 ? "challenge_count_one" : "challenge_count_many", { n: quantidade });
  }

  // Cada número vai com a frase que diz o que ele conta: sem ela, a plateia lê
  // a soma de acertos como desafios e o avanço do líder como o da prova.
  function numero(rotulo, valor, complemento) {
    const bloco = document.createElement("div");
    const termo = document.createElement("dt");
    termo.textContent = rotulo;
    const dado = document.createElement("dd");
    dado.textContent = valor;
    if (complemento) {
      const pequeno = document.createElement("small");
      pequeno.textContent = complemento;
      dado.append(pequeno);
    }
    bloco.append(termo, dado);
    return bloco;
  }

  function numeros(itens) {
    const lista = document.createElement("dl");
    lista.className = "live-numeros";
    lista.append(...itens);
    return lista;
  }

  function niveis(contagens, legenda) {
    const caixa = document.createElement("div");
    caixa.className = "live-niveis";
    const texto = document.createElement("p");
    texto.className = "live-niveis-legenda";
    texto.textContent = traduzir("by_level", { legenda });
    caixa.append(texto);
    contagens.forEach(function (nivel) {
      const linha = document.createElement("div");
      linha.className = "live-nivel";
      linha.dataset.nivel = nivel.level;
      const trilha = textSpan("", "live-nivel-trilha");
      const preenchimento = document.createElement("span");
      preenchimento.style.setProperty("--live-width", `${nivel.total ? Math.round((nivel.solved * 100) / nivel.total) : 0}%`);
      trilha.append(preenchimento);
      linha.append(textSpan(nivel.name, "live-nivel-nome"), trilha,
                   textSpan(traduzir("x_of_y", { x: nivel.solved, y: nivel.total }), "live-nivel-conta"));
      caixa.append(linha);
    });
    return caixa;
  }

  function renderLider(board) {
    if (!selectors.lider) return;
    const lider = board.leader;
    // Antes do primeiro ponto o pódio já anuncia os lugares vagos; o cartão
    // do líder sai e o panorama da competição ocupa a linha inteira.
    selectors.lider.closest(".live-bloco").hidden = !lider;
    if (!lider) return;
    const nome = document.createElement("p");
    nome.className = "live-lider-nome";
    nome.textContent = lider.name;
    const vantagem = lider.advantage === null
      ? numero(traduzir("no_chaser"), "—")
      : numero(traduzir("ahead_of", { equipe: lider.second_name }), `+${milhar.format(lider.advantage)}`, ` ${traduzir("points_unit")}`);
    selectors.lider.replaceChildren(
      nome,
      numeros([
        numero(traduzir("points"), milhar.format(lider.score)),
        numero(traduzir("challenges_solved"), lider.solved_challenges, ` ${traduzir("of_total", { total: board.published_challenges })}`),
        vantagem,
      ]),
      niveis(lider.levels, traduzir("solved_by_leader")),
      ultimoAcerto(lider)
    );
  }

  function ultimoAcerto(lider) {
    const linha = document.createElement("p");
    linha.className = "live-lider-ultimo";
    if (!lider.last_solve) return linha;
    linha.append(`${traduzir("last_solve")} `, textStrong(lider.last_solve), ` · ${horario(lider.last_solve_at)}`);
    return linha;
  }

  // As fases acendem na ordem em que caíram: a plateia vê a investigação
  // crescer, e a legenda diz quanto de evidência já entrou no SIEM.
  function fases(ondas) {
    const caixa = document.createElement("div");
    caixa.className = "live-fases";
    const eventos = ondas.released.reduce((soma, onda) => soma + onda.event_count, 0);
    const legenda = document.createElement("p");
    legenda.className = "live-niveis-legenda";
    legenda.textContent = ondas.released.length
      ? traduzir("phases_open", { abertas: ondas.released.length, total: ondas.total, eventos: milhar.format(eventos) })
      : traduzir("phases_closed", { total: ondas.total });
    const trilha = document.createElement("ol");
    trilha.className = "live-fases-trilha";
    for (let fase = 1; fase <= ondas.total; fase += 1) {
      const passo = document.createElement("li");
      const aberta = ondas.released[fase - 1];
      passo.className = aberta ? "live-fase live-fase--aberta" : "live-fase";
      passo.title = aberta
        ? traduzir(aberta.team_name ? "phase_opened_by" : "phase_opened_at_start",
                { fase, eventos: milhar.format(aberta.event_count), equipe: aberta.team_name })
        : traduzir("phase_closed", { fase });
      trilha.append(passo);
    }
    caixa.append(legenda, trilha);
    return caixa;
  }

  // O pulso mostra a investigação acontecendo: gente buscando no SIEM agora.
  function pulso(dados) {
    const caixa = document.createElement("div");
    caixa.className = "live-pulso";
    const rotulo = document.createElement("p");
    rotulo.className = "live-pulso-rotulo";
    rotulo.textContent = traduzir("pulse");
    const lista = numeros([
      numero(traduzir("investigating_now"), milhar.format(dados.investigating_now)),
      numero(traduzir("siem_queries_last_hour"), milhar.format(dados.siem_queries_last_hour)),
    ]);
    caixa.append(rotulo, lista);
    return caixa;
  }

  function renderGeral(board) {
    if (!selectors.geral) return;
    selectors.geral.replaceChildren(
      numeros([
        numero(traduzir(board.active_teams === 1 ? "team" : "teams"), milhar.format(board.active_teams)),
        numero(traduzir(board.active_users === 1 ? "competitor" : "competitors"), milhar.format(board.active_users)),
        numero(traduzir("challenges_solved_by_any"), board.solved_challenges, ` ${traduzir("of_total", { total: board.published_challenges })}`),
      ]),
      pulso(board.pulse),
      fases(board.waves),
      niveis(board.levels, traduzir("solved_by_any"))
    );
  }

  function setText(element, value) {
    if (element) {
      element.textContent = value;
    }
  }

  function render(board) {
    setText(selectors.generated, formatDate(board.generated_at));
    updateDeadline(board.seconds_remaining);
    renderLider(board);
    renderGeral(board);
    publicados = board.published_challenges;
    renderStandings(selectors.teams, board.team_standings,
                    traduzir("no_team_scored"));
    renderStandings(selectors.users, board.individual_standings,
                    traduzir("no_competitor_scored"));
    renderSolves(selectors.solves, board.recent_solves);
    renderPodio(board.podio);
    rememberPositions(board.team_standings);
    firstRender = false;
    renderTimeline(
      selectors.timeline,
      selectors.timelineLegend,
      board.timeline,
      board.team_standings.filter((equipe) => equipe.solves > 0).slice(0, 5)
    );
    // Os momentos da prova (fase nova, primeiro acerto, troca de líder) vivem em
    // outro módulo, que só precisa saber que o placar mudou.
    root.dispatchEvent(new CustomEvent("hikari:placar", { detail: board }));
  }

  // Uma seção sem linhas precisa dizer que está vazia. O placar fica projetado
  // antes de a competição começar e nos primeiros minutos, quando ainda não há
  // pontuação: um quadro só com o título lê-se como página quebrada, e não como
  // uma competição que ainda não teve seu primeiro acerto.
  function aviso(texto) {
    const paragrafo = document.createElement("p");
    paragrafo.className = "text-muted";
    paragrafo.textContent = texto;
    return paragrafo;
  }

  function renderStandings(container, standings, vazio) {
    if (!container) {
      return;
    }
    // Posição só existe para quem acertou: "#1 com 0 pts", ou com o saldo de
    // pontos iniciais do treino, anuncia no telão um líder que não há.
    standings = standings.filter((item) => item.solves > 0);
    if (!standings.length) {
      container.replaceChildren(aviso(vazio));
      return;
    }
    const maxScore = Math.max(1, ...standings.map((item) => item.score));
    const antes = alturasDasLinhas(container);
    container.replaceChildren(
      ...standings.map((item, indice) => standingRow(item, maxScore, empateCom(standings, indice)))
    );
    deslizar(container, antes);
  }

  // Ultrapassagem: cada linha sai de onde estava e desliza até a posição nova
  // (técnica FLIP). Quem pediu menos movimento ao sistema vê só a troca.
  const MENOS_MOVIMENTO = window.matchMedia("(prefers-reduced-motion: reduce)");

  function alturasDasLinhas(container) {
    const alturas = new Map();
    container.querySelectorAll("[data-conta]").forEach((linha) => {
      alturas.set(linha.dataset.conta, linha.getBoundingClientRect().top);
    });
    return alturas;
  }

  function deslizar(container, antes) {
    if (MENOS_MOVIMENTO.matches || !antes.size) return;
    container.querySelectorAll("[data-conta]").forEach((linha) => {
      const topo = antes.get(linha.dataset.conta);
      const distancia = topo === undefined ? 0 : topo - linha.getBoundingClientRect().top;
      if (Math.abs(distancia) < 1) return;
      linha.animate(
        [{ transform: `translateY(${distancia}px)` }, { transform: "none" }],
        { duration: 700, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" }
      );
    });
  }

  // O empate é dito na própria linha, com o horário que o decide.
  function empateCom(standings, indice) {
    const item = standings[indice];
    if (item.score <= 0) return false;
    const vizinhos = [standings[indice - 1], standings[indice + 1]];
    return vizinhos.some((vizinho) => vizinho && vizinho.score === item.score);
  }

  function horario(valor) {
    return new Date(valor).toLocaleTimeString(IDIOMA, { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  }

  function standingRow(item, maxScore, empatado) {
    const row = document.createElement("div");
    row.className = "live-rank-row";
    row.dataset.conta = String(item.account_id);

    const position = document.createElement("span");
    position.textContent = `#${item.position}`;
    // Only a climb is marked. On a projector, pointing at the team that fell
    // would be the one thing a scoreboard should never do.
    const subida = posicoesGanhas(item);
    if (subida > 0) {
      row.classList.add("live-rank-row--subiu");
      const seta = textSpan(`▲${subida}`, "live-subida");
      seta.setAttribute("aria-label", traduzir("climbed", { posicoes: subida }));
      position.append(seta);
    }

    const main = document.createElement("div");
    main.className = "live-rank-main";

    const title = document.createElement("div");
    title.className = "live-rank-title";
    title.append(textSpan(item.name), textSpan(pontos(item.score)));

    const track = document.createElement("div");
    track.className = "live-track";

    const fill = document.createElement("div");
    fill.className = "live-fill";
    fill.style.setProperty("--live-width", `${Math.round((item.score / maxScore) * 100)}%`);
    track.append(fill);

    main.append(title, track);

    const meta = document.createElement("span");
    meta.className = "live-rank-meta";
    // "Desafios", como no bloco do líder: a mesma palavra para o mesmo número.
    meta.textContent = desafios(item.solves);
    if (publicados && item.solves >= publicados) {
      meta.prepend(textSpan(traduzir("completed_all"), "live-selo-concluiu"), " ");
    }
    if (empatado && item.score_reached_at) {
      const chegada = horario(item.score_reached_at);
      const empate = textSpan(traduzir("tie_short", { hora: chegada }), "live-empate");
      empate.title = traduzir("tie_long", { hora: chegada });
      meta.append(empate);
    }

    row.append(position, main, meta);
    return row;
  }

  function renderSolves(container, solves) {
    if (!container) {
      return;
    }
    if (!solves.length) {
      container.replaceChildren(aviso(traduzir("no_solves")));
      return;
    }
    const rows = solves.slice(0, ACERTOS_VISIVEIS).map((solve) => {
      const row = solveRow(solve);
      if (!firstRender && !knownSolves.has(solveKey(solve))) {
        row.classList.add("live-solve--novo");
      }
      return row;
    });
    knownSolves = new Set(solves.map(solveKey));
    container.replaceChildren(...rows);
  }

  function solveRow(solve) {
    const row = document.createElement("div");
    row.className = solve.first_blood ? "live-solve live-solve-first" : "live-solve";

    const body = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = solve.challenge_name;
    // Being first on a challenge can only happen once, so it is worth naming.
    if (solve.first_blood) {
      const badge = document.createElement("span");
      badge.className = "live-first-blood";
      badge.textContent = traduzir("first_blood");
      title.append(" ", badge);
    }
    const detail = document.createElement("p");
    detail.textContent = `${solve.user_name}${solve.team_name ? " · " + solve.team_name : ""} · ${formatDate(solve.occurred_at)}`;
    body.append(title, detail);

    const value = document.createElement("span");
    value.className = "live-solve-value";
    value.textContent = `+${solve.value}`;

    row.append(body, value);
    return row;
  }

  // O pódio vivo: provisório durante a disputa, final no encerramento. Um degrau
  // que troca de dono acende, como a linha que sobe na classificação.
  const SVG_NS = "http://www.w3.org/2000/svg";
  const LUGARES = [1, 2, 3];
  let donosDosDegraus = [];

  function insignia(nome, classe) {
    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("class", `insignia ${classe}`);
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    const uso = document.createElementNS(SVG_NS, "use");
    uso.setAttribute("href", `#insignia-${nome}`);
    svg.append(uso);
    return svg;
  }

  function degrau(equipe, lugar) {
    const cartao = document.createElement("article");
    cartao.className = `live-degrau live-degrau--${lugar}`;
    cartao.append(insignia(lugar === 1 ? "trofeu" : "medalha", "live-degrau-insignia"),
                  textSpan(traduzir("place", { n: lugar }), "live-degrau-lugar"));
    if (!equipe) {
      cartao.classList.add("live-degrau--vago");
      cartao.append(textSpan(traduzir("awaiting_score"), "live-degrau-pontos"));
      return cartao;
    }
    if (!firstRender && donosDosDegraus[lugar - 1] !== equipe.account_id) {
      cartao.classList.add("live-degrau--chegou");
    }
    const acertos = desafios(equipe.solves);
    cartao.append(textStrong(equipe.name, "live-degrau-nome"),
                  textSpan(`${pontos(equipe.score)} · ${acertos}`, "live-degrau-pontos"));
    return cartao;
  }

  function destaque(item) {
    const cartao = document.createElement("article");
    cartao.className = "live-destaque";
    cartao.dataset.destaque = item.chave;
    const texto = document.createElement("div");
    const valor = document.createElement("em");
    valor.textContent = item.equipe ? `${item.valor} · ${item.equipe}` : item.valor;
    const criterio = document.createElement("small");
    criterio.textContent = item.criterio;
    texto.append(textSpan(item.titulo, "live-destaque-titulo"), textStrong(item.nome), valor, criterio);
    cartao.append(insignia(item.chave, "live-destaque-insignia"), texto);
    return cartao;
  }

  // Antes da largada não há classificação, nem provisória.
  function tituloDoPodio(anuncio) {
    if (anuncio.final) return traduzir("podium_final");
    return traduzir(anuncio.mostra_classificacao ? "podium_provisional" : "podium");
  }

  function renderPodio(podio) {
    if (!selectors.podio || !podio) {
      return;
    }
    setText(selectors.podioTitulo, tituloDoPodio(podio.anuncio));
    setText(selectors.podioDesfecho, podio.desfecho || traduzir("podium_pending"));
    selectors.degraus.replaceChildren(...LUGARES.map((lugar) => degrau(podio.degraus[lugar - 1], lugar)));
    selectors.destaques.replaceChildren(...podio.destaques.map(destaque));
    donosDosDegraus = podio.degraus.map((equipe) => equipe.account_id);
  }

  function renderTimeline(svg, legend, points, standings) {
    if (!svg) {
      return;
    }
    svg.replaceChildren();
    if (legend) {
      legend.replaceChildren();
    }
    svg.closest(".live-chart-shell").classList.toggle("live-chart-shell--vazio", points.length < 2);
    if (points.length < 2) {
      // Duas leituras é o mínimo para haver uma linha. Antes disso o quadro
      // fica só com a grade, e a legenda é onde cabe dizer o porquê — dentro do
      // SVG um parágrafo não seria renderizado.
      if (legend) {
        legend.replaceChildren(aviso(traduzir("timeline_pending")));
      }
      return;
    }

    const caixa = svg.getBoundingClientRect();
    const width = Math.round(caixa.width) || 900;
    const height = Math.round(caixa.height) || 280;
    const padding = { top: 24, right: 28, bottom: 40, left: 58 };
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);

    const maxScore = Math.max(...points.map((point) => point.score), 1);
    const times = points.map((point) => new Date(point.occurred_at).getTime());
    const minTime = Math.min(...times);
    const maxTime = Math.max(...times);
    const grouped = groupByTeam(points);

    renderYAxis(svg, maxScore, height, padding);
    renderXAxis(svg, minTime, maxTime, width, height, padding);

    standings.forEach((standing, index) => {
      const teamPoints = grouped.get(standing.name);
      if (!teamPoints || !teamPoints.length) {
        return;
      }
      const color = timelineColors[index % timelineColors.length];
      const pathData = teamPoints.map((point, pointIndex) => {
        const x = xForDate(point.occurred_at, minTime, maxTime, width, padding);
        const y = yForScore(point.score, maxScore, height, padding);
        return `${pointIndex === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`;
      }).join(" ");

      const path = document.createElementNS(SVG_NS, "path");
      path.setAttribute("d", pathData);
      path.style.setProperty("--live-line", color);
      path.dataset.team = standing.name;
      const title = document.createElementNS(SVG_NS, "title");
      title.textContent = `${standing.name}: ${pontos(standing.score)}, ${desafios(standing.solves)}`;
      path.append(title);
      svg.append(path);

      const last = teamPoints[teamPoints.length - 1];
      const lastX = xForDate(last.occurred_at, minTime, maxTime, width, padding);
      const lastY = yForScore(last.score, maxScore, height, padding);
      const circle = document.createElementNS(SVG_NS, "circle");
      circle.setAttribute("cx", lastX.toFixed(1));
      circle.setAttribute("cy", lastY.toFixed(1));
      circle.setAttribute("r", "5");
      circle.style.setProperty("--live-line", color);
      svg.append(circle);

      if (legend) {
        legend.append(legendRow(standing, color));
      }
    });
  }

  function renderYAxis(svg, maxScore, height, padding) {
    const tickCount = 5;
    for (let index = 0; index < tickCount; index += 1) {
      const ratio = index / (tickCount - 1);
      const score = Math.round(maxScore * (1 - ratio));
      const y = padding.top + ratio * (height - padding.top - padding.bottom);
      const label = document.createElementNS(SVG_NS, "text");
      label.classList.add("live-axis-label");
      label.setAttribute("x", (padding.left - 12).toFixed(1));
      label.setAttribute("y", (y + 4).toFixed(1));
      label.setAttribute("text-anchor", "end");
      label.textContent = score.toLocaleString(IDIOMA);
      svg.append(label);
    }
  }

  // Três marcas de horário bastam para a plateia situar a disputa no tempo.
  function renderXAxis(svg, minTime, maxTime, width, height, padding) {
    [0, 0.5, 1].forEach((ratio) => {
      const instante = minTime + ratio * (maxTime - minTime);
      const label = document.createElementNS(SVG_NS, "text");
      label.classList.add("live-axis-label");
      label.setAttribute("x", (padding.left + ratio * (width - padding.left - padding.right)).toFixed(1));
      label.setAttribute("y", (height - 12).toFixed(1));
      label.setAttribute("text-anchor", ["start", "middle", "end"][ratio * 2]);
      label.textContent = new Date(instante).toLocaleTimeString(IDIOMA, { hour: "2-digit", minute: "2-digit" });
      svg.append(label);
    });
  }

  function legendRow(standing, color) {
    const row = document.createElement("div");
    row.className = "live-legend-row";
    row.style.setProperty("--live-line", color);

    const swatch = document.createElement("span");
    swatch.className = "live-legend-swatch";

    const main = document.createElement("span");
    main.className = "live-legend-main";
    const name = document.createElement("strong");
    name.textContent = `#${standing.position} ${standing.name}`;
    const solves = document.createElement("span");
    solves.textContent = desafios(standing.solves);
    main.append(name, solves);

    const score = document.createElement("span");
    score.className = "live-legend-score";
    score.textContent = pontos(standing.score);

    row.append(swatch, main, score);
    return row;
  }

  function groupByTeam(points) {
    return points.reduce((grouped, point) => {
      if (!grouped.has(point.team_name)) {
        grouped.set(point.team_name, []);
      }
      grouped.get(point.team_name).push(point);
      return grouped;
    }, new Map());
  }

  function xForDate(value, minTime, maxTime, width, padding) {
    const timestamp = new Date(value).getTime();
    const span = Math.max(maxTime - minTime, 1);
    return padding.left + ((timestamp - minTime) / span) * (width - padding.left - padding.right);
  }

  function yForScore(score, maxScore, height, padding) {
    return height - padding.bottom - (score / maxScore) * (height - padding.top - padding.bottom);
  }

  function textSpan(value, className) {
    const span = document.createElement("span");
    span.textContent = value;
    if (className) span.className = className;
    return span;
  }

  function textStrong(value, className) {
    const strong = document.createElement("strong");
    strong.textContent = value;
    if (className) strong.className = className;
    return strong;
  }

  function formatDate(value) {
    if (!value) {
      return "-";
    }
    return new Date(value).toLocaleString(IDIOMA, {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      day: "2-digit",
      month: "2-digit",
    });
  }

  function updateDeadline(secondsRemaining) {
    deadline =
      typeof secondsRemaining === "number"
        ? Date.now() + secondsRemaining * 1000
        : null;
    paintCountdown();
  }

  function paintCountdown() {
    if (!selectors.countdown) {
      return;
    }
    const remaining =
      deadline === null ? null : Math.max(0, Math.round((deadline - Date.now()) / 1000));

    if (remaining === null) {
      selectors.countdown.hidden = true;
      return;
    }

    selectors.countdown.hidden = false;
    selectors.countdown.classList.toggle("live-countdown--reta-final",
      remaining <= RETA_FINAL_SECONDS && remaining > ULTIMO_MINUTO_SECONDS);
    selectors.countdown.classList.toggle("live-countdown--urgente", remaining <= ULTIMO_MINUTO_SECONDS);
    setText(selectors.countdownValue, relogio(remaining));
  }

  function relogio(segundos) {
    // Acima de um dia, "285:27:46" obriga a fazer conta; dias, horas e minutos
    // se leem de relance. O segundo volta a importar quando falta menos de um dia.
    if (segundos >= UM_DIA_SECONDS) {
      return traduzir("countdown_days", {
        dias: Math.floor(segundos / UM_DIA_SECONDS),
        horas: Math.floor((segundos % UM_DIA_SECONDS) / 3600),
        minutos: Math.floor((segundos % 3600) / 60),
      });
    }
    const horas = Math.floor(segundos / 3600);
    const minutos = Math.floor((segundos % 3600) / 60);
    const resto = String(segundos % 60).padStart(2, "0");
    return horas
      ? `${horas}:${String(minutos).padStart(2, "0")}:${resto}`
      : `${String(minutos).padStart(2, "0")}:${resto}`;
  }

  // Quem assiste logado quer saber onde a própria equipe está, mesmo longe das
  // dez primeiras: posição, a distância para quem está logo acima e logo abaixo.
  function vizinho(rotulo, linha, sinal) {
    const item = document.createElement("span");
    item.className = "live-minha-vizinho";
    item.append(textSpan(rotulo, "live-minha-rotulo"),
                textStrong(`${traduzir("place", { n: linha.position })} ${linha.name}`),
                textSpan(`${sinal}${pontos(linha.gap)}`, "live-minha-gap"));
    return item;
  }

  function renderMinhaPosicao(posicao) {
    if (!selectors.minha) return;
    selectors.minha.hidden = !posicao;
    if (!posicao) return;
    const principal = document.createElement("div");
    principal.className = "live-minha-principal";
    principal.append(
      textSpan(traduzir("your_team"), "live-minha-rotulo"),
      textStrong(posicao.name, "live-minha-nome"),
      textSpan(traduzir("place_of_total", { n: posicao.position, total: milhar.format(posicao.total) }), "live-minha-posicao"),
      textSpan(pontos(posicao.score), "live-minha-pontos")
    );
    const disputa = document.createElement("div");
    disputa.className = "live-minha-disputa";
    if (posicao.above) disputa.append(vizinho(traduzir("to_catch"), posicao.above, "+"));
    if (posicao.below) disputa.append(vizinho(traduzir("right_behind"), posicao.below, "−"));
    if (posicao.gap_to_leader) {
      disputa.append(textSpan(traduzir("behind_leader", { pontos: pontos(posicao.gap_to_leader) }), "live-minha-lider"));
    }
    selectors.minha.replaceChildren(principal, disputa);
  }

  async function refreshMinhaPosicao() {
    if (!AUTENTICADO) return;
    const response = await fetch("/hikari/live/minha-posicao", { credentials: "same-origin" });
    if (response.ok) renderMinhaPosicao(await response.json());
  }

  function rememberPositions(standings) {
    previousPositions = new Map(
      standings.map((item) => [item.account_id, item.position])
    );
  }

  function posicoesGanhas(item) {
    const before = previousPositions.get(item.account_id);
    return !firstRender && before !== undefined ? Math.max(0, before - item.position) : 0;
  }

  function solveKey(solve) {
    return `${solve.occurred_at}|${solve.challenge_name}|${solve.user_name}`;
  }

  async function refresh() {
    const response = await fetch("/hikari/live/data", { credentials: "same-origin" });
    if (!response.ok) {
      return;
    }
    render(await response.json());
    refreshMinhaPosicao();
  }

  refresh();
  window.setInterval(refresh, 5000);
  // The board is polled every few seconds, but a countdown has to move every
  // second or it reads as broken.
  window.setInterval(paintCountdown, 1000);
})();
