# Hikari

> **Retrato público da versão v1.6.1.** Contém o programa inteiro, executável
> e verificável com `make acceptance`. Ficam fora os dados das edições, o
> conteúdo de desafios escrito por colaboradores e as ferramentas que só curam
> essas edições. Todos os direitos reservados. Ensino e pesquisa sem fins
> lucrativos: uso gratuito para quem registrar o uso (aba Issues, "Registro de
> uso não comercial"), citar o software e o artigo (`CITATION.cff`) e manter o
> crédito visível. Uso comercial: só com contrato de licença paga (`LICENSE`).

Hikari é uma plataforma de treinamento para equipes de defesa. Os competidores
investigam fluxos de eventos no Kibana e submetem indicadores de comprometimento
como flags em uma interface baseada em CTFd. À medida que os desafios são
resolvidos, os arquivos de log dependentes entram no Elasticsearch através do
Kafka. Equipes mais rápidas investigam um conjunto de dados menor; equipes
posteriores analisam um volume maior de eventos. Cada ação observada nas duas
superfícies é registrada com atribuição, de modo que cada competição produz
dados para revisão de treinamento e análise de pesquisa.

## O que acompanha este artefato

- **Plataforma CTFd** com o plugin Hikari, um tipo de desafio Hikari e um tema
  Hikari que define a identidade visual.
- **Superfície SIEM** em `/hikari/siem`, apoiada por agregações do
  Elasticsearch e ligada ao Kibana Discover por um proxy autenticado pelo CTFd.
  As requisições dos competidores permanecem atribuíveis a pessoa e equipe.
- **Placar ao vivo** em `/hikari/live`, com classificação das equipes,
  contribuição individual, solves recentes e um feed de dados por polling para
  exibição em projetor durante o evento.
- **Registro de atividade** para login, cadastro, operações de equipe,
  visualização e submissão de desafios, além de aberturas e consultas no
  Kibana; cada linha carrega ator, equipe, alvo e fatos forenses estruturados
  sobre a requisição.
- **Questionário de feedback local** armazenado no MariaDB, substituindo o
  formulário externo usado em competições anteriores.
- **Painel de análise científica** com agregações, filtros por evento, ator e
  equipe, cobertura de feedback por competição, resumo consolidado e exportação
  em JSONL.
- **Controle de execução** para criar uma competição cronometrada, escolher
  pontuação por equipe ou individual antes do início, estender o cronograma em
  andamento, pausar, retomar e encerrar.
- **Importação da biblioteca de desafios**, que valida um manifesto ZIP
  versionado antes de criar desafios Hikari reutilizáveis, flags, pré-requisitos
  e arquivos de log.
- **Stack local** em um único `docker-compose` (CTFd, MariaDB, Redis, Kafka,
  Elasticsearch, Kibana, Logstash, SMTP de teste).

## Em produção: RESEG 2026

O Hikari operou a RESEG 2026, competição nacional do setor de telecomunicações
brasileiro promovida pela ANATEL, em 26 de agosto de 2026, numa janela única de
quatro horas.

| | |
| --- | --- |
| Equipes | 13 |
| Competidores | 76 |
| Desafios | 125 |
| Submissões | 3.931 |
| Acertos | 718 |
| Consultas ao SIEM registradas | 54.698 |
| Eventos de atividade | 65.506 |
| Falhas de infraestrutura | nenhuma |

Os 125 desafios foram resolvidos ao menos uma vez, e quatro equipes chegaram ao
teto de pontuação. A instância suportou 100, 200 e 400 requisições concorrentes
sem falha, com memória estável a 20 req/s.

### O que a prova revelou, e o que foi corrigido

A competição expôs uma classe de defeito que a verificação anterior não pegava,
e as duas conferências que hoje existem nasceram dela.

**Gabarito que discorda da flag.** Seis desafios tinham resposta cadastrada
diferente da que o enunciado produz. Três foram reportados pelas equipes durante
a prova e corrigidos ao vivo, de forma aditiva; os outros três só apareceram na
análise posterior. `verificar_solubilidade.py` passou a **reprovar** quando o
gabarito declarado não produz a flag cadastrada — antes ele apenas rebaixava o
caso para uma família mais fraca de conferência, e era esse o furo.

**Resposta que muda com a onda.** Uma pergunta agregada — "o mais frequente", "o
primeiro registro" — é feita sobre um acervo que cresce durante a prova. Nove
desafios mudavam de resposta quando uma onda caía, e isso recusou **38
submissões corretas de 8 equipes**. Sete dos nove ninguém tinha notado.
`estabilidade_temporal.py` resolve cada gabarito duas vezes, no cenário base e no
acervo inteiro, e reprova quando discordam. A regra é: **um desafio não pode
mudar de resposta depois de abrir.**

junto com a de cadência, que garante que nenhum desafio abre antes da evidência
que o resolve.

### Análise dos dados

Os dados da execução sustentaram um resultado de medição: **tentativas-até-
acertar denuncia desafio mal escrito**, onde a taxa de acerto não denuncia.
`deploy/local/curadoria/diagnostico_pos_competicao.py` produz o ranqueamento.
O método, sua validação e seus limites estão descritos em `docs/OPERATIONS.md`,
seção 7g.

## Estrutura do repositório

    ctfd/                     Fork do CTFd com o plugin, o tipo de desafio e o tema Hikari
    deploy/local/             Stack docker-compose, scripts de operação e verificações
    deploy/production/        Servidor público: domínio, TLS, backup, cadastro
    deploy/treino/            Instância de treino ao lado da produção, com solução comentada
    cenarios/                 Pacotes de desafios das edições
    docs/                     Documentação

## Início rápido

A stack local é o caminho suportado para desenvolvimento e revisão do artefato.

    cd deploy/local
    bash bootstrap.sh

O `bootstrap.sh` verifica o sistema operacional, os recursos da máquina (memória,
disco e porta), a presença do Docker, prepara o arquivo `.env`, executa a suíte
de verificação, sobe a stack e configura a própria instância: assistente inicial
do CTFd, conta técnica, identidade visual, data view e painel do SIEM.

Para quem já tem o ambiente preparado, o `Makefile` expõe os mesmos passos:

    make review      # verificação isolada e stack de operação
    make up          # apenas sobe a stack de operação
    make acceptance  # apenas a verificação isolada

A verificação roda em um projeto Compose descartável, para que a competição
instalada não receba entidades sintéticas de teste. Ela cobre higiene do
artefato, saúde da stack, configuração do CTFd, aplicação e renderização da
identidade visual, carregamento do plugin, fluxo de dados do Kafka ao
Elasticsearch, data view padrão do SIEM, registro de atividade no banco e no
Elasticsearch, acesso do competidor ao SIEM com atribuição de consultas,
classificação forense no proxy do Kibana, captura e exportação do feedback
local, fluxos de competidor em equipe de uma pessoa e em equipe com vários
integrantes, criação de desafio pelo administrador e submissão pelo jogador,
ativação progressiva de logs após o solve, placar ao vivo e painel de análise
científica com cobertura de feedback e exportação em JSONL. Também verifica que
um administrador consegue criar, iniciar e estender uma execução cronometrada.

## Interfaces

As capturas abaixo foram produzidas por uma instalação descartável, sem dados de
competidores, desafios ou flags de uma execução real.

| Entrada | Orientação ao competidor |
| --- | --- |
| ![Tela de entrada](docs/images/login.png) | ![Guia do competidor](docs/images/competitor-guide.png) |

## Mapa da documentação

| Documento | Público | Objetivo |
| --- | --- | --- |
| `docs/PRODUCT.md` | Todos | O que a plataforma é, o que não é, e a regra de nomes |
| `docs/INSTALL.md` | Operador | Pré-requisitos, primeiro início e solução de problemas |
| `docs/OPERATIONS.md` | Operador do evento | Controle de execução, checkpoint e recuperação |
| `docs/CHALLENGE_LIBRARY.md` | Autor de desafios ou operador | Formato do pacote portátil e importação validada |
| `docs/AUTH.md` | Operador | Opções de autenticação e integração MajorLeagueCyber |
| `docs/PRIVACY.md` | Operador ou encarregado de dados | Checklist de tratamento de dados e direitos dos participantes |
| `docs/USERSTORIES.md` | Operador ou revisor | Histórias de usuário e matriz de rastreabilidade |
| `docs/ARCHITECTURE.md` | Revisor | Topologia de execução, fluxo da competição e limites de isolamento |
| `docs/COMPONENTS.md` | Operador | Versões de infraestrutura testadas e regra de atualização |
| `docs/PLUGIN.md` | Revisor ou contribuidor | Pacotes, módulos e rotas do plugin Hikari |
| `docs/DATA.md` | Pesquisador | Atividade capturada, fatos do Kibana e esquema do feedback |
| `docs/ARTIFACT.md` | Revisor | Evidências de execução e escopo operacional |

A documentação está em português. As telas falam português e inglês, e cada
pessoa escolhe o idioma no menu; as regras estão em `docs/I18N.md`.

## Compatibilidade

Backups `.data` de competições anteriores podem ser importados com
`deploy/local/scripts/import_backup.sh`. O importador cria um snapshot do banco
atual, extrai o backup em um MariaDB auxiliar, restaura o SQL portátil na stack
atual, substitui os arquivos enviados, limpa o cache de execução e reinicia o
CTFd para que as tabelas do plugin sejam criadas.

Para validar um backup sem tocar na stack local ativa:

    cd deploy/local
    bash tests/verify_backup_import.sh /caminho/para/data_backup.zip

A verificação roda em um projeto Compose isolado e confere usuários, equipes,
desafios, solves, registro do tipo de desafio Hikari, uploads, logs de desafios
ativos reconstruídos no Elasticsearch e o acesso ao plugin após a importação.

## Contas administrativas

O `scripts/ensure_admin.sh` cria ou atualiza uma conta técnica de administrador,
oculta no placar:

| Conta | E-mail | Uso |
| --- | --- | --- |
| `admin` | `admin@hikari.local` | Automação e verificação |

Primeiro acesso local:

```text
Usuário: admin
Senha: hikari_comp@2026
```

Esse acesso existe apenas para preparar e verificar uma instalação local. Em
servidores compartilhados ou expostos em rede, defina uma senha própria antes
de iniciar a operação, conforme `SECURITY.md`.

Para definir a senha da conta técnica antes do primeiro acesso:

    ADMIN_PASSWORD='...' bash scripts/ensure_admin.sh

Para criar uma segunda conta administrativa, informe os três campos de forma
explícita:

    OWNER_NAME='operador' OWNER_EMAIL='operador@organizacao.example' \
      OWNER_PASSWORD='...' bash scripts/ensure_admin.sh

## Licença

Copyright (c) 2025-2026 Sidnei Barbieri. Todos os direitos reservados.

É vedado todo uso comercial sem negociação prévia e contrato escrito de licença
paga com o autor. Ensino, pesquisa e avaliação técnica sem fins lucrativos são
licenciados de graça a quem registrar o uso (formulário "Registro de uso não
comercial" na aba Issues do repositório público, ou mensagem ao autor), citar
o software e o artigo indicados em `CITATION.cff` e manter visível o crédito de
autoria. Os termos completos estão em `LICENSE`.

Registro de programa de computador no INPI: processo BR 51 2026 012310-0.
O número aparece no rodapé de toda página da plataforma, em `GET /hikari/versao`
e no cabeçalho de cada arquivo-fonte.

DOI de todas as versões no Zenodo: [10.5281/zenodo.25018879](https://doi.org/10.5281/zenodo.25018879).

O Hikari estende o [CTFd](https://github.com/CTFd/CTFd), licenciado sob Apache
2.0, cuja licença segue em `ctfd/LICENSE`; `NOTICE` separa o que é obra própria
do que vem do CTFd.

Licenciamento: sidneibarbieri@gmail.com — https://sidneibarbieri.github.io/hikari/
