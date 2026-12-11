# Validador de políticas

O mínimo de código para mostrar a arquitetura: **guardar políticas num banco vetorial e recuperá-las para confrontar com documentos**, tudo no próprio computador (sem internet depois da instalação).

> ⚠️ **Leia a seção [Riscos e adaptação contínua](#riscos-e-adaptação-contínua) antes de usar com documentos reais.**
> Funcionar bem nos exemplos não garante funcionar bem nos documentos da empresa. Este sistema **apoia** a análise;
> ele não substitui a pessoa que decide.

## Passo a passo: do zero ao primeiro teste

Seis etapas. A primeira só se faz uma vez por computador; as outras levam uns 30 minutos na primeira vez (a maior
parte é download) e 2 minutos nas seguintes.

### Etapa 1. Preparar a máquina (uma vez por computador)

Siga os passos 1 a 4 do **[PREPARAR-MAQUINA.md](PREPARAR-MAQUINA.md)**: conferir a máquina, instalar o WSL2 com o
Ubuntu, limitar a memória (`.wslconfig`) e instalar o Docker dentro do Ubuntu.

No fim, este comando, num PowerShell, deve mostrar "Hello from Docker!":

```powershell
wsl -d Ubuntu -- docker run --rm hello-world
```

> **Por que tudo começa com `wsl -d Ubuntu --`?** O Docker e o git ficam dentro do Ubuntu (WSL), não no Windows.
> O prefixo manda o comando para lá, na mesma pasta em que o PowerShell está.

### Etapa 2. Baixar o projeto

Abra o **PowerShell** (Iniciar → digite PowerShell → Enter; não precisa ser como administrador) e rode, um por vez:

```powershell
cd "$HOME\Documents"
```

```powershell
wsl -d Ubuntu -- git clone https://github.com/ArthurRodr1gues/validador.git
```

```powershell
cd validador
```

O projeto fica em `Documentos\validador`.

- **Se o repositório for privado,** o `git clone` pede `Username` (o usuário do GitHub) e `Password`: aí vai um
  **token de acesso** do GitHub, não a senha da conta. Para colar no terminal, use o **botão direito** do mouse;
  nada aparece na tela enquanto cola, e isso é normal.
- **Sem git, também funciona:** no GitHub, botão verde **Code** → **Download ZIP**; extraia em `Documentos` e
  renomeie a pasta para `validador`.

### Etapa 3. Subir o sistema

Ainda no PowerShell, dentro da pasta `validador`:

```powershell
wsl -d Ubuntu -- docker compose up -d --build
```

**Na primeira vez demora** (10 a 20 minutos, conforme a internet): o Docker baixa as imagens, monta o programa e
o serviço `baixar-modelos` baixa os dois modelos (cerca de 2,5 GB). Para acompanhar o download dos modelos (saia
com `Ctrl+C`; isso não para nada):

```powershell
wsl -d Ubuntu -- docker compose logs -f baixar-modelos
```

Confira se está tudo de pé:

```powershell
wsl -d Ubuntu -- docker compose ps -a
```

Deve mostrar `banco` e `ollama` como **(healthy)**, `app` como **Up** e `baixar-modelos` como **Exited (0)**
(ele termina depois de baixar; é assim mesmo).

### Etapa 4. Abrir a tela

No navegador: **http://localhost:8091**

A tela tem três partes: **1. Guardar uma política**, **2. Validar um documento** e **3. Validações anteriores**,
e o botão vermelho **Apagar tudo** no canto.

### Etapa 5. Testar com os documentos fictícios

Os dois PDFs de teste estão na pasta `exemplos` do projeto (`Documentos\validador\exemplos`):

| Arquivo | O que é |
|---|---|
| `Politica curta - Contratacao de Servicos.pdf` | política fictícia com 5 regras: cotações, vigência, certidão, pagamento e multa |
| `Documento curto - Processo DEMO-001.pdf` | processo de contratação fictício de meia página, com assinatura prevista para 20/12/2026 |

**a) Guardar a política.** Em **1. Guardar uma política**, clique em **Escolher arquivo**, abra a pasta
`exemplos`, escolha `Politica curta - Contratacao de Servicos.pdf` e clique em **Guardar**. Em 1 ou 2 segundos
aparece na lista: **#1 Politica curta - Contratacao de Servicos.pdf (5 trechos)**. Clique no nome para abrir o PDF
original, guardado no banco.

**b) Validar o documento.** Em **2. Validar um documento**, escolha `Documento curto - Processo DEMO-001.pdf`,
deixe selecionada a política **#1** e clique em **Validar**. Aparece "Validando…": **espere cerca de 1 min 30 s**
(na primeira validação depois de subir, uns 30 s a mais, porque o modelo é carregado na memória). Não feche a aba.

**c) Conferir o resultado.** Aparece uma tabela com uma linha por regra:

- **Regra da política:** o trecho da política avaliado;
- **Blocos que a busca vetorial trouxe:** os 2 trechos do documento mais parecidos com a regra, achados pelo banco;
- **Análise do modelo:** a explicação do modelo e o que ele respondeu;
- **Resultado (com trava):** o veredito final, depois de conferir que o modelo copiou de verdade a regra e o documento.

O resultado esperado:

| Regra | Resultado esperado | Por quê |
|---|---|---|
| 1. Cotações | **Não conforme** | o documento tem só duas cotações; a política exige três |
| 2. Vigência | **Não conforme** | o contrato tem renovação automática, que a política proíbe |
| 3. Regularidade fiscal | **Conforme** | a certidão vale até 09/05/2027, depois da assinatura (20/12/2026) |
| 4. Pagamento | **Conforme** | a conta é do próprio fornecedor, com o mesmo CNPJ |
| 5. Multa rescisória | **Conforme** | 5%, abaixo do limite de 10% |

Nos testes, esse exemplo deu **5 de 5** em todas as execuções. Se alguma regra sair diferente, rode a validação de
novo e leia a seção [Riscos e adaptação contínua](#riscos-e-adaptação-contínua): o modelo pequeno pode variar.

**d) Ver de novo depois.** Em **3. Validações anteriores**, clique numa validação para reabrir o resultado, ou em
**PDF original** para abrir o documento validado.

### Etapa 6. Depois do teste

- **Limpar os testes:** botão **Apagar tudo** (pede para digitar `APAGAR`). Apaga políticas e validações do banco;
  os modelos e os arquivos do projeto continuam.
- **Parar o sistema** (na pasta `validador`):

  ```powershell
  wsl -d Ubuntu -- docker compose stop
  ```

- **Liberar a memória do computador** (o processo `vmmem` some): `wsl --shutdown`. Nada se perde.
- **Usar de novo outro dia:** abra o PowerShell, rode `cd "$HOME\Documents\validador"` e repita a etapa 3 (agora
  leva poucos segundos) e a etapa 4.
- **Atualizar o projeto** quando houver mudanças no GitHub:

  ```powershell
  wsl -d Ubuntu -- git pull
  ```

  e depois `wsl -d Ubuntu -- docker compose up -d --build`.

Dicas e problemas comuns (WSL que desliga sozinho, `docker` não reconhecido, falta de memória, porta ocupada):
[PREPARAR-MAQUINA.md](PREPARAR-MAQUINA.md#no-dia-a-dia).

## Como funciona

### As peças

| Peça | O que faz |
|---|---|
| **PostgreSQL + pgvector** (`banco`) | guarda os PDFs originais, os textos e os vetores; faz a busca por semelhança |
| **Ollama** (`ollama`) | roda os modelos no próprio computador: `nomic-embed-text` (texto → vetor) e `qwen2.5:3b` (analisa) |
| **Python / FastAPI** (`app`) | o programa e a tela |

### Os arquivos (cerca de 230 linhas de Python)

| Arquivo | Etapa |
|---|---|
| `banco.sql` | as 4 tabelas: `politicas`, `trechos` (com vetor), `validacoes`, `blocos` (com vetor) |
| `app/documentos.py` | **1.** lê o PDF e divide em trechos (um espaço maior entre linhas = novo parágrafo) |
| `app/modelo.py` | **2.** as duas chamadas ao Ollama: `vetores()` e `perguntar()` |
| `app/main.py` | **3.** o fluxo: guardar política, validar documento, trava anti-alucinação |
| `app/tela.html` | a tela |
| `docker-compose.yml` | os serviços: `banco`, `ollama`, `baixar-modelos` e `app` |
| `exemplos/` | a política e o documento fictícios |

### O fluxo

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
