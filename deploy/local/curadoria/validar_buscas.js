// Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
// Confere cada busca das soluções comentadas com o mesmo analisador de KQL que o
// Kibana usa, e conta os eventos que ela encontra no índice.
//
// Uma busca que parece KQL e o Kibana recusa só é descoberta no debriefing, na
// frente de todos. Uma busca aceita que não encontra nada ensina um caminho que
// não leva à resposta. As duas reprovam aqui.
//
// Roda dentro do contêiner do Kibana, com as buscas na entrada padrão:
//   node validar_buscas.js URL_DO_INDICE < buscas.jsonl

const fs = require("fs");
const { fromKueryExpression, toElasticsearchQuery } = require("/usr/share/kibana/node_modules/@kbn/es-query");

async function contar(indice, consulta) {
  const resposta = await fetch(`${indice}/_count`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query: consulta }),
  });
  if (!resposta.ok) {
    throw new Error(`Elasticsearch respondeu ${resposta.status}: ${await resposta.text()}`);
  }
  return (await resposta.json()).count;
}

function traduzir(kql) {
  try {
    return toElasticsearchQuery(fromKueryExpression(kql));
  } catch (erro) {
    if (erro.name === "KQLSyntaxError") {
      return null;
    }
    throw erro;
  }
}

async function principal() {
  const [indice] = process.argv.slice(2);
  const buscas = fs.readFileSync(0, "utf8").split("\n").filter(Boolean).map(JSON.parse);
  if (buscas.length === 0) {
    throw new Error("Nenhuma busca recebida: conferir zero buscas não confere nada.");
  }
  let reprovadas = 0;
  for (const { desafio, kql } of buscas) {
    const consulta = traduzir(kql);
    if (consulta === null) {
      reprovadas += 1;
      console.log(`RECUSADA PELO KIBANA  ${desafio}  ${kql}`);
      continue;
    }
    const eventos = await contar(indice, consulta);
    if (eventos === 0) {
      reprovadas += 1;
      console.log(`NÃO ENCONTRA NADA     ${desafio}  ${kql}`);
    }
  }
  console.log(`${buscas.length - reprovadas} de ${buscas.length} buscas aceitas pelo Kibana e com eventos no índice`);
  process.exit(reprovadas ? 1 : 0);
}

principal();
