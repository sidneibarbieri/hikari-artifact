# Registro de mudanças

O Hikari é numerado por linhagem de execução, não por sprint. Uma versão nova
sai quando o portão de conferência passa inteiro e alguma coisa mudou para quem
opera ou compete.

## 1.3.1 — versão depositada no INPI

Versão depositada para registro no INPI, depois de uma prova inteira jogada no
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
