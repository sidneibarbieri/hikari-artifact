# Operações em competição

Runbook para o técnico responsável durante uma competição Hikari. Cobre
os incidentes mais prováveis e dá o comando exato para resolver cada um.
Mantenha esta página aberta em outra aba durante o evento.

> **Princípio:** os comandos de diagnóstico e reinício são seguros de repetir.
> Os comandos marcados como destrutivos substituem ou removem dados. Se tiver
> dúvida, prefira reiniciar o serviço a editar configuração no meio do evento.

---

## 0. Checagem de saúde em 10 segundos

```bash
cd <pasta-do-hikari>/deploy/local
docker-compose ps
```

Use `docker compose` in place of `docker-compose` on hosts that provide only
the Compose plugin.

Todos os serviços devem aparecer com `Status: Up` e `(healthy)`. Se algum
estiver `restarting` ou `unhealthy`, vá direto para a seção 1.

Verificação por URL (esperado: HTTP 200 ou 302):

```bash
curl -sLo /dev/null -w "CTFd:    %{http_code}\n"   http://localhost:8000
curl -sLo /dev/null -w "SIEM:    %{http_code}\n"   http://localhost:8000/hikari/siem
curl -sLo /dev/null -w "ES:      %{http_code}\n"   http://localhost:9200
```

**Confira a cadeia de ingestão pelo nome, não pela aparência.** Um serviço que
caiu aparece como `restarting`; um serviço que nunca subiu simplesmente não
aparece na lista, e some do seu campo de visão. O `logstash` é o elo entre o
Kafka e o Elasticsearch: sem ele, as submissões continuam pontuando
normalmente, mas o SIEM para de receber dados novos **sem sinal nenhum**.

```bash
for servico in ctfd db cache kafka logstash elasticsearch kibana; do
    estado=$(docker-compose ps --format '{{.Service}} {{.Status}}' | grep "^$servico " || echo "$servico AUSENTE")
    echo "$estado"
done
```

Se algum aparecer como `AUSENTE`, suba-o com `docker-compose up -d <serviço>`.

---

## 1. Um serviço caiu ou não responde

```bash
docker-compose ps                       # qual serviço está down?
docker-compose logs --tail=80 ctfd      # ou: kibana, elasticsearch, db, kafka
docker-compose restart ctfd             # reinicia só o serviço afetado
```

Se reiniciar não resolveu em 60 segundos:

```bash
docker-compose down                     # para o stack inteiro
docker-compose up -d                    # sobe de novo (NÃO usa --build aqui)
```

Não use `--build` durante o evento — isso reconstrói imagens e adiciona
~3 minutos de downtime sem ganho.

---

## 2. Disco enchendo

Sintoma: logs de ES viram `disk watermark exceeded`, Kibana fica em
branco, dashboard pára de atualizar.

```bash
df -h /                                 # confirma uso
docker system df                        # quanto é Docker?
docker system prune -f                  # remove imagens dangling, sem afetar containers ativos
docker volume ls                        # se algum volume cresceu demais
```

Limpeza profunda (cuidado: apaga imagens não usadas — pode forçar
rebuild depois):

```bash
docker image prune -a -f
```

Para liberar espaço em índices Elasticsearch antigos (se ILM não estiver
configurado):

Remoção de índices de uma competição anterior (destrutivo: elimina os dados
correspondentes do Elasticsearch):

```bash
docker-compose exec elasticsearch \
    curl -s -X DELETE "http://localhost:9200/competition1-2024*"
```

---

## 3. Competidor reporta "página em branco" ou erro 500

1. **Confirme se é local dele**: peça um screenshot ou peça para abrir
   numa aba anônima. Cache antigo é a causa mais comum.
2. **Olhe os logs do CTFd**:
   ```bash
   docker-compose logs --tail=120 ctfd | grep -iE 'error|exception'
   ```
3. **Reinicie só o CTFd** (não afeta dados):
   ```bash
   docker-compose restart ctfd
   ```
4. **Se persistir para vários**: reinicie cache também:
   ```bash
   docker-compose restart cache ctfd
   ```

---

## 4. Senha admin esquecida

Resetar para o padrão local sem perder nenhum dado:

```bash
cd deploy/local
bash scripts/ensure_admin.sh
```

Para usar uma senha customizada (recomendado em produção):

```bash
ADMIN_PASSWORD='SuaSenhaForte!' bash scripts/ensure_admin.sh
```

O script cria o admin se não existir e atualiza a senha se já existir.
Idempotente — pode rodar várias vezes.

### Conta administrativa da pessoa responsável

Crie a conta **antes do primeiro acesso dela**, informando os três valores:

```bash
OWNER_NAME='responsavel' OWNER_EMAIL='responsavel@organizacao.example' \
  OWNER_PASSWORD='SenhaForte!' bash scripts/ensure_admin.sh
```

Isso importa quando a organização usa o acesso pelo Google. O login por Google
procura a conta **pelo endereço de e-mail**: se já existe uma conta com aquele
e-mail, a sessão assume essa conta, com o perfil que ela tiver. Se não existe,
o Hikari cria uma conta nova **como competidor**, sem acesso à administração —
e a pessoa responsável entra sem o menu administrativo.

Se isso já aconteceu, rode o comando acima com o mesmo e-mail: ele encontra a
conta existente e a promove a administrador, preservando o histórico.

---

## 5. Kibana sem dados / dashboard em branco

1. **Confirme se o Elasticsearch está saudável**:
   ```bash
   curl -s http://localhost:9200/_cluster/health | python3 -m json.tool
   ```
   `status` deve ser `green` ou `yellow` (yellow é normal em
   single-node, indica apenas que réplicas não puderam ser alocadas).
2. **Confirme que o índice de competição existe**:
   ```bash
   curl -s http://localhost:9200/_cat/indices?v | grep competition
   ```
3. **Se o índice existir mas o dashboard estiver em branco**, recrie os
   saved objects:
   ```bash
   bash scripts/import_siem_dashboards.sh
   ```
4. **Se o índice não existir**, importe o backup novamente:
   ```bash
   bash scripts/import_backup.sh /caminho/para/data_backup.zip --yes
   ```

---

## 5b. Ondas de eventos: o que está no índice e quando

Todos os competidores consultam o mesmo índice `competition1`. Ele **não**
começa com todos os eventos: começa com a base permanente mais a onda inicial,
e cresce durante a competição.

**Como funciona.** Cada onda é um arquivo JSON preso a um desafio-portão. A
onda inicial é liberada quando a execução começa. As demais ficam retidas até
que alguma equipe resolva o desafio que as habilita; nesse instante o arquivo é
publicado no Kafka, o Logstash consome e os eventos passam a ser consultáveis
em cerca de dez segundos.

**A onda cai uma vez só, para todo mundo.** A liberação é reservada por uma
atualização condicional no banco: se duas equipes acertam o portão no mesmo
segundo, apenas uma publica. Quem chega depois encontra os eventos já
indexados, sem nova injeção — reinjetar duplicaria as contagens e tornaria
errada toda resposta baseada em volume.

**O incentivo.** Quem resolve um portão cedo investiga um índice menor do que
quem chega depois dele. É a razão de existir da progressão.

A cadeia do RESEG 2026:

| onda | desafio-portão | abre com | eventos |
|------|----------------|----------|---------|
| base | — | sempre presente | 103.764 |
| 1 | Exportações na Madrugada | início da execução | 99.999 |
| 2 | O Alvo do Volumétrico | onda 1 resolvida | 50.000 |
| 3 | O Fantasma do NAC | onda 2 resolvida | 100.197 |
| 4 | Disfarce Clássico | onda 3 resolvida | 25.000 |

Total ao final: 378.960 documentos.

**Conferir o estado das ondas:**

```bash
docker exec hikari-db-1 mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" ctfd -N -B -e \
  "SELECT c.id, c.name, h.logs_activated FROM hikari_challenges h
     JOIN challenges c ON c.id = h.id WHERE h.log_filename IS NOT NULL;"
```

Na largada, apenas o desafio da onda inicial deve aparecer com `1`.

**Se uma onda não cair.** O erro sobe para o log do CTFd e a reserva é
desfeita, de modo que o próximo acerto tenta de novo. Confira
`docker logs hikari-ctfd-1 | grep hikari.waves` e a fila do Kafka (seção 6).
Uma onda que falhou não fica pela metade: a fila local do produtor é
descartada antes de o erro subir.

## 6. Submissões "presas" — competidor enviou flag mas não pontuou

```bash
# Verifique a fila de Kafka
docker-compose exec kafka \
    /opt/kafka/bin/kafka-consumer-groups.sh \
    --bootstrap-server kafka:9092 --list

# Veja se logstash está consumindo
docker-compose logs --tail=80 logstash | grep -iE 'error|warn'
```

Se logstash estiver com erro, reinicie a cadeia de ingestão:

```bash
docker-compose restart logstash
```

Submissões são persistidas no MariaDB **antes** do Kafka — o competidor
não perde a pontuação mesmo se logstash falhar. O efeito é apenas
atraso na propagação para o SIEM.

---

## 7. Backup durante o evento

Faça backup periodicamente (15-30 min) durante competições longas. Não
interrompe o serviço:

```bash
# Produção (checkpoint transacional do banco, uploads e snapshot dos índices)
bash deploy/production/backup.sh

# Local (manual, exporta DB)
docker-compose exec -T db \
    mariadb-dump -uctfd -pctfd --single-transaction ctfd \
    > /tmp/hikari-backup-$(date +%H%M).sql
```

Restaurar um checkpoint de produção (destrutivo):

```bash
bash deploy/production/restore.sh /opt/hikari/backups/hikari-YYYYMMDDTHHMMSSZ.zip --yes
```

### Execuções independentes

O controle em `/admin/hikari/competitions` agenda uma execução dentro da
instalação atual. Ele não separa as tabelas globais de usuários, equipes,
desafios e pontuação do CTFd. Para iniciar uma competição sem relação com uma
edição que será retomada depois, mantenha as execuções em projetos Compose
distintos:

```bash
cd deploy/local
COMPOSE_PROJECT_NAME=hikari-edicao-b \
CTFD_PORT=8100 MAIL_UI_PORT=1180 MAIL_SMTP_PORT=1125 \
docker-compose up -d --build
```

Use portas livres para cada projeto. Cada nome de projeto cria volumes e rede
próprios. Para retomar uma edição pausada, suba o projeto original e restaure
o checkpoint correspondente; a restauração substitui os dados daquela
instalação.

### Controle de uma execução

Em `/admin/hikari/competitions`, crie uma execução, selecione a modalidade e
defina a duração. Agende o início no fuso definido por `HIKARI_TIME_ZONE`
(`America/Sao_Paulo` por padrão). Durante a janela de cadastro, pessoas podem
criar contas e equipes; desafios, submissões e acesso ao SIEM permanecem
bloqueados até o início agendado.

Uma execução em andamento aceita extensões de 5 a 480 minutos, em múltiplos de
cinco. Ao pausar, o tempo restante fica registrado; ao retomar, esse saldo
volta a contar. Ao encerrar, gere um checkpoint e exporte as atividades e os
feedbacks antes de reutilizar a instalação.

No modo por equipes, uma equipe com apenas uma pessoa é válida. Novos membros
localizam a equipe em `/hikari/teams/join` e enviam uma solicitação; somente o
capitão a aprova. Não compartilhe senhas de equipe.

---

## 7b. Restaurar um checkpoint durante o evento

O checkpoint leva o banco, as evidências carregadas, os índices do
Elasticsearch **e os objetos salvos do Kibana** — o painel do SIEM volta junto
com os dados.

```bash
sudo bash deploy/production/restore.sh /home/ubuntu/hikari/backups/<arquivo>.zip --yes
```

O script para o CTFd, substitui os dados, reimporta o painel e sobe o CTFd de
volta. **Isto apaga o que houver de mais recente que o checkpoint** — solves,
equipes e cadastros feitos depois dele.

**Ensaio completo em 15/09/2026, sobre o cenário da Ciber Week.** Checkpoint
`hikari-20260915T011014Z.zip` (154 MB) restaurado no projeto descartável
`hikari-ensaio`, no próprio servidor, com volumes próprios:

```bash
sudo env COMPOSE_PROJECT_NAME=hikari-ensaio CTFD_PORT=8100 MAIL_UI_PORT=1180 MAIL_SMTP_PORT=1125 \
  bash deploy/production/restore.sh /home/ubuntu/hikari/backups/<arquivo>.zip --yes
```

Checksums de desafios, respostas, dicas, etiquetas, lições, arquivos, contas,
execuções e configuração iguais aos da produção; hash dos 46 arquivos de
evidência igual; índices e 20 visualizações do painel iguais. Iniciada a
execução no ensaio, a largada carregou os 97.968 eventos e os 62 desafios de
largada resolveram. O projeto foi removido com `docker compose -p hikari-ensaio
down -v`.

**O ensaio revelou dois defeitos, corrigidos no mesmo dia.** O arquivo
`.compose.env` fixa `COMPOSE_PROJECT_NAME=hikari` e `CTFD_PORT=8000`, e os
scripts o liam depois do pedido do operador: a primeira tentativa, apontada
para o ensaio, restaurou sobre a produção. O checkpoint era da própria produção,
um minuto antes e sem atividade no intervalo, e a integridade foi conferida
depois — mas no dia da prova isso apagaria o que houvesse depois do checkpoint.
Hoje o que o operador define vence o arquivo, e o script diz em que projeto vai
restaurar. O segundo: a reimportação do painel mandava o arquivo sem nome e o
Kibana recusava; vai com nome `.ndjson`.

**Histórico.** Em 23/08/2026 um checkpoint do RESEG
foi restaurado em índices renomeados, sem tocar na competição: 2 shards sem
falhas, 203.763 e 5.414 documentos conferidos, painel com 1 dashboard e 20
visualizações. Aquilo verificou os índices, não o banco, e foi feito antes do
mapeamento atual e da biblioteca da Ciber Week. Para repetir a parte dos índices sem
risco, restaure com `rename_pattern` e apague os índices de teste ao final.

**Depois de restaurar**, confira nesta ordem:
1. `hikari.seg.br` responde 200
2. O SIEM abre e mostra eventos
3. `/hikari/live` mostra o placar com a janela correta
4. As ondas retidas continuam retidas, se a competição ainda não avançou

## 7c. Estender ou encurtar a competição em andamento

Em **Execuções**, no painel administrativo. O ajuste aceita de -480 a +480
minutos, em múltiplos de cinco, e nunca deixa menos de cinco minutos de prova.
Para terminar imediatamente, use **Encerrar** em vez de encurtar.

A janela global do CTFd acompanha o ajuste automaticamente; não é preciso mexer
em configuração. **Só funciona com a execução em andamento.** Antes do início,
o caso é outro: veja a seção 7d.

## 7d. Atrasar ou antecipar o início, antes de começar

A cerimônia de abertura se estende, a sala enche mais cedo, o ônibus atrasa. Em
**Execuções**, uma execução **agendada** mostra o controle **Mover o início**:

| Quero | Faço |
| --- | --- |
| Começar 30 minutos mais tarde | Mover o início, `30` |
| Começar 20 minutos mais cedo | Mover o início, `-20` |
| Começar agora, sem esperar | Botão **Iniciar** |
| Mudar quanto tempo dura | Campo **Duração**, que mantém o início |
| Desistir do horário e escolher outro | **Cancelar**, e agendar de novo |

Aceita de -480 a +480 minutos, em múltiplos de cinco. **A duração viaja junto
com o início**: mover o começo em +30 move o término em +30, e as quatro horas
continuam quatro horas. A janela do CTFd acompanha, então o competidor vê o
horário novo na página inicial assim que recarrega.

Um início movido para o passado é recusado — para começar naquele instante, o
comando é **Iniciar**. Nada disso mexe em cadastros, equipes ou eventos já
injetados no SIEM.

## 7e. Competidor esqueceu a senha

Esta instalação **não envia e-mails**, então não existe link de redefinição. A
tela de recuperação diz isso e manda procurar a organização. A redefinição é
feita por vocês, no painel:

1. **Usuários** no painel administrativo, procure pelo nome de usuário.
2. Abra a conta, **Edit**, preencha a nova senha e salve.
3. Passe a senha à pessoa por um canal direto, nunca no chat da competição.

A conta, a equipe e os pontos já conquistados não são afetados. Peça o **nome de
usuário**, não o e-mail: é o nome que identifica a conta na busca.

## 7f. Como as ondas caem, e quanto demoram

A onda de um desafio é injetada quando **alguém cumpre os pré-requisitos dele**,
não quando resolve o próprio desafio. A corrente do RESEG 2026 é linear:

| alguém resolve | cai a onda de | eventos |
| --- | --- | --- |
| (largada) | Exportações na Madrugada | 99.999 |
| Exportações na Madrugada | O Alvo do Volumétrico | 50.000 |
| O Alvo do Volumétrico | O Fantasma do NAC | 100.197 |
| O Fantasma do NAC | Disfarce Clássico | 25.000 |

Por isso a resposta de cada portal **não** está no índice antes da hora: ela vem
na onda que chega junto com ele. Não é defeito, é o desenho.

**Tempo medido em produção:** 10.000 eventos ficam pesquisáveis em 5 segundos.
A maior onda leva cerca de **50 segundos** para entrar por inteiro. Se um
competidor reclamar que o desafio recém-aberto "não tem dados", peça que repita
a busca em um minuto antes de escalar.

Se uma onda falhar na publicação, a reserva é desfeita e o erro sobe: o próximo
acerto do mesmo portão tenta de novo. O Kafka retém sete dias, então uma queda
do Logstash atrasa a onda mas não a perde.

## 7g. O que o RESEG 2026 ensinou sobre o desenho da prova

**A prova saturou.** Quatro equipes das treze resolveram os 125 desafios: VIVO,
Claro, Unifique e TIM Brasil. O pódio foi decidido pelo custo das dicas, não
pelo alcance — VIVO gastou 40 pontos, Claro 60, Unifique 120, TIM 220. O
critério funcionou, mas um instrumento em que quatro equipes atingem o teto
mede pouco acima dele.

**Tamanho de equipe determinou velocidade, não posição.** VIVO tinha 16
integrantes e fechou em 1h43; Unifique tinha 6 e fechou em 2h55. Como as duas
chegaram ao teto, o tamanho não decidiu o pódio — decidiria numa prova sem
teto. `team_size` continua sem limite; se for definir um, considere que uma
equipe de seis resolveu tudo em três horas.

**Dezoito desafios foram resolvidos na primeira tentativa por todas as
equipes.** São candidatos a subir de faixa ou sair da coleção. A ferramenta
`deploy/local/curadoria/diagnostico_pos_competicao.py` os lista.

**Duzentos e trezentos pontos custam o mesmo:** mediana de 2,5 e 2,4 tentativas.
As duas faixas superiores não se distinguem por esforço.

**Tentativas-até-acertar denuncia desafio mal escrito.** Agregando por equipe,
que é a unidade que a prova pontua, a mediana é de **1,0 tentativa** — a equipe
mediana acerta de primeira. Ranqueados por custo mediano, os seis desafios
defeituosos ocupam as posições 1, 2, 3, 4, 6 e 7 entre 125. A posição 5 é de um
desafio **sadio e legitimamente difícil** (`O Gêmeo Maligno`): custo alto também
pode significar discriminação difícil, não defeito, então a saída é fila de
triagem para revisão humana, não veredito.

A taxa de acerto **não serve** para isso: coloca cinco dos seis defeitos abaixo
da posição 93. Desafio mal especificado não é desafio insolúvel — a equipe acaba
achando a string que o sistema quer. O defeito consome esforço sem derrubar a
taxa de acerto.

Cuidado com a unidade de agregação: por conta, em vez de por equipe, a precisão
aparenta ser perfeita. É artefato — vários integrantes de uma equipe submetendo
ao mesmo desafio não são observações independentes.

**A resposta recusada por mais equipes aponta onde olhar.** Nos seis defeituosos,
ela contém o conserto adotado, ou outra grafia do gabarito, em quatro; em um
revela o conjunto que o enunciado não dizia; em um não ajuda. Empates são comuns:
oito equipes enviaram `3c:5a:b4:53:69:e5` e outras oito `3c:5a:b4:95:a1:de`,
enquanto o gabarito da prova era um terceiro endereço. Como detector é fraca;
como pista para o conserto, útil, mas não decisiva.

Rode o diagnóstico depois de toda edição, antes de reaproveitar a biblioteca.

**Medir o comportamento não substitui verificar o gabarito.** Depois da prova,
a trava `estabilidade_temporal.py` encontrou **nove** desafios cuja resposta muda
conforme o período considerado — só o narrado ou toda a retenção — e **sete deles
ninguém tinha notado**, nem os competidores nem a métrica de tentativas. No RESEG
toda a evidência entrou na largada, então o defeito é de enunciado, não de ordem
das ondas. Houve 38 recusas iguais à resposta do período narrado, mas 33 delas num
desafio cujo gabarito não era nenhuma das duas; atribuíveis à ambiguidade, 5.
A métrica acha o defeito que *incomodou alguém*; a varredura acha o que *poderia*
incomodar. Os dois métodos cobrem falhas diferentes, e a prova precisa dos dois.

A regra que ficou: **um desafio não pode mudar de resposta depois de abrir.**
Ou a pergunta declara o período (chave `faixa` do gabarito), ou o desafio só
abre depois da onda que fixa a resposta. `verify_solvability.sh` reprova quem
violar.

## 7h. Licença, titularidade e acesso ao código

**O repositório é privado.** O servidor lê por chave de implantação
**somente leitura**, em `/etc/hikari/deploy_key`, apontada por
`core.sshCommand` do repositório em `/home/ubuntu/hikari`. Privilégio mínimo de
propósito: se a máquina for comprometida, ninguém escreve no repositório. A
recusa de escrita foi verificada, não suposta.

Para trocar a chave: gere um par novo, registre a pública em
Settings → Deploy keys do repositório **sem** marcar acesso de escrita, aponte
`core.sshCommand` para a nova, e só então remova a antiga.

**A instância declara sob que autorização roda**, em `/hikari/versao`. Configure
por ambiente:

    HIKARI_LICENSED_TO         nome do licenciado
    HIKARI_LICENSE_VALID_UNTIL vigência, no formato AAAA-MM-DD
    HIKARI_LICENSE_STRICT      imposição, desligada por padrão

**Quem assina os certificados** também é da instância:

    HIKARI_CERTIFICATE_ISSUER       nome de quem emite
    HIKARI_CERTIFICATE_INSTITUTION  instituição, opcional

**O contato da organização** aparece no rodapé e no aviso de privacidade
(`/privacidade`), como canal para dúvidas e pedidos de titulares:

    HIKARI_CONTACT_EMAIL            e-mail da organização, opcional

**Realização e apoio** são da edição, não da instância: preencha no cartão da
execução, no painel de competições do administrador.

O endereço de conferência impresso no certificado é o próprio domínio em que
a instalação responde.

Sem `HIKARI_LICENSED_TO` a instância aparece como "sem licença declarada" — o
que é visível e registrado, e nunca impede nada.

Com trinta dias para o vencimento o estado passa a "a vencer", que é o momento
de procurar o titular. Vencida, e **somente** com `HIKARI_LICENSE_STRICT`
ligado, a instalação recusa **abrir** uma competição nova.

**O que a licença nunca faz:** interromper prova em andamento, impedir pausa,
retomada, ajuste de janela, ou a promoção automática de uma execução já
agendada. Derrubar uma competição por desvio de relógio transferiria o prejuízo
para quem licenciou. `tests/verify_license_attestation.sh` confere isso lendo o
próprio código: só `schedule_run` e `start_run` consultam a licença.

**Titularidade.** `LICENSE` e `NOTICE` na raiz declaram o que é obra própria, o
que é de terceiros e o que distingue esta plataforma do projeto anterior em
https://github.com/c2dc/hikari, que não declara licença. A coincidência de linhas
com aquele código é medida por `deploy/local/proveniencia/medir.py`, e o número
vai no NOTICE. O tema entra como obra derivada, com
titularidade limitada às modificações — precisão que sustenta a reivindicação
sobre o que é de fato original.

## 8. URLs de referência rápida

| Função | URL |
|---|---|
| Login admin | http://localhost:8000/login |
| Painel admin (CTFd) | http://localhost:8000/admin |
| Biblioteca de desafios | http://localhost:8000/admin/hikari/challenge-library |
| Análise científica (atividade + feedback) | http://localhost:8000/admin/hikari/research |
| Export atividades (JSONL) | http://localhost:8000/admin/hikari/research/export.jsonl |
| Export feedback (JSONL) | http://localhost:8000/admin/hikari/research/feedback.jsonl |
| Placar ao vivo | http://localhost:8000/hikari/live |
| SIEM Kibana | http://localhost:8000/hikari/siem |
| Notificações para competidores | http://localhost:8000/admin/notifications |

---

## 9. Trocar o domínio da plataforma

O domínio vive em **uma única variável**, `HIKARI_DOMAIN`, no
`deploy/production/.env.production`. A partir dela o `setup_production.sh`
deriva o `server_name` do Nginx, o certificado TLS, o endereço público do
Kibana (`SERVER_PUBLICBASEURL`), a base de redirecionamento do login pelo
Google e o remetente de e-mail. A configuração de implantação não grava o
domínio no banco de dados.

Duas etapas ficam **fora da plataforma** e precisam ser feitas antes:

1. **DNS** — aponte um registro `A` do novo domínio para o IP do servidor e
   espere a propagação. O `certbot` recusa emitir o certificado enquanto o
   nome não resolver para esta máquina.
2. **Google Cloud Console** — em *Credenciais → ID do cliente OAuth*,
   acrescente o novo URI autorizado de redirecionamento:
   `https://NOVO_DOMINIO/auth/google/callback`. Mantenha o antigo até
   a virada terminar; assim ninguém fica sem entrar no meio da troca.

Feito isso, a troca na plataforma são três comandos:

```bash
cd deploy/production
bash update_domain.sh novo.dominio.br
bash setup_production.sh
```

O script emite o certificado do novo nome, reescreve a configuração do Nginx,
regenera o `.compose.env` e recria os contêineres com o novo endereço público.
Contas, equipes, desafios, submissões e histórico não são tocados — nenhum
deles guarda o domínio.

Depois valide e remova o URI antigo do Google Cloud Console:

```bash
curl -sLo /dev/null -w "plataforma: %{http_code}\n" https://novo.dominio.br/
curl -sLo /dev/null -w "guia:       %{http_code}\n" https://novo.dominio.br/hikari/guide
```

Se o domínio antigo continuar apontando para o servidor, o Nginx passa a
responder por ele com o certificado do novo nome, o que gera aviso no
navegador. Remova o registro DNS antigo assim que a virada estiver validada.

---

## 10. Ciclo de vida de uma edição

Três conjuntos de dados dividem a mesma instalação e **têm tempos de vida
diferentes**. Confundi-los é o que faz a plataforma acumular lixo entre uma
competição e outra.

| Conjunto | O que é | Pertence a | Na virada de edição |
| --- | --- | --- | --- |
| Acervo de desafios | desafios, flags e os arquivos de log que alimentam o SIEM | à **plataforma** | permanece |
| Registro científico | atividade dos competidores e respostas de feedback | à **edição** | é arquivado |
| Identidades e placar | contas, equipes, submissões, acertos | à **edição** | é zerado |

A consequência prática é a que se espera: **a cada nova edição os competidores
se cadastram de novo.** Contas antigas não são reaproveitadas, porque o placar
precisa nascer zerado e porque manter identidades de uma edição encerrada não
serve a nada além de poluir a lista.

### Onde o SIEM entra nisso

O índice que os competidores investigam é o *palheiro*, e ele pertence ao
acervo de desafios, não à edição. Antes da competição o acesso ao SIEM fica
bloqueado, então ninguém vê nada; depois do encerramento ele continua aberto
para estudo quando a prova oferece solução comentada, e fecha quando ela não
oferece. A exportação científica recorta pela janela da prova, então a consulta
de estudo não entra nos dados. Durante uma competição as consultas são
atribuídas àquela execução pelo `competition_key`. Por isso, **sempre que o
conjunto de desafios ativos mudar**, o palheiro precisa ser refeito, para que
ninguém veja telemetria de um desafio que não está em jogo:

```bash
cd deploy/local
bash scripts/rebuild_siem_data.sh
```

O script se recusa a rodar durante uma competição — trocar os dados sob os pés
de quem está investigando invalidaria o trabalho em curso.

### Encerrar uma edição e preparar a próxima

```bash
cd deploy/local
bash scripts/archive_edition.sh --nova-edicao              # relata, não altera
bash scripts/archive_edition.sh --nova-edicao --confirmar  # arquiva e zera
```

Sem `--confirmar` o comando só descreve o que faria. Com `--confirmar` ele
grava, **antes de remover qualquer coisa**, um diretório datado em
`deploy/local/arquivo/` contendo:

| Arquivo | Conteúdo |
| --- | --- |
| `atividade.jsonl` | toda a telemetria dos competidores, uma linha por evento |
| `feedback.jsonl` | as respostas do questionário |
| `acervo-desafios.zip` | o acervo em formato portátil, pronto para reimportar |
| `banco.sql` | cópia completa do banco daquela edição |
| `MANIFESTO.md` | contagens e instruções de recuperação |

Só depois disso ele zera contas, equipes, submissões, acertos, atividade e
feedback. Desafios, flags e contas administrativas permanecem.

Para reabrir uma edição arquivada, suba um projeto Compose próprio e restaure
o `banco.sql` dela — o procedimento está na seção 7. Nunca restaure sobre a
instalação em uso.

### Resíduo de verificação

A suíte oficial executa em um projeto Compose descartável e remove seus próprios
dados no término. Não execute uma limpeza por padrão de nome numa instalação de
competição: uma conta humana pode coincidir com qualquer convenção futura de
testes. Quando uma verificação isolada for interrompida, derrube o projeto
descartável em vez de limpar a instalação operacional:

```bash
docker-compose -p <projeto-de-verificacao> down -v --remove-orphans
```

### O ciclo completo

1. Importe ou ajuste os desafios em `/admin/hikari/challenge-library`.
2. Rode `scripts/rebuild_siem_data.sh` para o palheiro refletir esses desafios.
3. Crie a execução em `/admin/hikari/competitions` e conduza a competição.
4. Encerre a execução e confira o feedback em `/admin/hikari/research`.
5. Rode `scripts/archive_edition.sh --nova-edicao --confirmar`.
6. Volte ao passo 1 para a próxima edição.

---

## 11. Quando escalar (chamar o desenvolvedor)

Reinicie o serviço uma vez e tente as instruções desta página. Se em
**5 minutos** o problema persistir, escale:

- Erro repetido nos logs que você não entende
- Vários competidores reportando a mesma coisa
- Disco enchendo apesar de `prune`
- Submissões corretas que somem da pontuação

**Não tente editar código durante o evento.** Restaurar do backup é
sempre mais rápido e seguro do que diagnosticar bug ao vivo.

---

## 12. Pós-competição: preservar evidências

Antes de derrubar a infra, capture o estado final:

```bash
# Backup completo
bash deploy/production/backup.sh

# Snapshot dos índices Kibana (para reprodução offline)
docker-compose exec elasticsearch \
    curl -s "http://localhost:9200/competition1/_search?size=0&track_total_hits=true" \
    | python3 -m json.tool > hikari-stats-$(date +%Y%m%d).json
```

Abra `http://localhost:8000/admin/hikari/research` como administrador e
use **Exportar atividades (JSONL)** e **Exportar feedback (JSONL)**. O
controle de acesso da aplicação protege esses endpoints; chamadas sem uma
sessão autenticada não produzem um export válido.

Antes de encerrar, confira o bloco **Panorama do feedback**. Ele mostra a
taxa de resposta, as equipes pendentes, a última resposta recebida e as
médias de usabilidade, carga e recomendação. Guarde os exports junto com o
checkpoint de produção; eles sustentam a análise posterior.
