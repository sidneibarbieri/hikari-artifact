/* Solução comentada: o competidor troca os pontos do desafio pelo caminho.
 *
 * A dica ajuda a chegar lá; esta caixa entrega a resposta, o raciocínio e o que
 * o caso ensina. Por isso custa o desafio inteiro — e a troca é irreversível,
 * então a confirmação diz exatamente o que se perde.
 *
 * Os módulos do tema iniciam o Alpine antes deste script rodar, então o evento
 * `alpine:init` já passou quando ele chega. Registrar tarde funciona para o
 * modal do desafio, que o Alpine só monta ao abrir cada desafio; esperar pelo
 * evento deixava o componente indefinido e a solução nunca aparecia.
 */
(function () {
  "use strict";

  var RAIZ = "/hikari/challenges/";

  function confirmarTroca() {
    return window.confirm(
      "Ver a solução encerra este desafio para a sua equipe: ele deixa de " +
      "pontuar, e não há como desfazer.\n\nAbrir mesmo assim?");
  }

  function tokenDeSeguranca() {
    return (window.init && window.init.csrfNonce) || "";
  }

  async function pedir(caminho, metodo) {
    var resposta = await window.fetch(caminho, {
      method: metodo,
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "CSRF-Token": tokenDeSeguranca() }
    });
    if (!resposta.ok) {
      throw new Error("A plataforma recusou o pedido da solução comentada");
    }
    return resposta.json();
  }

  function componente() {
    return {
      exists: false,
      available: false,
      opened: false,
      costsScore: false,
      content: { answer: "", how_to_solve: "", worth_knowing: "" },

      async load(desafio) {
        this.desafio = desafio;
        this.aplicar(await pedir(RAIZ + desafio + "/licao", "GET"));
      },

      async open() {
        if (this.costsScore && !confirmarTroca()) {
          return;
        }
        this.aplicar(await pedir(RAIZ + this.desafio + "/aprender", "POST"));
      },

      aplicar(estado) {
        this.exists = estado.exists;
        this.available = estado.available;
        this.opened = estado.opened;
        this.costsScore = estado.exists && !estado.opened && !estado.already_solved;
        this.content = estado.content || this.content;
      }
    };
  }

  function registrar() {
    window.Alpine.data("Lesson", componente);
  }

  if (window.Alpine) {
    registrar();
  } else {
    document.addEventListener("alpine:init", registrar);
  }
})();
