/* Os diálogos de compra de dica, no idioma de quem joga.
 *
 * A confirmação e o erro de desbloqueio saem do pacote do CTFd como
 * `confirm()` e `alert()` com texto fixo em inglês. As duas funções são
 * substituídas depois que o pacote carrega, com o texto que o template publica
 * em `window.HIKARI_TEXTOS`.
 *
 * A confirmação passa a dizer o preço: decidir sem saber quanto custa não é
 * decidir.
 */
(function () {
  "use strict";

  var TEXTOS = window.HIKARI_TEXTOS;
  var SEM_PONTOS = "You do not have enough points to unlock this hint";

  function traduzir(mensagem) {
    return mensagem === SEM_PONTOS ? TEXTOS.not_enough_points : mensagem;
  }

  // O preço é lido do próprio bloco da dica. Uma busca solta por `details`
  // pegaria a lista de solves anteriores, que também é um `details` e viria
  // antes no documento.
  var SELETOR_DA_DICA = ".jchallenge-hint details summary";

  function precoDaDicaAberta() {
    var abertos = document.querySelectorAll(".jchallenge-hint details[open] > summary");
    var resumo = abertos.length ? abertos[abertos.length - 1]
                                : document.querySelector(SELETOR_DA_DICA);
    return resumo ? resumo.dataset.custo || null : null;
  }

  function perguntaDeDesbloqueio(preco) {
    if (!preco) {
      return TEXTOS.unlock_hint;
    }
    return preco === "1" ? TEXTOS.unlock_hint_one : TEXTOS.unlock_hint_many.replace("{price}", preco);
  }

  function instalar(CTFd) {
    var preco = null;

    CTFd._functions.challenge.displayUnlock = function () {
      preco = precoDaDicaAberta();
      return window.confirm(perguntaDeDesbloqueio(preco));
    };

    CTFd._functions.challenge.displayUnlockError = function (resposta) {
      var motivos = Object.keys(resposta.errors || {})
        .map(function (chave) { return traduzir(resposta.errors[chave]); });
      window.alert(motivos.join("\n") || TEXTOS.unlock_hint_failed);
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
