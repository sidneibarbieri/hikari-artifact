/* Soluções comentadas: filtra por texto e categoria, e abre ou fecha todas de
 * uma vez para conduzir o debriefing. */
(function () {
  "use strict";
  var busca = document.querySelector("[data-busca]");
  var categoria = document.querySelector("[data-categoria]");
  var alternar = document.querySelector("[data-alternar-todas]");

  function filtrar() {
    var termo = busca.value.trim().toLowerCase();
    document.querySelectorAll(".hikari-solucoes-categoria").forEach(function (secao) {
      var daCategoria = !categoria.value || secao.dataset.nomeDaCategoria === categoria.value;
      var visiveis = 0;
      secao.querySelectorAll(".hikari-solucao").forEach(function (solucao) {
        var mostra = daCategoria && solucao.textContent.toLowerCase().indexOf(termo) !== -1;
        solucao.hidden = !mostra;
        visiveis += mostra ? 1 : 0;
      });
      secao.hidden = visiveis === 0;
    });
  }

  alternar.addEventListener("click", function () {
    var abrir = alternar.getAttribute("aria-expanded") !== "true";
    document.querySelectorAll(".hikari-solucao").forEach(function (solucao) {
      solucao.open = abrir;
    });
    alternar.setAttribute("aria-expanded", String(abrir));
    alternar.textContent = window.hikariTexto(abrir ? "solutions_close_all" : "solutions_open_all");
  });
  busca.addEventListener("input", filtrar);
  categoria.addEventListener("change", filtrar);
})();
