/* Traduz os diálogos de compra de dica, que o CTFd embute em inglês.
 *
 * O tema é todo em português, mas a confirmação e o erro de desbloqueio saem
 * do pacote do CTFd como `confirm()` e `alert()` com texto fixo em inglês. Num
 * evento nacional, o competidor pediria ajuda e receberia a resposta noutro
 * idioma. As duas funções são substituídas depois que o pacote carrega.
 *
 * A confirmação passa a dizer o preço: decidir sem saber quanto custa não é
 * decidir.
 */
(function () {
  "use strict";

  var MENSAGENS_DO_SERVIDOR = {
    "You do not have enough points to unlock this hint":
      "Sua equipe ainda não tem pontos suficientes para esta dica. " +
      "Resolva um desafio primeiro."
  };

  function traduzir(mensagem) {
    return MENSAGENS_DO_SERVIDOR[mensagem] || mensagem;
  }

  // O preço é lido do próprio bloco da dica. Uma busca solta por `details`
  // pegaria a lista de solves anteriores, que também é um `details` e viria
  // antes no documento.
  var SELETOR_DA_DICA = ".jchallenge-hint details summary";

  function precoDaDicaAberta() {
    var abertos = document.querySelectorAll(".jchallenge-hint details[open] > summary");
    var resumo = abertos.length ? abertos[abertos.length - 1]
                                : document.querySelector(SELETOR_DA_DICA);
    var achado = resumo && resumo.textContent.match(/(\d+)\s*ponto/);
    return achado ? achado[1] : null;
  }

  function instalar(CTFd) {
    var preco = null;

    CTFd._functions.challenge.displayUnlock = function () {
      preco = precoDaDicaAberta();
      var custo = preco ? " por " + preco + " ponto" + (preco === "1" ? "" : "s") : "";
      return window.confirm("Desbloquear esta dica" + custo + "?");
    };

    CTFd._functions.challenge.displayUnlockError = function (resposta) {
      var motivos = Object.keys(resposta.errors || {})
        .map(function (chave) { return traduzir(resposta.errors[chave]); });
      window.alert(motivos.join("\n") || "Não foi possível desbloquear a dica.");
    };

    if (CTFd.pages && CTFd.pages.challenge) {
      CTFd.pages.challenge.displayUnlock = CTFd._functions.challenge.displayUnlock;
      CTFd.pages.challenge.displayUnlockError = CTFd._functions.challenge.displayUnlockError;
    }
  }

  // O pacote do tema define window.CTFd de forma assíncrona; a instalação
  // espera por ele em vez de assumir a ordem de carregamento.
  var tentativas = 0;
  var relogio = setInterval(function () {
    tentativas += 1;
    if (window.CTFd && window.CTFd._functions && window.CTFd._functions.challenge) {
      clearInterval(relogio);
      instalar(window.CTFd);
    } else if (tentativas > 100) {
      clearInterval(relogio);
    }
  }, 100);
})();
