# SOC It To Me

[English](README.md) | **Português**

Laboratório de SOC em casa: detecção de força bruta com Wazuh.

> **Status:** Stage 1 (laboratório isolado) montado e com isolamento testado. Os Stages 2 e 3 ainda não foram implementados.

## Objetivo

Montar um pequeno Security Operations Center isolado, onde posso atacar uma máquina, coletar os logs e detectar o ataque.

## Roteiro

| Stage | Escopo | Status |
|---|---|---|
| 1 | Laboratório isolado com 3 máquinas virtuais | Montado, documentação em andamento |
| 2 | Wazuh SIEM + Sysmon + uma detecção comprovada (força bruta, MITRE ATT&CK T1110) | Planejado |
| 3 | Automação de SOC (Shuffle, TheHive, VirusTotal) | Planejado |

## Arquitetura

![Arquitetura planejada](images/soc-lab-diagrama.png)

*Desenho final planejado. O ataque, o envio de logs e o alerta mostrados aqui fazem parte do Stage 2.*

| VM | Função | IP (host-only) |
|---|---|---|
| Ubuntu Server | Servidor SIEM (Wazuh, Stage 2) | 192.168.56.101 |
| Windows 10 Pro | Alvo | 192.168.56.103 |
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

Limite do teste: em uma rede host-only, o computador host ainda conversa com as VMs. Ainda não testei se as VMs alcançam o roteador de casa.

**Windows**

![Windows](images/ping-windows.png)

**Kali**

![Kali](images/ping-kali.png)

**Ubuntu**

![Ubuntu](images/ping-ubuntu.png)

## Problemas e soluções

| Problema | Causa | Solução |
|---|---|---|
| O antivírus acusou o download do Kali | O Kali traz ferramentas de teste de invasão, um falso positivo comum | Confirmei que veio do site oficial antes de liberar |

> Tudo aqui roda nas minhas próprias máquinas virtuais. Não use essas técnicas em sistemas que não são seus ou que você não tem permissão para testar.
