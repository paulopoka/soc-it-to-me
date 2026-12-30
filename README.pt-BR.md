# SOC It To Me

[English](README.md) | **Português**

![Wazuh](https://img.shields.io/badge/SIEM-Wazuh%205.0-005792) ![Sysmon](https://img.shields.io/badge/Telemetria-Sysmon-5c2d91) ![VirtualBox](https://img.shields.io/badge/Virtualiza%C3%A7%C3%A3o-VirtualBox-183a61) ![Kali](https://img.shields.io/badge/Ataque-Kali%20%7C%20Hydra-367588) ![MITRE](https://img.shields.io/badge/MITRE%20ATT%26CK-T1110-b22222)

Laboratório de SOC em casa: detecção de força bruta com Wazuh.

> **Status:** Stage 1 (laboratório isolado) concluído. Stage 2 concluído: servidor Wazuh, agente do Windows, Sysmon, ataque de força bruta com Hydra e detecção confirmada (MITRE ATT&CK T1110). O Stage 3 não foi iniciado.

## Objetivo

Montar um pequeno Security Operations Center isolado, onde posso atacar uma máquina, coletar os logs e detectar o ataque.

## Habilidades demonstradas

- **Administração de SIEM:** instalação e operação do Wazuh 5.0 (manager, indexer e dashboard).
- **Análise de logs do Windows:** leitura de eventos de segurança (Event ID 4625) e enriquecimento com Sysmon.
- **MITRE ATT&CK:** mapeamento de telemetria real a técnicas (T1110 Brute Force, T1078 Valid Accounts).
- **Segurança de rede:** segmentação e isolamento do ambiente (rede host-only, sem internet).
- **Simulação de ataque:** reconhecimento com Nmap e força bruta com Hydra contra RDP.
- **Python para análise de logs:** script que lê o export do Wazuh e conta as contas atacadas.
- **Troubleshooting metódico:** diagnóstico de rede camada por camada (ver [Investigação](#investigação-o-host-não-alcançava-as-vms)).

## Índice

- [Objetivo](#objetivo)
- [Habilidades demonstradas](#habilidades-demonstradas)
- [Roteiro](#roteiro)
- [Arquitetura](#arquitetura)
- [Como montei](#como-montei)
- [Teste de isolamento](#teste-de-isolamento)
- [Stage 2: servidor Wazuh](#stage-2-servidor-wazuh)
- [Stage 2: agente do Windows](#stage-2-agente-do-windows)
- [Stage 2: Sysmon](#stage-2-sysmon)
- [Stage 2: ataque de força bruta e detecção](#stage-2-ataque-de-força-bruta-e-detecção-mitre-attck-t1110)
- [Problemas e soluções](#problemas-e-soluções)

## Roteiro

| Stage | Escopo | Status |
|---|---|---|
| 1 | Laboratório isolado com 3 máquinas virtuais | Concluído |
| 2 | Wazuh SIEM + Sysmon + uma detecção comprovada (força bruta, MITRE ATT&CK T1110) | Concluído |
| 3 | Automação de SOC (Shuffle, TheHive, VirusTotal) | Planejado |

## Arquitetura

![Arquitetura planejada](images/soc-lab-diagrama.png)

*Desenho final planejado. O ataque, o envio de logs e o alerta mostrados aqui fazem parte do Stage 2.*

| VM | Função | IP (host-only) |
|---|---|---|
| Ubuntu Server | Servidor SIEM (Wazuh 5.0, all-in-one) | 192.168.56.101 |
| Windows 10 Pro | Alvo (agente Wazuh + Sysmon) | 192.168.56.103 |
| Kali Linux | Atacante | 192.168.56.102 |

## Como montei

1. **Virtualizador:** instalei o Oracle VirtualBox em um host Windows.
2. **Ubuntu Server:** só linha de comando, como é comum em servidores.
3. **Windows 10 Pro** (build 10.0.19045): escolhido no lugar do Home porque pode funcionar como servidor RDP, necessário para o ataque do Stage 2. Usa conta local com senha propositalmente fraca, apenas por ser um alvo descartável e isolado.
4. **Kali Linux:** importei a imagem oficial pronta para VirtualBox, sem precisar instalar.
5. **Rede:** configurei as três VMs com **Host-only Adapter** (192.168.56.0/24).

## Teste de isolamento

| Teste | Esperado | Resultado |
|---|---|---|
| `ping 192.168.56.101` a partir do Windows e do Kali | Resposta | 4/4 recebidos, 0% de perda nos dois |
| `ping 8.8.8.8` a partir de cada uma das 3 VMs | Falhar | Sem resposta nas 3 |

Limite do teste: ele prova que as VMs não têm rota para a internet. O acesso ao computador host por essa rede não fez parte do teste (veja Problemas e soluções).

![Ping do Kali confirmando isolamento](images/ping-kali.png)

*Resultado idêntico (4/4 recebidos, sem rota para a internet) nas três VMs; aqui o print do Kali como exemplo.*

## Stage 2: servidor Wazuh

Wazuh 5.0 instalado no modo all-in-one (manager, indexer e dashboard na mesma VM).

| Item | Valor |
|---|---|
| SO | Ubuntu Server 26.04.1 LTS |
| Recursos | 8 GB de RAM, 4 vCPUs, disco de 60 GB (o volume LVM raiz foi estendido para usar o disco todo) |
| Instalação | `curl -sO https://packages.wazuh.com/production/5.x/installation-assistant/wazuh-install-5.0.0.sh && sudo bash ./wazuh-install-5.0.0.sh -a -id` |
| Verificação | `wazuh-manager`, `wazuh-indexer` e `wazuh-dashboard` em `active (running)` |
| Acesso | `https://192.168.56.101` a partir do host, pela rede host-only |

A placa NAT da VM ficou ligada só durante a instalação (download dos pacotes) e foi desligada de novo, então o laboratório está isolado. O dashboard abre com a NAT desativada.

![Dashboard do Wazuh](images/wazuh-dashboard.png)

*Dashboard do Wazuh após o primeiro login. Ainda não há agentes registrados, o que é esperado: o agente do Windows vem em seguida.*

## Stage 2: agente do Windows

A VM Windows não tem acesso à internet (de propósito), então o instalador do agente chega até ela pela VM Ubuntu:

1. No host: baixar o `.msi` do agente Wazuh (a página *Deploy new agent* do dashboard gera o comando exato e um token de inscrição).
2. Copiar para a VM Ubuntu com `scp`.
3. No Ubuntu: servir a pasta com `python3 -m http.server 8000`.
4. No Windows: baixar de `http://192.168.56.101:8000/` e instalar com `msiexec` (nome do agente `windows-alvo`, manager `192.168.56.101`), depois `NET START Wazuh`.

O token de inscrição é criado no dashboard (validade padrão: 1 dia) e não fica guardado neste repositório. Os arquivos temporários no Ubuntu foram apagados depois.

![Agente ativo no dashboard](images/wazuh-agente-ativo.png)

*Endpoints summary: o agente `windows-alvo` (192.168.56.103, Windows 10 Pro, versão 5.0.0) está ativo.*

![Overview do Wazuh com um agente](images/wazuh-dashboard-1-agente.png)

*O Overview agora mostra "1 of 1 agents active". Os primeiros painéis já se preenchem com dados do Windows (avaliação de configuração, monitoramento de integridade de arquivos).*

## Stage 2: Sysmon

O Sysmon acrescenta aos logs do Windows eventos detalhados de processos, rede e DNS. Instalei com a configuração da comunidade do SwiftOnSecurity, entregue do mesmo jeito que o agente (host, `scp`, `http.server`, Windows).

Por padrão o agente Wazuh lê só os canais Application, Security e System, então adicionei o canal do Sysmon ao `ossec.conf` do agente (`C:\Program Files (x86)\ossec-agent\ossec.conf`) e reiniciei o agente:

```xml
<localfile>
  <location>Microsoft-Windows-Sysmon/Operational</location>
  <log_format>eventchannel</log_format>
</localfile>
```

**Verificação 1, no Windows:** depois de abrir o Bloco de Notas, `Get-WinEvent -LogName Microsoft-Windows-Sysmon/Operational -MaxEvents 3` retorna eventos do Sysmon: ID 1 (criação de processo) e ID 22 (consulta DNS).

![Eventos do Sysmon no Windows](images/sysmon-eventos-windows.png)

**Verificação 2, no Wazuh:** a página Threat Hunting mostra achados gerados pelos eventos do Sysmon, mapeados para o MITRE ATT&CK (Account Discovery, Create or Modify System Process). Todos de severidade baixa. Dois vêm da própria instalação do Sysmon. Os outros dois são execuções do `net.exe` pela conta SYSTEM que eu não iniciei e não investiguei mais a fundo; nenhum é ataque.

![Achados do Sysmon](images/wazuh-sysmon-findings.png)

![Principais regras e técnicas MITRE](images/wazuh-sysmon-regras-mitre.png)

## Stage 2: ataque de força bruta e detecção (MITRE ATT&CK T1110)

Com o servidor, o agente e o Sysmon funcionando, o passo final do Stage 2 foi gerar um ataque real contra o Windows e confirmar que o Wazuh detecta e classifica corretamente.

**1. Preparação do alvo (Windows):**

- Criada uma conta de teste isolada, só para ser atacada (evita arriscar a conta real): `net user testuser Teste@123 /add`.
- Confirmado que o Remote Desktop (RDP, porta 3389) já estava habilitado em Configurações → Sistema → Área de Trabalho Remota.

![Conta de teste criada](images/ataque-usuario-teste.png)

![RDP habilitado](images/ataque-rdp-habilitado.png)

**2. Reconhecimento (Kali):**

- `nmap -n -p 3389 192.168.56.103` confirmou a porta 3389 aberta no alvo (o `-n` evita um bug do Nmap com resolução de DNS nesse ambiente).

**3. Ataque de força bruta (Kali):**

- Wordlist simples criada com `echo -e "123456\nsenha123\nTeste@123\nadmin123" > ~/senhas.txt`.
- Ataque disparado com Hydra: `hydra -l testuser -P ~/senhas.txt rdp://192.168.56.103 -V`.
- O Hydra encontrou a senha correta (`Teste@123`) e gerou várias tentativas de logon contra a conta `testuser`, todas vindas do IP do Kali (`192.168.56.102`).

**4. Detecção no Wazuh (técnica MITRE ATT&CK T1110 — Brute Force):**

O painel Threat Hunting do Wazuh agrupou as tentativas de logon falho e classificou o padrão automaticamente como força bruta:

![Eventos de força bruta detectados](images/wazuh-brute-force-eventos.png)

*7 eventos da regra "Logon failed - testuser", todos do agente `windows-alvo`.*

![Detalhe de um evento](images/wazuh-brute-force-evento-detalhe.png)

*Detalhe de um dos eventos: `event.code: 4625` (logon falho do Windows), `source.ip: 192.168.56.102` (o Kali), `related.user: testuser`.*

![Classificação MITRE ATT&CK](images/wazuh-brute-force-mitre.png)

*O Wazuh mapeou o ataque automaticamente para `wazuh.rule.mitre.technique.id: T1110` (Brute Force) e `T1078` (Valid Accounts), com as táticas Initial Access, Persistence, Privilege Escalation e Credential Access.*

**Por que isso vira T1110?** Cada falha de logon do Windows gera um Event ID 4625. Uma falha isolada é ruído normal; o que caracteriza força bruta é o *padrão*: várias 4625 contra a mesma conta, da mesma origem, num intervalo curto. A regra do Wazuh que dispara ("Logon failed - testuser") já traz o mapeamento MITRE embutido, então a técnica T1110 apareceu sem eu precisar escrever nenhuma regra customizada — a detecção veio pronta na instalação padrão.

**Resultado (números):** 4 senhas testadas pelo Hydra → **7 eventos 4625** correlacionados no Wazuh → classificados automaticamente como **T1110 (Brute Force)** e **T1078 (Valid Accounts)**, com origem corretamente atribuída ao Kali (`192.168.56.102`) e alvo `windows-alvo`. Objetivo do Stage 2 alcançado: um ataque real coletado pelo agente, processado pelo manager e exibido no dashboard, já mapeado para a técnica certa.

### Analisando os logs com Python

Para não depender só do dashboard, escrevi um script que lê o export do Wazuh e conta quais contas foram alvo de logon falho (Event ID 4625). O código está em [`scripts/analisa_logs.py`](scripts/analisa_logs.py) e o export de exemplo em [`scripts/export.csv`](scripts/export.csv).

```
python analisa_logs.py export.csv
```

![Script Python contando as tentativas por conta](images/analise-python-logs.png)

*O resultado bate com o dashboard: 7 tentativas contra `testuser`. O script também lê JSON e texto livre e aceita `--por-ip` (origem) e `--min N` (filtro).*

### Triagem do alerta (visão de analista)

Montar a detecção é metade do trabalho de SOC; a outra metade é saber o que fazer quando o alerta chega. Como eu trataria esse alerta no dia a dia:

| Pergunta | Resposta neste caso |
|---|---|
| **O que o alerta indica?** | Várias falhas de logon (4625) contra `testuser`, da mesma origem, em segundos — padrão clássico de força bruta (T1110). |
| **É verdadeiro positivo?** | Sim. Origem `192.168.56.102` (Kali), não uma estação legítima; volume e cadência não condizem com erro de digitação de usuário. |
| **O ataque teve sucesso?** | Verificar se houve um **4624 (logon bem-sucedido)** de `testuser` vindo do mesmo IP logo após as falhas. Se sim, a conta foi comprometida (viraria T1078 confirmado). |
| **Qual seria a resposta?** | Bloquear o IP de origem no firewall, desabilitar/resetar a conta `testuser`, e checar logs de outros hosts para o mesmo IP (sinal de movimento lateral). |
| **Como prevenir?** | Política de bloqueio de conta após N tentativas, MFA no RDP (ou RDP atrás de VPN), e nunca expor 3389 à rede aberta. |

## Problemas e soluções

| Problema | Causa | Solução |
|---|---|---|
| O antivírus acusou o download do Kali | O Kali traz ferramentas de teste de invasão, um falso positivo comum | Confirmei que veio do site oficial antes de liberar |
| Stage 2: o computador host não alcançava a VM Ubuntu pela rede host-only | Driver da rede host-only do VirtualBox corrompido no Windows | Reinstalei o VirtualBox e recriei o adaptador host-only (investigação completa abaixo) |
| O `ssh` recusou a conexão após reiniciar | O serviço SSH não estava rodando (o Ubuntu o inicia sob demanda) | `sudo systemctl enable --now ssh` |

<details>
<summary><strong>Investigação completa: o host não alcançava as VMs</strong> (clique para expandir — 10 hipóteses testadas em ordem)</summary>

**Sintoma.** No Windows host, `ping 192.168.56.101` e `ssh` para a VM Ubuntu davam timeout e, depois, "host de destino inacessível". Na VM, `ping 192.168.56.1` (o host) tinha 100% de perda. As VMs continuavam se alcançando, e a placa NAT da VM chegava à internet.

**O que verifiquei, em ordem:**

| # | Hipótese | Teste | Resultado |
|---|---|---|---|
| 1 | VM ligada na rede host-only errada | Configurações da VM, Rede, Adaptador 1: tipo, nome do adaptador, lista de adaptadores host-only | Correto: só existe um adaptador host-only e a VM usa ele |
| 2 | Cabo virtual desconectado | Conferi "Cabo Conectado", desconectei e reconectei | Já estava conectado, sem mudança |
| 3 | Adaptador do host travado | Desabilitei e habilitei o "Ethernet 2" no Windows | Sem mudança |
| 4 | IP errado no host | `ipconfig`, `Get-NetIPAddress`, `VBoxManage list hostonlyifs` | Correto: 192.168.56.1/24 |
| 5 | Firewall do Windows | Desliguei todos os perfis para um teste e liguei de volta | Continuou falhando, então não era o firewall |
| 6 | Os pacotes chegam na VM? | `sudo tcpdump -ni enp0s3 icmp or arp` na VM enquanto pingava do host | Nada de 192.168.56.1 chegou. Só apareceu o servidor DHCP do VirtualBox (192.168.56.100) |
| 7 | Rota ausente no Windows | `Get-NetRoute`, `Find-NetRoute` | A rota 192.168.56.0/24 existia no "Ethernet 2" |
| 8 | O ping sai pelo adaptador certo? | `ping -S 192.168.56.1 192.168.56.101` | O próprio host respondeu "host de destino inacessível": os pedidos ARP dele nunca tinham resposta |
| 9 | Filtro de VPN no adaptador | `Get-NetAdapterBinding` mostrou "ExpressVPN Packet Filter" ativo; desativei e depois parei o serviço da VPN | Sem mudança, então não era a VPN |
| 10 | Driver de rede do VirtualBox corrompido | Repair do VirtualBox | Depois do Repair o adaptador sumiu e `VBoxManage hostonlyif create` falhou com "Could not find Host Interface Networking driver" |

**Conclusão.** IPs, rota, firewall e configurações da VM estavam corretos, e os pacotes morriam entre o adaptador do Windows e o VirtualBox. Sobrava o próprio driver host-only. O Repair confirmou: o driver estava faltando.

**Solução.** Desinstalei o VirtualBox, reiniciei, reinstalei com "VirtualBox Host-Only Networking" marcado, recriei o adaptador host-only com 192.168.56.1/24 e religuei o Adaptador 1 das três VMs. Resultado: `ping 192.168.56.101` a partir do host, 4/4 respostas. As VMs e os discos não foram afetados.

**Contorno usado durante a investigação.** Redirecionamento de porta NAT na segunda placa da VM Ubuntu: `127.0.0.1:2222` do host para a porta 22 (SSH) e `127.0.0.1:8443` para a porta 443 (dashboard do Wazuh). Não é mais necessário.

</details>

### Decisão de rede

O instalador do Wazuh precisa baixar pacotes, por isso a VM Ubuntu tem uma segunda placa NAT que fica ligada **somente durante a instalação**. Depois ela é desligada para restaurar o isolamento comprovado acima. As VMs Windows e Kali ficam só em host-only o tempo todo.

> Tudo aqui roda nas minhas próprias máquinas virtuais. Não use essas técnicas em sistemas que não são seus ou que você não tem permissão para testar.
