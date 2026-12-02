// Abre e fecha o menu no celular. As páginas anônimas não carregam o JavaScript
// do Bootstrap, e sem ele o botão do menu não fazia nada.
(function () {
  document.querySelectorAll("[data-hikari-menu]").forEach((botao) => {
    const menu = document.getElementById(botao.dataset.hikariMenu);
    botao.addEventListener("click", () => {
      const aberto = menu.classList.toggle("hikari-menu-aberto");
      botao.setAttribute("aria-expanded", String(aberto));
      botao.setAttribute("aria-label", aberto ? "Fechar o menu" : "Abrir o menu");
    });
  });
})();
