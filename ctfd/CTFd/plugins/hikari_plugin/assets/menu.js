// Abre e fecha o menu no celular. As páginas anônimas não carregam o JavaScript
// do Bootstrap, e sem ele o botão do menu não fazia nada.
(function () {
  document.querySelectorAll("[data-hikari-menu]").forEach((botao) => {
    const menu = document.getElementById(botao.dataset.hikariMenu);
    botao.addEventListener("click", () => {
      const aberto = menu.classList.toggle("hikari-menu-aberto");
      botao.setAttribute("aria-expanded", String(aberto));
      botao.setAttribute("aria-label", hikariTexto(aberto ? "menu_close" : "menu_open"));
    });
  });
})();

// O menu da conta fecha ao clicar fora dele e com a tecla Esc.
(function () {
  const contas = document.querySelectorAll(".hikari-conta");
  function fecharFora(evento) {
    contas.forEach((conta) => {
      if (!conta.contains(evento.target)) conta.open = false;
    });
  }
  document.addEventListener("click", fecharFora);
  document.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape") contas.forEach((conta) => { conta.open = false; });
  });
})();
