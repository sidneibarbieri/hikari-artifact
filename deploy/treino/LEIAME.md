# Instância de treino do minicurso

`https://treino.hikari.seg.br` roda o cenário fictício Aurora Telecom ao lado da
competição, no mesmo servidor, para a prática do minicurso de threat hunting.

## Isolamento da competição

| O quê | Treino | Competição |
| --- | --- | --- |
| Projeto Compose | `hikaritreino` | `hikari` |
| Banco, índice, Kafka, Kibana | volumes e rede próprios | volumes e rede próprios |
| Porta local do CTFd | `127.0.0.1:8100` | `127.0.0.1:8000` |
| Site no Nginx | `sites-enabled/treino` | `sites-enabled/hikari` |
| Memória máxima somada | cerca de 9 GB, por contêiner | sem limite |
| Reinício automático | `unless-stopped` | `unless-stopped` |

`treino.sh` é o único ponto de entrada. Ele fixa projeto, arquivos, porta e
endereço antes de chamar os scripts de `deploy/local` e recusa seguir se o alvo
não for `hikaritreino`. Toda recarga do Nginx passa por `nginx -t`.

Com as duas stacks de pé, os scripts de `deploy/local` param em vez de escolher
uma: na produção, rode-os com `COMPOSE_PROJECT_NAME=hikari`. `backup.sh` e
`restore.sh` já nomeiam a stack da prova pelo `.compose.env`.

## Roteiro

O cenário são dois pacotes de desafios: `minicurso-aurora.zip`, os três casos
(impressão `e08347dafed5281f`), e `minicurso-ponte.zip`, a Ponte para a Arena no
formato do QRadar (impressão `669fcfe0a4371246`). Vêm do minicurso, que tem
repositório próprio, e são os publicados em sidneibarbieri.github.io/hikari/minicurso.
Copie os dois para `deploy/treino/cenarios/`, ou aponte `HIKARI_TREINO_CENARIOS`
para a pasta em que estão, antes de subir.

No servidor, com o DNS de `treino.<domínio da prova>` apontando para ele (o Docker
pede `sudo`):

```bash
sudo bash deploy/treino/treino.sh subir 2026-10-15T14:30       # execução até 11h30 de Brasília
sudo bash deploy/treino/treino.sh publicar                      # Nginx e certificado
sudo bash deploy/treino/treino.sh conferir
sudo bash deploy/treino/treino.sh atualizar   # recria a plataforma; contas e progresso ficam
```

O certificado sai pelo próprio `publicar`. Não use `certbot --nginx` para o
treino: ele escreve o domínio no site `default`, que responde com a página
padrão do Nginx em vez do Hikari.

Não há contas prontas: cada pessoa se cadastra na hora, como fará na Arena. A
senha do administrador fica em `deploy/treino/.credenciais`.

Depois da Ciber Week, o treino fica aberto para prática até 31/10/2026, com as
soluções comentadas disponíveis (fim às 02h59 UTC de 01/11, 23h59 de Brasília):

```bash
sudo bash deploy/treino/treino.sh subir 2026-11-01T02:59
```

Os contêineres reiniciam sozinhos (`unless-stopped`) se o servidor reiniciar.
Para tirar o treino do ar, antes da prova ou ao fim do período:

```bash
sudo bash deploy/treino/treino.sh despublicar
sudo bash deploy/treino/treino.sh descer
```

`descer` apaga a instância inteira e informa quantos contêineres da competição
seguem de pé.

## Decisões

- Entrada igual à da prova: cadastro aberto, por formulário ou pelo Google, com
  o mesmo cliente OAuth (o endereço de retorno
  `https://treino.hikari.seg.br/auth/google/callback` está autorizado nele). O
  cadastro aceita 30 envios a cada 5 s por endereço de rede, o que absorve uma
  sala inteira atrás do mesmo IP.
- Treino e prova não se misturam: bancos, índices, Kafka e Kibana são de cada
  instância. A conta criada no treino não existe na prova, e o treino é apagado
  ao fim da manhã.
- Desafios agrupados por caso ("Caso 1 · …" a "Caso 4 · …"), em ordem numérica e,
  dentro de cada caso, na ordem da história; a tática do ATT&CK vai no enunciado.
- Mesma experiência da prova: modo por equipes de até 5, cadastro e equipe
  feitos pelos mesmos botões, respostas sempre no formato `flag{}`, horários
  aceitos nas mesmas grafias (UTC, Brasília e como o Kibana mostra). Na aula,
  cada pessoa cria uma equipe individual; à tarde, na Arena, cria outra.
- Duas diferenças, só didáticas: cada equipe nova começa com 300 pontos
  (`hikari_pontos_iniciais`) para abrir dicas pagas, e a solução comentada fica
  disponível durante a prática. Na prova ninguém começa com pontos e a solução
  só abre no encerramento.
- Os administradores da prova são copiados para o treino a cada `subir` e
  `atualizar`, com a mesma senha; da prova só se lê.
- Solução comentada disponível durante a prática (`lesson_policy = during`).
- Execução aberta até o horário informado em UTC; depois disso a instância
  continua acessível só para estudo.
