# SOC It To Me

[English](README.md) | **Português**

Laboratório de SOC em casa: detecção de força bruta com Wazuh.

> **Status:** Stage 1 (laboratório isolado) concluído. Stage 2 em andamento: servidor Wazuh, agente do Windows e Sysmon funcionando e enviando eventos. O ataque com Hydra e a detecção de força bruta são os próximos passos. O Stage 3 não foi iniciado.

## Objetivo

Montar um pequeno Security Operations Center isolado, onde posso atacar uma máquina, coletar os logs e detectar o ataque.

## Roteiro

| Stage | Escopo | Status |
|---|---|---|
| 1 | Laboratório isolado com 3 máquinas virtuais | Montado, documentação em andamento |
| 2 | Wazuh SIEM + Sysmon + uma detecção comprovada (força bruta, MITRE ATT&CK T1110) | Em andamento: servidor, agente e Sysmon funcionando; ataque e detecção a seguir |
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

**Windows**

![Windows](images/ping-windows.png)

**Kali**

![Kali](images/ping-kali.png)

**Ubuntu**

![Ubuntu](images/ping-ubuntu.png)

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

![Serviço do agente Wazuh iniciado](images/agente-windows-iniciado.png)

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

### Fluxo dos dados

![Fluxo de dados do Wazuh](images/wazuh-fluxo.png)

*O agente envia os eventos ao manager, que aplica as regras; o indexer guarda e o dashboard mostra. A seta tracejada (ataque) é o próximo passo.*

## Problemas e soluções

| Problema | Causa | Solução |
|---|---|---|
| O antivírus acusou o download do Kali | O Kali traz ferramentas de teste de invasão, um falso positivo comum | Confirmei que veio do site oficial antes de liberar |
| Stage 2: o computador host não alcançava a VM Ubuntu pela rede host-only | Driver da rede host-only do VirtualBox corrompido no Windows | Reinstalei o VirtualBox e recriei o adaptador host-only (investigação completa abaixo) |
| O `ssh` recusou a conexão após reiniciar | O serviço SSH não estava rodando (o Ubuntu o inicia sob demanda) | `sudo systemctl enable --now ssh` |

### Investigação: o host não alcançava as VMs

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

### Decisão de rede

O instalador do Wazuh precisa baixar pacotes, por isso a VM Ubuntu tem uma segunda placa NAT que fica ligada **somente durante a instalação**. Depois ela é desligada para restaurar o isolamento comprovado acima. As VMs Windows e Kali ficam só em host-only o tempo todo.

> Tudo aqui roda nas minhas próprias máquinas virtuais. Não use essas técnicas em sistemas que não são seus ou que você não tem permissão para testar.
