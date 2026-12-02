# O que esta plataforma é

Uma plataforma para criar, executar, instrumentar e avaliar competições de caça
a ameaças sobre telemetria realista de segurança.

A obra chama-se Hikari, nome declarado em `hikari_version` e exibido nas telas.

## O que ela não é

- Não é um SIEM. Usa um, como ferramenta de investigação do competidor.
- Não é um SOC, nem um cyber range genérico.
- Não é uma pele sobre o CTFd. O CTFd guarda contas, equipes e submissões; o
  que a plataforma acrescenta é o que o CTFd não sabe fazer.
- Não é uma aplicação de inteligência artificial, e não precisa de uma para
  justificar sua existência.

## O que é dela

Estas capacidades são da plataforma, e não dos componentes que a executam:

| Capacidade | O que resolve |
|---|---|
| Evidência progressiva | A telemetria de cada fase entra no índice quando a equipe cumpre o portão da fase anterior, uma única vez, com reserva atômica antes da publicação. |
| Cenário como unidade | Desafios, gabaritos, dicas, fases e evidência viajam num pacote que se importa, se confere e se reconstrói fora da instalação. |
| Portão de curadoria | Reprova, antes da prova, o desafio cujo gabarito não produz a resposta, a resposta aceita por dois desafios, a evidência duplicada, a fase inalcançável e a resposta que muda quando a evidência cresce. |
| Execução cronometrada | Agendamento, pausa, retomada, extensão e encerramento como transições validadas, e não como edição de configuração. |
| Atribuição forense | Cada consulta ao SIEM é registrada por pessoa e por equipe, e classificada. |
| Medição | Registro de atividade versionado, exportável e separado da operação, para análise científica. |
| Superfícies de evento | Placar ao vivo e pódio feitos para projeção, que anunciam apenas o que o estado da prova sustenta. |

CTFd, Elasticsearch, Kibana, Logstash e Kafka são integrações. Se um deles for
substituído, essas capacidades continuam sendo o produto.

## Nomes

O nome de um diretório, arquivo, menu ou função descreve o que ele faz. Um menu
chamado "Plugin Hikari" não diz o que se encontra nele; "Execuções" diz.

A marca não é abstração do domínio. Um nome como `HikariManager` amarra a lógica
a uma vitrine que pode mudar. O domínio fala de competição, cenário, fase,
evidência, desafio, submissão, classificação e pódio.

Os diretórios de código ainda carregam o prefixo `hikari`, e o banco usa
tabelas `hikari_*`. Renomeá-los exige migração de banco e troca de identificador
do tipo de desafio, e fica para depois da Ciber Week, como está em
`docs/ROADMAP.md`. Até lá, nenhum nome novo usa a marca.

Aprendizados de cada competição — o que o RESEG ensinou, o que a Ciber Week vai
ensinar — moram na documentação, não na estrutura do código. O código se
organiza pelo que faz; a documentação guarda o porquê.
