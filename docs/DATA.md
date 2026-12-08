# Dados capturados pelo Hikari

O Hikari guarda os dados da competição atribuídos à pessoa e à equipe que os
geraram. A atribuição é necessária para revisão operacional, avaliação de
treinamento e análise posterior de pesquisa. Conjuntos de dados destinados a
publicação podem ser anonimizados após a exportação.

## Registros de atividade

`hikari_activity` é o registro de referência das ações observadas na
plataforma.

| Campo | Significado |
| --- | --- |
| `event_type` | Família do evento, como `user.login`, `challenge.attempt` ou `kibana.query`. |
| `actor_id` | Id da pessoa no CTFd quando o evento partiu de uma sessão autenticada. |
| `actor_role` | Papel geral no momento da captura. |
| `team_id` | Id da equipe no CTFd quando a pessoa pertence a uma equipe. |
| `target_kind` | Entidade afetada pelo evento, como desafio ou rota do Kibana. |
| `target_id` | Id numérico do alvo, quando disponível. |
| `occurred_at` | Momento registrado pelo servidor. |
| `payload` | Detalhes estruturados do evento. |
| `request_ip` | IP de origem observado pelo CTFd. |

O mesmo fluxo de atividade é publicado no tópico Kafka `hikari-activity` e
indexado no Elasticsearch para busca e painéis.

## Fatos das consultas ao Kibana

As requisições que passam por `/hikari/siem` são classificadas antes do
armazenamento. O payload pode conter:

- tipo da consulta: navegação, busca, bsearch, console, objeto salvo, abertura
  do Discover, de painel ou de visualização;
- índices tocados pela requisição;
- contagem de cláusulas booleanas `must`, `should`, `must_not` e `filter`;
- tamanho de resultado solicitado;
- campo de tempo, limite inferior e limite superior;
- trecho da consulta KQL ou query string, quando presente.

## Registros de feedback

`hikari_feedback_responses` guarda as respostas do questionário local com
pessoa, equipe, chave da competição, momento, IP da requisição, agente de
usuário e payload em JSON. O formulário cobre experiência prévia,
autoavaliação de competências, fluência em ferramentas, carga de trabalho,
usabilidade, aprendizado percebido, realismo e reflexões em texto livre.
Desde a 1.4.0, o campo `language` do payload guarda o idioma em que o
questionário foi respondido (`pt_BR` ou `en`); as respostas anteriores, sem
esse campo, foram todas em português.

## Pacote científico da edição

Ao fim de cada prova, o operador exporta o pacote científico da edição:

```bash
bash deploy/local/scripts/exportar_dados_da_edicao.sh <chave-da-execução> <pasta>
```

Na produção, o comando exato, com a stack da prova nomeada, está no cartão de
operação (`docs/CARTAO-DE-OPERACAO.md`, encerramento).

O pacote é o formato de entrega aos pesquisadores, igual em toda edição, para
que provas diferentes se comparem sem reescrever a leitura dos dados
(`ctfd/CTFd/plugins/hikari_plugin/hikari_dataset/`).

| Arquivo | Conteúdo |
| --- | --- |
| `edicao.json` | a prova: janela em UTC, modo, limite por equipe, regra das soluções comentadas (`aulas`), impressão do cenário, versão da plataforma, contagens |
| `desafios.jsonl` | o catálogo, com a chave estável de cada desafio na biblioteca |
| `equipes.jsonl`, `competidores.jsonl` | pseudônimos `E01`… e `C001`…, e o tamanho das equipes |
| `submissoes.jsonl`, `acertos.jsonl` | cada resposta enviada, como digitada, e cada acerto, com o primeiro da prova marcado |
| `dicas_compradas.jsonl`, `ondas.jsonl` | dicas pagas e ondas de evidência liberadas |
| `aulas_abertas.jsonl` | quem abriu a solução comentada de cada desafio, quando, e se já o tinha resolvido |
| `eventos.jsonl` | toda a atividade registrada, incluindo as consultas ao SIEM |
| `questionario.jsonl` | as respostas do questionário |
| `classificacao.jsonl` | o placar oficial ao fim da prova |
| `dicionario.md`, `LEIAME.md`, `manifesto.json` | o significado de cada campo, as regras de uso e o SHA-256 de cada arquivo |

Todo momento vem em UTC e também como `segundos_de_prova`, o tempo desde o
início, que alinha edições de horários e durações diferentes. O esquema é
versionado (`VERSAO_DO_ESQUEMA`); mudar o significado de um campo exige nova
versão. `tests/verify_dataset_export.sh` confere, a cada versão da plataforma,
que o pacote está completo, íntegro, sem identidade e igual em duas exportações.

Na regra `during` (treino), uma equipe pode abrir a solução e repassar a
resposta. O acerto que vem depois disso não é independente: cruze
`acertos.jsonl` com `aulas_abertas.jsonl` (mesmo `desafio_id`, abertura antes do
acerto) para separar acertos com ajuda dos acertos sem ajuda. O esquema 1.1.0
acrescentou essa tabela e o campo `aulas`; o que existia na 1.0.0 continua igual.

A exportação grava à parte `hikari-<chave>-correspondencia-PRIVADA.csv`, que
liga cada pseudônimo à conta. Ela fica com o operador e não vai para os
pesquisadores; é o que permite atender a um pedido do titular depois da
exportação.

### Termo de consentimento (esquema 1.2.0)

Com `HIKARI_RESEARCH_CONSENT=platform`, o padrão, cada competidor aceita o
termo de pesquisa (`/hikari/termo`) antes de competir: no cadastro, por uma
caixa obrigatória; quem entra pelo Google, ou tinha conta antes do termo,
passa pela página do termo antes de qualquer outra. O aceite fica em
`hikari_research_consents` (conta, versão do termo, momento). O pacote só leva
quem aceitou a versão em vigor; `edicao.json` registra `consentimento`,
`versao_do_termo` e `sem_aceite`, o número de competidores deixados de fora. A
classificação pula as contas de fora e mantém a posição do placar.

Com `HIKARI_RESEARCH_CONSENT=external`, a organização colheu o termo fora da
plataforma e responde por ele; a plataforma não pergunta e não filtra.

Mudar o sentido do texto do termo (`hikari-termo-texto.html`) exige subir
`VERSAO_DO_TERMO` em `hikari_consentimento/servico.py`: todos aceitam de novo.

## Painel de análise científica

A superfície de pesquisa resume os registros de atividade e permite filtrar
por tipo de evento, id da pessoa e id da equipe. A exportação em JSONL aplica
os mesmos filtros, então o painel pode ser usado para inspecionar um
subconjunto antes de exportá-lo para notebooks ou análise externa.

## Dados da competição

O CTFd armazena pessoas, equipes, desafios, flags, submissões e solves. Os
registros de desafio do Hikari acrescentam o estado de ativação e os metadados
do arquivo de log usados na injeção progressiva no Elasticsearch.
