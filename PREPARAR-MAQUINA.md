# Preparar a máquina (Windows + WSL2 + Docker)

Guia para deixar um computador Windows pronto para rodar o validador. Faz-se uma vez por máquina e leva uns
30 minutos, mais o download dos modelos.

**Como fica montado:** o Docker não é instalado no Windows. Ele roda **dentro do WSL2**, um Linux (Ubuntu) que o
Windows executa numa máquina virtual. Por isso:

- no Windows, o comando `docker` não existe; use `wsl -d Ubuntu -- docker ...` (ou entre no Ubuntu com `wsl -d Ubuntu`);
- toda a memória do Linux, dos containers e dos modelos aparece no Gerenciador de Tarefas como **um só processo: `vmmem`**;
- quem limita essa memória é o arquivo **`.wslconfig`** (passo 3). Sem ele, o WSL pode usar até metade da RAM do
  computador, e o Windows fica lento durante as análises.

---

## 1. Conferir a máquina

| Item | Mínimo | Recomendado |
|---|---|---|
| Windows | 10 (versão 2004 ou mais nova) ou 11 | 11 |
| RAM | 8 GB | **16 GB** |
| Disco livre | 15 GB | 30 GB |
| Virtualização | habilitada | habilitada |

**Virtualização:** abra o Gerenciador de Tarefas → **Desempenho** → **CPU** e veja "Virtualização: **Habilitado**".
Se estiver desabilitada, ela precisa ser ligada na BIOS/UEFI do computador (costuma se chamar Intel VT-x ou AMD-V).

## 2. Instalar o WSL2 com o Ubuntu

Abra o **PowerShell como administrador** (Iniciar → digite PowerShell → botão direito → *Executar como administrador*):

```powershell
wsl --install -d Ubuntu
```

**Reinicie o computador.** Na volta, o Ubuntu abre sozinho e pede um **nome de usuário e uma senha do Linux**
(não precisam ser os do Windows; anote a senha, ela é pedida pelo `sudo`).

Confira, num PowerShell comum, que a coluna VERSION mostra **2**:

```powershell
wsl -l -v
```

## 3. Limitar a memória e os processadores do WSL

Crie o arquivo `.wslconfig` na sua pasta de usuário (`C:\Users\<seu usuário>\.wslconfig`):

```powershell
notepad "$env:USERPROFILE\.wslconfig"
```

Se o Bloco de Notas perguntar se quer criar o arquivo, responda **Sim**. Cole o conteúdo abaixo e salve:

```ini
[wsl2]
# Memória máxima da máquina virtual do WSL (Docker + banco + modelos).
memory=10GB
# Processadores que o WSL pode usar.
processors=8
# Memória extra em disco, usada quando a RAM acaba (evita travamentos, mas é lenta).
swap=4GB
```

**Como escolher os valores** (deixe sempre uns 5 a 6 GB para o Windows):

| RAM do computador | `memory` | Ajuste no `docker-compose.yml` |
|---|---|---|
| 8 GB | `5GB` | troque o `mem_limit` do `ollama` de `8g` para `3g` |
| 16 GB | `10GB` | nenhum |
| 32 GB ou mais | `20GB` | nenhum (sobra espaço para modelos maiores) |

Em `processors`, use o número de processadores lógicos do computador (Gerenciador de Tarefas → Desempenho → CPU →
"Processadores lógicos") ou um pouco menos.

**A soma dos `mem_limit` do `docker-compose.yml` precisa caber no `memory`:** banco 1 GB + Ollama 8 GB + app 1 GB = 10 GB.

Para o WSL ler o arquivo, desligue-o (ele liga de novo sozinho no próximo uso):

```powershell
wsl --shutdown
```

Confira dentro do Ubuntu; a linha `Mem:` deve mostrar o total que você configurou:

```powershell
wsl -d Ubuntu -- free -h
```

## 4. Instalar o Docker dentro do Ubuntu

Entre no Ubuntu:

```powershell
wsl -d Ubuntu
```

Agora o terminal é Linux. **Confira o systemd** (o serviço do Docker depende dele):

```bash
cat /etc/wsl.conf
```

O arquivo deve ter as linhas abaixo. Se não tiver, crie com `sudo nano /etc/wsl.conf`, salve, saia (`exit`) e rode
`wsl --shutdown` no PowerShell antes de continuar:

```ini
[boot]
systemd=true
```

**Instale o Docker Engine** pelo repositório oficial (copie os comandos um por vez):

```bash
sudo apt update && sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt update && sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo usermod -aG docker $USER
```

O último comando deixa o seu usuário usar o Docker sem `sudo`. Para valer, saia (`exit`), rode `wsl --shutdown`
no PowerShell e teste:

```powershell
wsl -d Ubuntu -- docker run --rm hello-world
```

```powershell
wsl -d Ubuntu -- docker compose version
```

O primeiro deve mostrar "Hello from Docker!", e o segundo, a versão do Compose (v2 ou mais nova).

## 5. Primeira subida

Siga a seção **"Como rodar"** do [README.md](README.md). Na primeira vez, o serviço `baixar-modelos` baixa os
dois modelos (cerca de 2,5 GB, precisa de internet); depois disso, tudo funciona sem internet. Acompanhe com:

```powershell
wsl -d Ubuntu -- docker compose logs -f baixar-modelos
```

Quando ele terminar, `wsl -d Ubuntu -- docker compose ps -a` mostra `baixar-modelos` como **Exited (0)**.

---

## No dia a dia

**O WSL desliga sozinho** alguns minutos depois que nenhuma janela ou comando o usa, e os containers param junto.
Numa apresentação, deixe uma janela aberta com `wsl -d Ubuntu` para ele continuar ligado. Depois que ele religar,
suba de novo com `docker compose up -d`.

**O modelo demora na primeira vez:** a primeira análise depois de subir carrega o modelo na memória (20 a 40 s a
mais). Ele fica carregado por 30 minutos. Antes de uma apresentação, rode uma validação de aquecimento.

**Liberar a memória (sumir com o `vmmem`):** pare os containers e rode `wsl --shutdown`. Nada se perde: banco,
modelos e containers ficam no disco.

## Problemas comuns

| Sintoma | Causa e solução |
|---|---|
| `'docker' não é reconhecido como um comando` | Normal: o Docker está no Ubuntu. Use `wsl -d Ubuntu -- docker ...` ou entre com `wsl -d Ubuntu`. |
| Qualquer comando `wsl` fica parado e não responde | O serviço do WSL travou. Num PowerShell **como administrador**: `taskkill /F /IM wslservice.exe`, depois `wsl -d Ubuntu -- echo ok`. Se não resolver, reinicie o computador. |
| Container do Ollama reiniciando ou análise que nunca termina | Falta de memória: aumente `memory` no `.wslconfig` (e rode `wsl --shutdown`) ou reduza os `mem_limit`. |
| `port is already allocated` ao subir | Outro programa já usa a porta 8091, 5434 ou 11436. Feche-o ou troque a porta no `docker-compose.yml`. |
| `baixar-modelos` terminou com erro | Sem internet na primeira subida. Conecte e rode `docker compose up -d` de novo. |
| Windows muito lento durante a análise | O WSL está usando memória demais para esta máquina: reduza `memory` no `.wslconfig`. |
| Nada responde depois de um tempo parado | O WSL desligou sozinho. Rode `docker compose up -d` na pasta do projeto. |

## Máquina com placa de vídeo (ainda não testado)

Os passos acima valem também para uma máquina com GPU. O que muda (driver, NVIDIA Container Toolkit, `gpus: all` no
`docker-compose.yml`, troca do modelo), qual placa e qual modelo escolher, e os desafios estão no
[README.md, seção "Usar com placa de vídeo"](README.md#usar-com-placa-de-vídeo-gpu).
