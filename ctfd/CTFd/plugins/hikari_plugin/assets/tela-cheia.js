/* Tela cheia para projeção: sem o menu do site, com saída sempre visível.
 *
 * Qualquer página com um botão [data-tela-cheia] ganha o modo. Sair é possível
 * pelo botão flutuante, pela tecla Esc (que encerra a tela cheia) ou pelo mesmo
 * botão do cabeçalho.
 */
(function () {
  "use strict";

  const botao = document.querySelector("[data-tela-cheia]");
  if (!botao) {
    return;
  }

  const saida = document.createElement("button");
  saida.type = "button";
  saida.className = "tela-cheia-saida";
  saida.setAttribute("aria-label", hikariTexto("fullscreen_leave_esc"));
  saida.append(botao.querySelector(".tela-cheia-icone--sair").cloneNode(true), textoDaSaida());
  saida.hidden = true;
  document.body.append(saida);

  function textoDaSaida() {
    const rotulo = document.createElement("span");
    rotulo.textContent = hikariTexto("fullscreen_leave");
    const tecla = document.createElement("kbd");
    tecla.textContent = "Esc";
    const conjunto = document.createDocumentFragment();
    conjunto.append(rotulo, tecla);
    return conjunto;
  }

  // Na projeção, o botão de saída não pode cobrir o placar: aparece quando o
  // mouse se mexe e some logo depois. Esc e o botão do cabeçalho seguem valendo.
  const ESPERA_PARA_ESCONDER_MS = 2500;
  let temporizador = null;

  function mostrarSaida() {
    if (!document.body.classList.contains("tela-cheia-ativa")) return;
    saida.hidden = false;
    window.clearTimeout(temporizador);
    temporizador = window.setTimeout(function () { saida.hidden = true; }, ESPERA_PARA_ESCONDER_MS);
  }

  function aplicar(ativo) {
    document.body.classList.toggle("tela-cheia-ativa", ativo);
    botao.setAttribute("aria-pressed", String(ativo));
    const rotulo = hikariTexto(ativo ? "fullscreen_leave" : "fullscreen");
    botao.setAttribute("aria-label", rotulo);
    botao.title = rotulo;
    if (ativo) {
      mostrarSaida();
    } else {
      window.clearTimeout(temporizador);
      saida.hidden = true;
    }
  }

  async function entrar() {
    aplicar(true);
    if (document.documentElement.requestFullscreen && !document.fullscreenElement) {
      await document.documentElement.requestFullscreen();
    }
  }

  async function sair() {
    aplicar(false);
    if (document.fullscreenElement) {
      await document.exitFullscreen();
    }
  }

  botao.addEventListener("click", function () {
    return document.body.classList.contains("tela-cheia-ativa") ? sair() : entrar();
  });
  saida.addEventListener("click", sair);
  document.addEventListener("mousemove", mostrarSaida);
  // Esc encerra a tela cheia pelo navegador; o modo acompanha.
  document.addEventListener("fullscreenchange", function () {
    if (!document.fullscreenElement) {
      aplicar(false);
    }
  });
})();
