# Registro de mudanças

O Hikari é numerado por linhagem de execução, não por sprint. Uma versão nova
sai quando o portão de conferência passa inteiro e alguma coisa mudou para quem
opera ou compete.

## 1.6.1 — registro à vista

Nada muda na prova. A obra passa a declarar o próprio registro onde quem
implanta e quem compete o encontra.

- **Registro no INPI dentro do software**: o rodapé de toda página mostra
  "Registro INPI BR 51 2026 012310-0"; `GET /hikari/versao` devolve o autor e o
  registro junto com a versão; o `LICENSE` abre com o processo; e o cabeçalho
  de cada arquivo-fonte cita o número. Uma cópia carrega o aviso consigo.
- **DOI**: cada versão pública é arquivada no Zenodo. O DOI que reúne todas as
  versões é 10.5281/zenodo.25018879 e entra no `CITATION.cff`.

## 1.6.0 — noite e luz

Muda a cor e a marca, e passa a exigir o termo de consentimento para pesquisa.
Os pontos continuam calculados do mesmo jeito; o pacote de dados vai ao
esquema 1.2.0 e só leva quem aceitou o termo. A licença passa a conceder o uso
não comercial de imediato, mediante registro, citação e crédito.

- **Licença não comercial automática** (`LICENSE`, item 4.1): ensino, pesquisa
  e avaliação técnica sem fins lucrativos passam a ser licenciados de graça a
  quem registrar o uso, citar o software e o artigo e manter o crédito visível.
  Antes era preciso autorização escrita. O uso comercial continua exigindo
  contrato pago. O registro é como o titular fica sabendo de cada uso.
- **Crédito de autoria no rodapé**: toda página mostra "Hikari, de Sidnei
  Barbieri", com link para a página do projeto.
- **`CITATION.cff` e `.zenodo.json`**: como citar, e os metadados para
  arquivar cada versão com DOI.
- **Paleta noite e luz**: fundo azul-noite (`#0b1020`), texto marfim, ciano
  (`#5cc8e8`) para ação, link, ao vivo e dados, ouro (`#f0b23e`) só para valor
  e vitória: lâmina da marca, 1º lugar, pontos, prêmio e reta final. O verde da
  1.5 saiu: em simulação de deuteranopia e protanopia ele se aproximava do
  ouro; ciano e ouro continuam distintos. Sucesso, alerta e erro ainda se
  aproximam entre si sob simulação, por isso todo estado leva texto ou ícone.
  Os 46 pares de contraste do conferidor passam em AA; o tom de erro ficou mais
  claro (`#f26d6d`) para passar sobre a superfície mais alta.
- **Marca pequena e marca de papel**: `hikari-marca-pequena.svg`, desenhada
  numa grade de 32 px com anel e pilares mais grossos, vai na barra de
  navegação, no painel e no ícone da aba; a marca grande ficava com o anel em
  fio de cabelo abaixo de 24 px. `hikari-marca-clara` (SVG e PNG) serve a
  certificado, proposta e ofício em fundo branco. A interface continua só
  escura.
- **Endereços da marca com versão**: as imagens da marca são pedidas com
  `?v=<versão>`, porque o tema manda guardar arquivos estáticos por uma hora e
  quem já visitou veria a marca antiga.
- **Ultrapassagem no placar ao vivo**: quando uma equipe sobe, as linhas
  deslizam para as novas posições (700 ms) e a que subiu mostra `▲N` por alguns
  segundos, com o número de posições ganhas no rótulo acessível. Com
  `prefers-reduced-motion` ativo, as linhas trocam de lugar sem movimento.
- **Ouro só no topo**: no placar ao vivo e na classificação completa, só o
  número e a barra do 1º lugar ficam em ouro; os demais usam o ciano. Os
  quadros de orientação na página da equipe e no guia passam ao ciano.
- **Dificuldade sem semáforo**: Fácil, Médio e Difícil deixam o verde, o
  laranja e o vermelho, que já significam acerto, alerta e erro. A palavra e as
  barras dizem o nível, na cor da marca. O lilás do pulso e dos momentos do
  placar passa ao ciano.
- **Placar sem cartão vazio**: antes do primeiro ponto o cartão "Quem lidera"
  sai, e o panorama da competição ocupa a linha; o pódio já anuncia os lugares
  vagos. "1 equipe" e "1 competidor" no singular.
- **Aviso de privacidade visível**: o link no cadastro tem cor de link, e a capa
  avisa, junto a "Crie uma conta", que a atividade entra em pesquisa
  pseudonimizada.
- **Termo de consentimento para pesquisa**: competir passa a exigir o aceite
  do termo (`/hikari/termo`), numa caixa obrigatória do cadastro. Quem entra
  pelo Google, ou tinha conta antes do termo, encontra a página do termo antes
  de qualquer outra. O aceite fica gravado com a versão do texto e o momento,
  e o pacote científico (esquema 1.2.0) só leva quem aceitou; `edicao.json`
  conta os que ficaram de fora. `HIKARI_RESEARCH_CONSENT=external` desliga a
  exigência quando a organização colhe o termo por fora.
- **Endereço de retorno do Google no painel**: com a entrada pelo Google
  ligada, o painel de execuções mostra o URI exato que o cliente OAuth precisa
  listar no console do Google; sem ele, o Google recusa a entrada com
  `redirect_uri_mismatch`.
- **Certificado na paleta de papel**: tinta azul-noite, ouro de papel
  (`#92670F`), o anel da marca ao fundo em tom quase de papel, e as linhas
  Realização e Apoio da edição, como na capa e no placar.
- **Guia de identidade** (`docs/IDENTIDADE.md`) reescrito para a paleta nova,
  com a regra do ouro, as três versões da marca e a nota sobre daltonismo.

## 1.5.3 — identidade de evento institucional

Muda o que identifica a edição e a plataforma diante do público. Os pontos
continuam calculados do mesmo jeito; mudam três coisas além da aparência: o
placar e o pódio só listam quem acertou pelo menos um desafio, a regra das
soluções comentadas passa a ser escolhida no painel, e o pacote de dados da
pesquisa vai ao esquema 1.1.0 (aulas abertas e regra da edição). A abertura
publicada na tag v1.5.3 dizia que dados e regras não mudavam; esta é a correta.

- **Realização e apoio por edição**: o cartão de cada execução, no painel do
  administrador, ganha os campos Realização e Apoio (instituições separadas por
  ponto e vírgula). Os nomes aparecem em texto na capa, no placar ao vivo e no
  pódio, e somem quando os campos estão vazios. Duas colunas novas em
  `hikari_competition_runs`, criadas no boot como as anteriores.
- **Rodapé institucional**: marca e lema de um lado; aviso de privacidade,
  contato da organização (`HIKARI_CONTACT_EMAIL`, opcional), versão em
  execução e crédito ao CTFd do outro.
- **Aviso de privacidade em `/privacidade`**: resume `docs/PRIVACY.md` para
  quem participa: o que fica registrado, para quê, pseudonimização dos dados de
  pesquisa, segurança e direitos do titular (LGPD, art. 18).
- **Cartão de compartilhamento**: um link do Hikari colado num mensageiro ou
  rede social mostra a marca, a promessa da capa e o ritmo do canal de comando
  do cenário Aurora (1200 × 630, gerado por `gerar_marca.py`).
- **Placar para o telão**: em tela cheia, o pódio ocupa até 84rem, nomes e
  pontos crescem com a largura da tela. Os degraus ainda vazios perdem a borda
  tracejada e ficam apenas apagados.
- **SIEM**: o Discover do Kibana abre com as colunas `event.dataset`,
  `host.name`, `event.action` e `message`, em vez de um bloco de JSON por
  linha.
- **Certificado**: a frase do PDF dizia "participou da" antes de qualquer
  nome de evento, errando a concordância com nomes masculinos ("participou da
  Minicurso…"). Agora diz "participou da competição de caça a ameaças
  (threat hunting) <nome>", correta para qualquer nome.
- O resumo do pódio concorda no singular ("1 equipe", e não "1 equipes").
- A estação `WKS-ENG-117` da capa não se parte mais no hífen no celular.
- **Placar só com quem acertou**: no treino, toda equipe nasce com os pontos
  iniciais (verba para dicas). O placar, o pódio, o destaque de maior
  pontuação, a troca de líder e a legenda da evolução passam a contar apenas
  quem resolveu pelo menos um desafio; antes, 300 pontos sem nenhum acerto
  bastavam para liderar.
- **Pódio vazio mais discreto**: o degrau ainda sem dono mostra só a posição e
  "aguardando pontuação", baixo, sem nome provisório.
- **Contagem regressiva legível**: com 24 horas ou mais pela frente, o placar
  mostra dias, horas e minutos ("11 d 21 h 16 min") em vez de "285:27:46".
- **"Quem lidera" vago centralizado**: uma regra posterior desfazia o
  centramento do estado vazio e deixava o cartão com um vão abaixo do texto.
- **Menu indica a tela atual** (`aria-current="page"`, sublinhado na cor
  primária).
- **Login com Google exige um client ID bem formado**: um identificador fora do
  formato `<número>-<hash>.apps.googleusercontent.com` mantém o botão
  escondido e registra um aviso, em vez de levar o competidor à tela de erro
  `invalid_client` do Google.
- **Aviso de privacidade no cadastro**: sem termos próprios configurados, o
  formulário de cadastro lembra que criar a conta é confirmar a leitura do
  aviso de privacidade.
- O cartão de demonstração da capa transbordava entre 981 e 1200 px. Agora a
  coluna do domínio quebra linha quando falta espaço, sem depender do tamanho
  dos textos; conferido de 390 a 1366 px, nas duas línguas.
- **Regra das soluções comentadas no cartão da execução**: o administrador vê e
  escolhe, antes da largada, se a solução abre depois do encerramento
  (competição), durante a prova ao custo dos pontos (treino) ou nunca. Depois
  da largada a regra não muda.
- **Aulas abertas no pacote de dados** (esquema 1.1.0): `aulas_abertas.jsonl`
  registra quem abriu cada solução e quando, e `edicao.json` traz a regra em
  vigor, para que a análise separe acertos com e sem ajuda.
- **Alerta do Google no painel**: com um client ID fora do formato, o painel
  de execuções avisa o administrador, além do registro do servidor.
- `docs/IDENTIDADE.md` fixa as duas grafias da marca (`HIKARI` só como
  logotipo, `Hikari` no texto), registra a decisão tipográfica e lista as peças
  fora da tela.
- Correção no painel de execuções: o alerta de desafios inalcançáveis tinha
  perdido o estilo por um seletor partido no CSS.

## 1.5.2 — capa que mostra o produto

Só a página inicial e o menu de quem ainda não entrou mudam. Pontuação, dados
e regras continuam iguais.

- **A promessa vira o título**: "Threat hunting gamificado, individual ou em
  equipe" passa a ser o título da capa; o nome Hikari e o lema "Siga a
  evidência" ficam numa linha de marca acima dele, em vez de repetir em letras
  enormes o logotipo do menu.
- **Uma caçada real no lugar do monograma**: ao lado do texto, um painel de
  investigação do cenário de demonstração Aurora Telecom (fictício), com os
  números do gabarito. A consulta agrupa o DNS por domínio. O domínio mais
  consultado é a isca: 8.640 consultas vindas de 120 estações. O canal é
  `telemetria-aurora-cdn.net`: 719 consultas de uma só estação, a cada 285 a
  315 s. O painel termina na resposta aceita, que libera nova evidência.
- **Cabe na primeira tela** a 1366 × 768 (medido: termina em 764 px). Os
  blocos Competir, Caçar e Estudar ficam abaixo da dobra em vez de cortados.
- **Menu do visitante enxuto**: quem ainda não entrou vê Ao vivo e Como
  participar; Questionário, Usuários, Equipes e Desafios aparecem depois da
  entrada.
- No celular, o monograma sai da capa e o painel se ajusta à largura da tela,
  sem rolagem lateral.

## 1.5.1 — revisão das telas restantes

Revisão visual da janela de desafio, do celular e do painel. Nada muda na
pontuação, nos dados ou nas regras.

- **Capa**: os textos deixam de falar só de equipes e cobrem as duas
  modalidades ("Threat hunting gamificado, individual ou em equipe"); o dado
  de pesquisa sai da apresentação e fica no bloco Estudar. Um único botão
  principal, conforme a sessão (criar conta, entrar ou entrar no
  laboratório), seguido de "Como participar" e do link para o placar; a
  competição em andamento aparece com a modalidade e o horário de
  encerramento. Cabe na primeira tela a 1366 px.
- **Janela do desafio**: botão de fechar visível; o enunciado deixa de rolar
  dentro de uma caixa de 40% da altura e flui com a janela; a oferta de
  solução comentada empilha texto e botão na coluna estreita; a dica perde a
  caixa dupla e o fundo verde herdado.
- **Ícones invisíveis**: o tema não carrega o Font Awesome, então o link de
  site nos perfis e listas, o download de arquivos, os botões de compartilhar
  e o indicador de carregamento não apareciam. Passam a usar o sprite SVG,
  texto ou um indicador desenhado em CSS.
- **Perfis sem acertos** não mostram mais barras vazias com 0%.
- **Celular**: a seta do menu da conta volta para a mesma linha do nome; o
  contador de desafios de cada caso não quebra em duas linhas.
- **Painel de competições**: botões do cabeçalho numa linha só e fuso horário
  pelo nome legível ("Horário de Brasília") em vez do identificador técnico.

## 1.5.0 — identidade visual nova

A marca e a aparência do Hikari foram refeitas para competições
institucionais. O que a plataforma faz não mudou.

- **Marca nova**: monograma em H atravessado por uma lâmina, num anel
  esmeralda e ouro. É desenhada em código (`deploy/identidade/gerar_marca.py`)
  e substitui o emblema e as ilustrações anteriores, que saíram do repositório.
- **Paleta sóbria**: fundo quase preto e neutro, texto cor de osso, esmeralda
  para ação e ouro para destaque. Os valores vivem só em `tokens.css`; as
  folhas de estilo usam os canais de cor em vez de repetir números.
- **Capa e tela de entrada** mostram a marca sobre uma grade fina, no lugar da
  ilustração da espada. O nome aparece em caixa alta, com espaçamento largo.
- **Tipografia**: Inter em toda a interface; cantos mais retos.
- **Favicon** simplificado para 16 a 48 px, e certificado com a marca nova.
- Guia da identidade em `docs/IDENTIDADE.md`.
- **Contraste**: todo texto da paleta passa no mínimo do WCAG 2.1 AA (4,5:1)
  sobre todas as superfícies; na 1.4.0 o texto esmaecido e o vermelho de erro
  ficavam abaixo em quatro combinações. `verify_identity.sh` mede a paleta e
  confere que as telas usam a marca nova.
- **Perfis de equipe e usuário**: sem tentativas, o percentual de acertos
  mostrava "NaN%"; agora mostra 0.00%. A colocação saía "1st º lugar" e
  passa a sair "1º lugar" em português e "1st place" em inglês. As barras de
  acerto e erro usam as cores da paleta.
- **Restos da paleta antiga**: fundos azul-marinho em configurações, janela de
  desafio e placar ao vivo, o ciano neon do pulso ao vivo e verdes e vermelhos
  avulsos passam a vir dos tokens; o ao vivo ganha o tom aço `--hikari-info`.
  Toda folha de estilo e script do plugin passa a levar no endereço a data de
  modificação do arquivo (`ativos.py`), e as páginas deixam de carregar o tema
  uma segunda vez sem versão; assim o navegador não mistura arquivos de duas
  versões depois de uma atualização.
- **Menu do site**: a barra mostra só a navegação do evento; idioma, um sino
  de notificações com contagem e um menu da conta (painel, análise, equipe,
  perfil, configurações e saída) ficam à direita. Logado como administrador, o
  menu tinha 13 itens e quebrava em duas linhas a 1366 px; agora cabe em uma.
  Os ícones são desenhados em SVG no próprio tema (`components/icone.html`):
  os da versão anterior dependiam de uma fonte de ícones que não carregava.
- **Tela cheia**: o botão de texto, que se sobrepunha ao cabeçalho, virou um
  ícone de expandir e recolher, com nome acessível. A saída na projeção é uma
  pílula discreta com a tecla Esc, que some quando o mouse para.
- **Login com Google**: a suíte passa a confirmar que o botão aparece no login
  e no cadastro quando as credenciais estão configuradas.
- **Revisão tela a tela**:
  - O menu do capitão (editar equipe, escolher capitão, convidar, dissolver)
    era feito de ícones de uma fonte que não carregava e ficava invisível;
    agora são botões com texto, só para o capitão, e "Dissolver" em vermelho.
  - Os modais da equipe abriam sem camada nem moldura, soltos no topo da
    página. Os botões de copiar o convite e o token e o de revogar token
    também eram ícones invisíveis e passam a ter texto.
  - O `apply_theme.sh` gravava no banco um segundo link para `theme.css`, sem
    a versão do arquivo. O navegador podia trazer do cache a cópia antiga por
    cima da nova. O script agora limpa esse link, e `verify_identity.sh` exige
    que cada página carregue o tema uma única vez.
  - Perfis: os prêmios aparecem em lista (nome, descrição, valor), e uma frase
    discreta aparece quando não há acertos, usuários, equipes ou notificações.
    O gráfico por categoria não lança mais erro antes de os dados chegarem.
  - Placar ao vivo: o sufixo do nome do evento ("— treino") aparece como
    edição abaixo do título, e não mais como "treino." solto antes da
    descrição. Relógios, pódio, "sua equipe" e o pulso perdem as molduras
    aninhadas e ficam com uma linha lateral.
  - Desafios sem o rótulo "Categoria" repetido; abas de configurações
    empilhadas, sem a seta dupla no seletor; cabeçalhos de tabela alinhados
    às colunas; no celular, sem o botão de tela cheia.
- **Paleta na proporção 60-30-10**: o verde de sucesso e o âmbar de alerta eram
  tons genéricos, quase iguais ao esmeralda e ao ouro da marca. O sucesso passa
  a usar o esmeralda claro, e o alerta um âmbar queimado, distinto do ouro dos
  prêmios. Os rótulos de seção saem do verde para o cinza, e o esmeralda fica
  reservado à ação. Os 46 pares de contraste continuam acima do WCAG AA.

## 1.4.0 — português e inglês

Versão preparada para o depósito no INPI. Todas as telas do Hikari, do
competidor e da organização, falam português e inglês; o português é o mesmo
texto de antes, agora no catálogo de traduções.

- **O idioma é escolhido no menu.** Vale a escolha da conta, depois a da
  sessão, depois o padrão da instalação (`HIKARI_DEFAULT_LOCALE`, português)
  e por fim o navegador. O núcleo do CTFd não muda: o Hikari entra no
  Flask-Babel com um catálogo próprio.
- **Página inicial, questionário e rodapé saem de templates**, e não mais de
  conteúdo gravado no banco num idioma só.
- **Jargão de segurança fica em inglês nos dois idiomas**: CTF, *flag*,
  *threat hunting*, *writeup*, SIEM, *log*, *hash*.
- **As mensagens que o Hikari escreveu no núcleo do CTFd também mudam de
  idioma**: resultado da resposta e tentativas restantes, cadastro e login,
  equipes, avisos de prova pausada ou encerrada e os e-mails de senha.
- **Cada resposta do questionário grava o idioma** em que foi dada.
- **Um teste reprova texto fora do catálogo** em template, script e módulo
  Python, e mensagem sem tradução.
- **Fica em português de propósito**: o pacote científico, os painéis do
  Kibana e o conteúdo dos cenários, que vem do pacote de desafios.

## 1.3.1 — prova inteira no navegador, com carga

Versão conferida depois de uma prova inteira jogada no
navegador numa instalação nova — cenário Aurora, organizador e competidor, da
largada ao certificado — e de carga: 300 navegações simultâneas, 100 investigações
simultâneas no SIEM e 90 cadastros em rajada, sem nenhuma falha.

- **Depois do fim, o SIEM segue aberto para estudo** quando a prova oferece
  solução comentada. A solução manda refazer a busca no SIEM, que fechava no
  encerramento. Antes do início ele continua fechado, e a exportação científica
  segue recortada pela janela da prova.
- **O acerto depois do fim diz que não pontua.** A tela mostrava só "Correto".
- **Impressões dos pacotes do treino** atualizadas no roteiro.

## 1.3.0 — instalação configurável e repositório só da ferramenta

- **O que é da instalação sai do código.** Quem assina os certificados vem de
  `HIKARI_CERTIFICATE_ISSUER` e `HIKARI_CERTIFICATE_INSTITUTION`, e o endereço
  de conferência é o domínio em que a instalação responde. Os arquivos do Nginx
  de `www` e do treino viram modelos preenchidos a partir de `HIKARI_DOMAIN`, e
  os pacotes do treino vêm de `HIKARI_TREINO_CENARIOS`. Um teste impede que um
  domínio ou instituição de instalação volte a ser escrito no código.
- **O repositório é só da ferramenta.** O minicurso, obra conjunta com créditos
  próprios, passa a ter repositório separado; a plataforma, de autor único, não
  o carrega mais.

## 1.2.3 — conferida em uso real

Criação e edição de desafio pelas telas do painel, aviso por e-mail, SIEM,
placar ao vivo e atestação de licença, numa instalação nova.

- **O script de edição do tipo Hikari deixa de ser um arquivo vazio**, que o
  servidor web recusava enviar, registrando erro a cada abertura da tela.

## 1.2.2 — licença explícita e revisão estática

- **Licença:** é vedado todo uso comercial sem negociação prévia e contrato
  escrito de licença paga; ensino e pesquisa sem fins lucrativos dependem de
  autorização escrita, que pode ser gratuita. Resumo em inglês no topo.
- **Revisão estática do código próprio** sem pendências: imports sem uso e
  f-strings sem variável removidos; reexportações declaradas.

## 1.2.1 — reescrita do que coincidia com o projeto anterior

- **Nada vem do projeto anterior.** O esqueleto do tipo de desafio, o modelo,
  os formulários, o aviso por e-mail e o cadastro de desafio pelo painel foram
  reescritos; as folhas de estilo sem uso saíram. As 41 linhas que ainda
  coincidem com aquele repositório são as que o Logstash, o Kibana, o CTFd e o
  Nginx impõem a quem os usa.
- **Slogan próprio:** "siga a evidência".

## 1.2.0 — Ciber Week Brisanet 2026 e treino

Linhagem que operou a 1ª Ciber Week Brisanet, em 15 de outubro de 2026, com 36
equipes e 165 desafios, e a instância de treino do minicurso.

### Prova

- **Construtor único da competição**, com as mesmas regras para todo cenário;
  o cenário vira parâmetro e a cadeia do incidente vira onda.
- **Conferências de curadoria por máquina:** solubilidade dos 165 desafios
  contra o índice em que vivem, ondas e largada sem armadilha, e toda dica
  levando à resposta.
- **Equipe oculta não libera onda** para a competição inteira, e cada execução
  define o tamanho das equipes.
- **Cadastro aberto ou fechado pelo operador**, valendo também para o login com
  Google.

### Depois da prova

- **Solução comentada** em cada desafio, com a busca provada no Kibana.
- **Questionário e certificado em PDF** nominal, com código verificável, para
  quem atuou e respondeu.
- **Placar ao vivo e premiação** com pódio, destaques que não premiam chute e
  desempate único em todas as telas.
- **Pacote científico versionado** de cada edição, pseudonimizado, com a tabela
  de correspondência guardada à parte.

### Treino

- **Instância de treino ao lado da produção** (`deploy/treino/`), isolada da
  prova, com a mesma experiência de equipes e respostas, pontos iniciais para
  as dicas e solução comentada durante a prática.

### Operação

- **Projetos descartáveis levam suas imagens ao sair**, e a subida para quando
  a definição de um índice não chega ao contêiner.
- **Nome da obra declarado em um único ponto:** Hikari.

## 1.1.0 — estabilização pós-RESEG 2026

Primeira linhagem depois de uma competição nacional. Tudo aqui nasceu de um
problema observado em prova, não de uma ideia de mesa.

### Desafios inequívocos

- **O enunciado passa a declarar o escopo.** Sete desafios abriam narrando uma
  janela — "durante a janela de manutenção programada" — que o competidor lia
  como filtro de busca. Filtrando, a resposta mudava. Isso recusou **38
  submissões corretas, de 8 equipes**. O acervo é a junção de dois incidentes
  estruturalmente idênticos, de 2025 e de 2026, com frotas de endereço físico
  que não compartilham nenhum valor; sem dizer até onde procurar, os dois
  respondem. Nenhuma flag estava errada.
- **Resposta empatada reprova na curadoria** (`determinismo.py`). Empate deixa a
  equipe defender a outra resposta e ter razão. Das 86 perguntas de ranking,
  85 têm resposta única e uma lidera por um registro.
- **Resposta que muda quando a onda cai reprova** (`estabilidade_temporal.py`).
  Distingue o defeito que se conserta datando a pergunta do que se conserta
  prendendo o desafio à onda.
- **Gabarito que discorda da flag reprova**, em vez de cair numa família mais
  frouxa de conferência. Foi esse furo que deixou passar os seis defeitos do
  RESEG.
- **O verificador aceita todas as grafias cadastradas.** Comparava só com a
  primeira e reprovava os dois desafios de carimbo, que aceitam UTC e Brasília
  para o mesmo instante. Falha falsa ensina o operador a ignorar o relatório.

### Ensino

- **Solução comentada**, em três partes: a resposta, o raciocínio e o que o caso
  ensina. Abrir custa o desafio, e a troca é irreversível; quem já resolveu lê
  de graça. A liberação é propriedade da execução — nunca, depois do
  encerramento (padrão), ou durante, para treino.

### Operação

- **A instância declara o que está rodando**, em `/hikari/versao`. Produção roda
  de imagem, não de checkout, e não havia como responder isso sem shell.
- Recusa por excesso de pedidos vira página em português, com limite que cabe
  uma equipe inteira atrás do mesmo IP.
- Quem esquece a senha lê o que fazer, em vez de esperar um e-mail que a
  instalação não envia.
- O competidor lê "Entendi" e "Acertos", não "Got it!" e "Solves".

### Análise

- O placar diz onde está o líder e quanto da prova já caiu.
- `diagnostico_pos_competicao.py` ranqueia desafio mal escrito por
  tentativas-até-acertar. A taxa de acerto não serve: coloca cinco dos seis
  defeitos abaixo da posição 93.

## 1.0.0 — RESEG 2026

A construção que rodou a competição nacional do setor de telecomunicações
brasileiro promovida pela ANATEL, em 26 de agosto de 2026: 13 equipes, 76
competidores, 125 desafios, quatro horas, sem falha de infraestrutura. Nenhum
código mudou durante a prova.

Marcada como `v1.0.0-reseg2026` para que o resultado seja reproduzível e
citável. As correções de flag feitas ao vivo foram de banco, não de código.
