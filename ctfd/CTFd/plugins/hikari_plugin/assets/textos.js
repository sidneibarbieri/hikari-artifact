// Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
/* Os textos que os scripts mostram vêm do template, já no idioma de quem lê,
 * em `window.HIKARI_TEXTOS`. `hikariTexto("chave", {nome: valor})` troca cada
 * {nome} pelo valor. Chave ausente é defeito de tradução e estoura aqui.
 */
(function () {
  "use strict";

  window.HIKARI_TEXTOS = window.HIKARI_TEXTOS || {};

  window.hikariTexto = function (chave, valores) {
    const modelo = window.HIKARI_TEXTOS[chave];
    if (modelo === undefined) {
      throw new Error(`Missing translation: ${chave}`);
    }
    return modelo.replace(/\{(\w+)\}/g, (_, nome) => String(valores[nome]));
  };
})();
