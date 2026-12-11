# Validador de políticas

O mínimo de código para mostrar a arquitetura: **guardar políticas num banco vetorial e recuperá-las para confrontar com documentos**, tudo no próprio computador (sem internet depois da instalação).

> ⚠️ **Leia a seção [Riscos e adaptação contínua](#riscos-e-adaptação-contínua) antes de usar com documentos reais.**
> Funcionar bem nos exemplos não garante funcionar bem nos documentos da empresa. Este sistema **apoia** a análise;
> ele não substitui a pessoa que decide.

## As peças

| Peça | O que faz |
|---|---|
| **PostgreSQL + pgvector** (`banco`) | guarda os PDFs originais, os textos e os vetores; faz a busca por semelhança |
| **Ollama** (`ollama`) | roda os modelos no próprio computador: `nomic-embed-text` (texto → vetor) e `qwen2.5:3b` (analisa) |
| **Python / FastAPI** (`app`) | o programa e a tela |

## Os arquivos (cerca de 230 linhas de Python)

| Arquivo | Etapa |
|---|---|
| `banco.sql` | as 4 tabelas: `politicas`, `trechos` (com vetor), `validacoes`, `blocos` (com vetor) |
| `app/documentos.py` | **1.** lê o PDF e divide em trechos (um espaço maior entre linhas = novo parágrafo) |
| `app/modelo.py` | **2.** as duas chamadas ao Ollama: `vetores()` e `perguntar()` |
| `app/main.py` | **3.** o fluxo: guardar política, validar documento, trava anti-alucinação |
| `app/tela.html` | a tela |

## O fluxo

**Guardar uma política**
1. O PDF é dividido em trechos (cada regra com o seu título).
2. Cada trecho vira um vetor de 768 números.
3. O PDF original, os trechos e os vetores vão para o banco.

**Validar um documento**
1. O PDF do documento é dividido em blocos, e cada bloco vira um vetor, também guardado no banco.
2. Para cada trecho da política, o banco devolve os **2 blocos mais parecidos** do documento (`ORDER BY vetor <=> consulta`). Isso é a busca vetorial.
3. O modelo recebe só a regra e esses 2 blocos e responde: a frase da regra, a frase do documento, a análise e o veredito.
4. **Trava:** Conforme ou Não conforme só vale se as duas frases foram copiadas de verdade (regra: 8 palavras ou mais; documento: 4 ou mais). Senão, vira **Revisão humana**.

**O prompt importa:** com o qwen2.5:3b, uma versão curta das instruções fez o modelo responder "Insuficiente" com a resposta na frente dele, e chamar de Conforme um contrato com renovação automática. As instruções passo a passo de `main.py`, a etiqueta `<requisito>` e os blocos na ordem do documento deram 5 de 5 certas em 3 execuções seguidas.

A data de referência vem do próprio documento ("Assinatura prevista: dd/mm/aaaa"); sem ela, é a data de hoje.

## Como rodar

**Máquina nova?** Siga antes o [PREPARAR-MAQUINA.md](PREPARAR-MAQUINA.md): WSL2, Docker e limite de memória.

Abra o PowerShell **nesta pasta** (no Explorador de Arquivos, abra a pasta, clique na barra de endereço, digite
`powershell` e tecle Enter). O Docker roda dentro do WSL, por isso os comandos começam com `wsl -d Ubuntu --`.

Subir (na primeira vez, também monta o programa e baixa os modelos):

```powershell
wsl -d Ubuntu -- docker compose up -d --build
```

Abra **http://localhost:8091**.

Parar:

```powershell
wsl -d Ubuntu -- docker compose stop
```

## Exemplo para testar

Na pasta `exemplos/`:

- `Politica curta - Contratacao de Servicos.pdf`: 5 regras (cotações, vigência, certidão, pagamento e multa);
- `Documento curto - Processo DEMO-001.pdf`: meia página, com assinatura prevista para 20/12/2026.

Guarde a política, valide o documento contra ela e espere cerca de 1 min 30 s. O resultado esperado:

| Regra | Resultado | Por quê |
|---|---|---|
| 1. Cotações | Não conforme | só duas cotações; a política exige três |
| 2. Vigência | Não conforme | renovação automática, que a política proíbe |
| 3. Regularidade fiscal | Conforme | certidão válida até 09/05/2027, depois da assinatura |
| 4. Pagamento | Conforme | conta do próprio fornecedor, mesmo CNPJ |
| 5. Multa rescisória | Conforme | 5%, abaixo do limite de 10% |

## Limitações conhecidas

- **O modelo `qwen2.5:3b` é pequeno.** Ele erra comparações de datas e de valores (por exemplo, já afirmou que
  R$ 120.000,00 é menor que R$ 50.000,00), e às vezes acerta o veredito com a justificativa errada. A trava pega
  citações inventadas, mas não raciocínio errado sobre um texto citado corretamente. Um modelo maior, numa máquina
  com placa de vídeo, deve melhorar isso (veja [Usar com placa de vídeo](#usar-com-placa-de-vídeo-gpu)), mas
  precisa ser medido (veja [Riscos e adaptação contínua](#riscos-e-adaptação-contínua)).
- **Tempo:** cerca de 15 a 20 s por regra da política, em CPU. Uma política com 50 trechos leva uns 15 minutos.
- **Só PDF com texto** (PDF escaneado, sem OCR, não tem texto para ler).
- **Sem fila:** a tela espera a validação terminar; uma validação por vez.
- Todo parágrafo da política é tratado como regra; parágrafos que não são exigências (objetivo, definições)
  costumam sair como "Não se aplica", mas gastam tempo.

## Riscos e adaptação contínua

**Resumo:** a arquitetura funciona (guardar políticas no banco vetorial e recuperar o trecho certo do documento),
mas o julgamento do modelo **não é confiável o bastante para decidir sozinho**. Use o sistema como **triagem**: ele
aponta a regra, o trecho do documento e um veredito com citação conferida; **a decisão final é de uma pessoa**.

### O que os testes mostraram

Num processo de contratação fictício de várias páginas, avaliado contra 3 políticas (21 regras), com o `qwen2.5:3b`:

| | Resultado |
|---|---|
| A busca vetorial trouxe o trecho certo do documento | 20 de 21 regras |
| Veredito certo, depois da trava | 13 a 14 de 21 |
| **Vereditos perigosos** (Conforme no lugar de Não conforme, ou o contrário) | **1 a 3 por documento** |

- A **busca funciona**; mandar o documento inteiro ao modelo, em vez dos blocos da busca, quase não mudou o resultado.
  O gargalo é o **modelo**.
- Os erros que se repetem são de **raciocínio**: comparar datas (chamou de válida uma certidão vencida), comparar
  valores, e forçar um veredito quando o caso pede análise humana.
- **A mesma entrada pode dar respostas diferentes** em execuções diferentes, mesmo com `temperature: 0`.
- O exemplo da pasta `exemplos/` foi escolhido com casos claros, em que o modelo acerta de forma estável. Ele mostra
  que a arquitetura funciona; **não mede a precisão** do sistema.

### Por que pode falhar com documentos reais

Os testes usaram documentos criados para o teste: texto limpo, regras bem escritas, um assunto por parágrafo. Os
documentos da empresa podem ser bem diferentes, e cada diferença é um ponto de falha possível:

- **Formato das políticas:** regras espalhadas em vários parágrafos, tabelas, notas de rodapé, anexos, exceções
  escritas longe da regra ("salvo o disposto no item 7"), referências a outras políticas.
- **Formato dos documentos:** PDFs escaneados (sem texto), tabelas complexas, colunas, formulários, várias versões
  do mesmo documento, informações que dependem de outro documento que não foi enviado.
- **Vocabulário da empresa:** siglas, nomes internos, termos jurídicos, valores em formatos diferentes.
- **Tamanho:** políticas longas têm trechos que não são regras (objetivo, definições), que gastam tempo e podem gerar
  achados falsos; documentos longos aumentam a chance de a busca trazer o bloco errado.
- **Regras que exigem cálculo ou cruzamento** (somar valores, comparar prazos, conferir CNPJ entre documentos): o
  modelo pequeno erra com frequência.

### O que a trava garante e o que não garante

- **Garante:** todo Conforme ou Não conforme vem com uma frase da política e uma frase do documento que **existem de
  verdade** nos textos. Citação inventada vira **Revisão humana**.
- **Não garante:** que o raciocínio esteja certo. O modelo pode citar as frases certas e concluir errado (nos testes,
  acertou o veredito da vigência com a justificativa errada, e já afirmou que R$ 120.000,00 é menor que
  R$ 50.000,00). **Toda conclusão precisa ser conferida por uma pessoa.**

### Adaptação contínua (obrigatória)

Este sistema **não é "instalar e esquecer"**. Ele precisa ser ajustado aos documentos da empresa e reavaliado sempre
que algo mudar:

1. **Monte um conjunto de teste com documentos reais** (ou anonimizados) e a resposta certa de cada regra, decidida
   por quem conhece as políticas. Sem isso, não há como saber se o sistema acerta.
2. **Meça antes de usar e depois de qualquer mudança:** acertos, vereditos perigosos e tempo. A meta mínima é
   **zero vereditos perigosos**; Revisão humana em excesso é aceitável, veredito errado não.
3. **Reavalie quando mudar:** o modelo, o prompt (as instruções em `main.py`), a forma de dividir os trechos
   (`documentos.py`), as políticas ou o tipo de documento validado. Uma melhora num caso pode piorar outro.
4. **Ajuste o que for preciso:** a divisão das políticas no formato que a empresa usa, o prompt, o número de blocos
   trazidos pela busca. Com um modelo pequeno, o prompt faz muita diferença: uma versão curta das instruções piorou
   muito o resultado nos testes.
5. **Tire do modelo o que o código faz melhor:** comparar datas, valores e prazos com regras programadas é mais
   seguro que pedir ao modelo.
6. **Registre as falhas encontradas no uso real** e transforme cada uma em caso de teste.

## Usar com placa de vídeo (GPU)

A arquitetura não muda: banco, busca vetorial, código e tela continuam iguais. Mudam só a forma de rodar o Ollama e
o nome do modelo. Com GPU, cada regra leva segundos em vez de 15 a 20 s, e cabem modelos maiores, que raciocinam
melhor.

### O que reconfigurar (NVIDIA)

1. **Driver da NVIDIA no Windows** (o comum, mais recente; ele já traz o suporte ao WSL2). **Não** instale driver de
   vídeo dentro do Ubuntu.
2. **NVIDIA Container Toolkit dentro do Ubuntu**, para os containers enxergarem a GPU (siga a documentação da NVIDIA
   e reinicie o Docker).
3. **`docker-compose.yml`:** acrescente `gpus: all` no serviço `ollama`.
4. **Nome do modelo:** `qwen2.5:3b` aparece em dois lugares, no `app/modelo.py` e no serviço `baixar-modelos` do
   `docker-compose.yml`. Troque nos dois.
5. **Opcional:** aumente o `num_ctx` de 4096 para 8192 no `app/modelo.py`, para caberem textos maiores.

**Confira que a GPU está em uso:** durante uma validação, `wsl -d Ubuntu -- docker compose exec ollama nvidia-smi`
precisa mostrar a GPU ocupada. Se a configuração falhar, o Ollama volta para a CPU **sem avisar**.

### Qual placa

| Fabricante | Situação |
|---|---|
| **NVIDIA** | **Recomendada.** Caminho mais simples e mais testado (CUDA, Docker e WSL2). Qualquer GeForce RTX série 20, 30, 40 ou 50. |
| **AMD** | Funciona no Ollama em Linux nativo (imagem `ollama/ollama:rocm`), mas no WSL2 com Docker o suporte é limitado a poucas placas e mais trabalhoso. Não recomendada aqui. |
| **Intel** (Arc e integradas) | Suporte experimental. Não recomendada. |

O que mais importa é a **memória de vídeo (VRAM)**: ela decide o tamanho do modelo que cabe. Placas de notebook
costumam ter menos VRAM que as de desktop com o mesmo nome.

### Qual modelo (custo-benefício)

| VRAM | Placas típicas | Modelo sugerido | Expectativa |
|---|---|---|---|
| 8 GB | RTX 3060 Ti, 4060, 3070 | `qwen2.5:7b` | bem melhor que o 3b |
| **12 GB** | **RTX 3060 12 GB**, 4070 | **`qwen2.5:14b`** | **melhor custo-benefício**: salto grande em raciocínio e em português |
| 16 GB | RTX 4060 Ti 16 GB, 4070 Ti Super, 5070 Ti | `qwen2.5:14b` com janela maior | folga para documentos maiores |
| 24 GB | RTX 3090, 4090 | `qwen2.5:32b` | o melhor da família que cabe; mais lento que o 14b |

Vale testar também versões mais novas da família Qwen nos mesmos tamanhos. O modelo de vetores (`nomic-embed-text`)
**não precisa mudar**: a busca já acerta. Trocá-lo obrigaria a reenviar todas as políticas e mudar o tamanho do vetor
no `banco.sql`.

### Desafios

1. **Medir antes de confiar.** A melhora dos modelos maiores é uma expectativa geral, não uma medição deste projeto.
   Rode o conjunto de teste (veja "Adaptação contínua") e confira os casos difíceis: datas vencidas, comparação de
   valores e casos que pedem revisão humana.
2. **O prompt foi ajustado para o 3b.** Um modelo maior pode responder em outro formato ou parafrasear em vez de
   copiar, e a trava rebaixa para Revisão humana. Costuma ser um ajuste pequeno, mas precisa ser testado.
3. **A trava continua necessária.** Modelos maiores erram menos, mas também inventam.
4. **Instalação:** o ponto de falha mais comum é a combinação de driver, WSL2 e Container Toolkit. Confira sempre
   com `nvidia-smi`.
5. **Memória:** o modelo passa pela RAM ao carregar; mantenha os limites do `.wslconfig`. Se o modelo não couber
   inteiro na VRAM, o Ollama divide entre GPU e CPU e fica bem mais lento.
6. **Notebook com GPU** aquece e reduz a velocidade em uso contínuo; use na tomada.
7. **Os dados continuam 100% locais:** a GPU não muda nada em privacidade.
