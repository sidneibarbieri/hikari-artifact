# Identidade visual

Hikari quer dizer luz, e caçar ameaças é achar o sinal no escuro. A identidade
conta isso com uma base azul-noite, uma cor de operação (ciano) e uma luz rara
(ouro). Serve a competições institucionais, em que a interface precisa
transmitir rigor antes de qualquer outra coisa.

## Marca

O monograma é um H atravessado por uma lâmina de luz, dentro de um anel aberto
em cima e embaixo, metade ciano e metade ouro. A geometria está em
`deploy/identidade/gerar_marca.py`, que grava os arquivos em `assets/img` e
`static/img` do tema:

| Arquivo | Uso |
| --- | --- |
| `hikari-marca.svg` | telas escuras, de 48 px para cima: capa, entrada |
| `hikari-marca-pequena.svg` | telas escuras abaixo de 48 px: menu do competidor e da administração |
| `hikari-marca-clara.svg`, `.png` | papel e fundo branco: certificado, propostas, ofícios |
| `hikari-marca-clara-pequena.svg` | papel, abaixo de 48 px: cabeçalho de documento |
| `hikari-icone.svg`, `favicon.ico` | aba do navegador e ícone de aplicativo |

O monograma fino vira fio abaixo de 48 px. A versão pequena redesenha o mesmo
símbolo numa grade de 32: anel e hastes com pelo menos 1,2 px a 16 px, sem o
chanfro das hastes, que nesse tamanho só borrava. No papel, o ciano e o ouro de
tela perdem contraste; a versão clara usa `#1c7398` e `#92670f`, acima de 5:1
sobre o branco. As páginas pedem a marca com `?v=<versão>` na URL, para que uma
troca de marca chegue ao público sem esperar o cache de uma hora do tema.

Para mudar a marca, altere a geometria ou as cores no gerador e rode
`python3 deploy/identidade/gerar_marca.py` (precisa de `rsvg-convert` e
`magick`). Os arquivos não são editados à mão.

A palavra vem de `MARCA` em `hikari_version` e tem duas grafias, cada uma com
seu lugar:

| Grafia | Onde |
| --- | --- |
| `HIKARI`, caixa alta com espaçamento largo | como logotipo, sozinho na linha: menu, capa, entrada, cartão de compartilhamento |
| `Hikari`, só a inicial maiúscula | em todo o resto: frases, títulos, rodapé, documentos, slides, e-mails, artigos |

O logotipo nunca aparece no meio de uma frase, e a palavra numa frase nunca vai
em caixa alta. Formas como `hikari`, `HiKaRi` ou `Hikari CTF` não se usam. O
espaçamento do logotipo vem do CSS (`letter-spacing`), e o texto da página
continua sendo `Hikari`, para que leitores de tela e buscas leiam a palavra.

## Cores

Os valores vivem só em `hikari_plugin/assets/tokens.css`. Transparências usam
os canais `--hikari-*-rgb`, para que nenhuma folha de estilo repita a cor.

| Papel | Token | Valor |
| --- | --- | --- |
| Fundo | `--hikari-bg` | `#0b1020` (noite) |
| Superfícies | `--hikari-surface`, `-2`, `-3` | `#111a2e`, `#16213a`, `#1c2946` |
| Texto | `--hikari-text` | `#eef1f6` (marfim) |
| Operação | `--hikari-primary` | `#5cc8e8` (ciano) |
| Luz | `--hikari-accent` | `#f0b23e` (ouro) |
| Informação | `--hikari-info` | `#5cc8e8`, o mesmo ciano: momentos e pulso do placar são “ao vivo” |
| Sucesso | `--hikari-success` | `#3dd6a5` (verde) |
| Alerta | `--hikari-warning` | `#e28c40` (âmbar queimado) |
| Erro | `--hikari-danger` | `#f26d6d` |

O ciano marca o que se pode fazer e o que está acontecendo: botões, links,
estado ativo, barras do placar, contagem regressiva. O ouro é a luz e aparece
pouco, só onde há valor ou vitória: a lâmina da marca, os pontos de um
desafio, os prêmios, quem lidera, o 1º lugar e a reta final da contagem. Ele
nunca vai em botões, navegação ou avisos: se o ouro estiver em tudo, o pódio
deixa de se destacar. A lavanda sinaliza as mudanças de fase e o pulso do
placar ao vivo. Nenhuma folha de estilo escreve uma cor fora de `tokens.css`;
as exceções são as cores oficiais do Google no botão de entrada, prata e
bronze do pódio e a tinta do certificado, que é impresso em papel claro.

A proporção segue a regra 60-30-10: noite e superfícies ocupam quase toda a
tela, o marfim faz o apoio, e o ciano e o ouro aparecem pouco. Rótulos de
seção (`hikari-eyebrow`) ficam em cinza, para não gastar a cor da operação.

Todo texto da paleta tem contraste de pelo menos 4,5:1 sobre todas as
superfícies, o mínimo do WCAG 2.1 AA. Antes de mudar uma cor, rode
`python3 deploy/identidade/conferir_contraste.py <tokens.css>` (precisa de
`pydantic`); a suíte de aceitação faz a mesma medida em `verify_identity.sh`.

Ciano e ouro continuam distintos para quem tem protanopia ou deuteranopia
(simulação de Machado, Oliveira e Fernandes, 2009); o esmeralda da paleta
anterior se fundia com o ouro. Sucesso, alerta e erro se aproximam nessas
condições em qualquer paleta, por isso nenhum estado é dito só pela cor: há
sempre texto ou ícone junto.

## Tipografia

Inter em tudo, de 400 a 700. Títulos em 600; o nome da marca e os rótulos
curtos em caixa alta com espaçamento largo. Números de placar usam algarismos
tabulares, para que a coluna não dance quando a pontuação muda. O certificado
em PDF embute suas próprias fontes (`hikari_certificates/documento.py`).

Uma fonte de títulos com mais caráter foi considerada e adiada. A família
única garante leitura em qualquer projetor, carrega de dentro do artefato em
rede fechada (`assets/fonts`) e cobre o português sem lacunas. A identidade
vem do monograma, da paleta e da composição, e a troca só entra com teste de
leitura no telão.

## Edição: realização e apoio

Cada execução de competição guarda quem a realiza e quem a apoia (painel do
administrador, cartão da execução, campo "Realização e apoio", nomes separados
por ponto e vírgula). Os nomes aparecem em texto na capa, no placar ao vivo e
no pódio, e somem quando os campos estão vazios. A plataforma não exibe
logotipos de terceiros: cada instituição tem regras próprias de uso da marca,
e o texto evita que uma edição publique uma logomarca fora dessas regras.

## Rodapé e aviso de privacidade

Todo rodapé traz a marca, o aviso de privacidade (`/privacidade`), o contato da
organização quando `HIKARI_CONTACT_EMAIL` está definido, a versão em execução e
o crédito ao CTFd. O aviso resume `docs/PRIVACY.md` para quem participa; base
legal e prazo de retenção continuam a cargo da organização de cada edição.

## Peças fora da tela

| Peça | Arquivo | Origem |
| --- | --- | --- |
| Cartão de compartilhamento (1200×630) | `static/img/hikari-social.png` | `gerar_marca.py` |
| Certificado | gerado por participante em PDF | `hikari_certificates` |
| Marca para papel | `hikari-marca-clara.svg`, `.png` e `-pequena.svg` | `gerar_marca.py` |

O cartão de compartilhamento repete a promessa da capa e o ritmo do canal de
comando do cenário Aurora: os 24 primeiros intervalos, em segundos, entre as
consultas da estação WKS-ENG-117. Slides e e-mails de uma edição usam a marca
clara ou escura conforme o fundo, as cores de `tokens.css` e a grafia acima.

## O que fica de fora

Ilustrações geradas, personagens, espadas literais, brilho neon e degradês
fortes. A capa e a tela de entrada usam a marca sobre uma grade fina.
