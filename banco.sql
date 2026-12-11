-- Banco da versão didática. Roda sozinho na primeira subida do container "banco".
CREATE EXTENSION IF NOT EXISTS vector;   -- pgvector: dá ao PostgreSQL o tipo "vector" e a busca por semelhança

-- Política: o PDF original fica guardado, para ser aberto na tela.
CREATE TABLE politicas (
  id        serial PRIMARY KEY,
  nome      text NOT NULL,
  pdf       bytea NOT NULL,
  criado_em timestamptz NOT NULL DEFAULT now()
);

-- Trechos da política, cada um com o seu vetor (768 números gerados pelo nomic-embed-text).
CREATE TABLE trechos (
  id          serial PRIMARY KEY,
  politica_id int NOT NULL REFERENCES politicas(id) ON DELETE CASCADE,
  ordem       int NOT NULL,
  texto       text NOT NULL,
  vetor       vector(768) NOT NULL
);

-- Cada validação guarda o PDF do documento e o resultado de cada regra.
CREATE TABLE validacoes (
  id              serial PRIMARY KEY,
  politica_id     int NOT NULL REFERENCES politicas(id) ON DELETE CASCADE,
  documento_nome  text NOT NULL,
  pdf             bytea NOT NULL,
  data_referencia date NOT NULL,
  resultado       jsonb,
  segundos        numeric,
  criado_em       timestamptz NOT NULL DEFAULT now()
);

-- Blocos do documento validado, também com vetor: é neles que a busca procura cada regra.
CREATE TABLE blocos (
  id           serial PRIMARY KEY,
  validacao_id int NOT NULL REFERENCES validacoes(id) ON DELETE CASCADE,
  texto        text NOT NULL,
  vetor        vector(768) NOT NULL
);
