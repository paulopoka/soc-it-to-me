# SOC It To Me

**English** | [Português](README.pt-BR.md)

SOC home lab: brute-force detection with Wazuh.

> **Status:** Stage 1 (isolated lab) built and isolation-tested. Stages 2 and 3 are not implemented yet.

## Goal

Build a small, isolated Security Operations Center lab where I can attack a machine, collect its logs and detect the attack.

## Roadmap

| Stage | Scope | Status |
|---|---|---|
| 1 | Isolated lab with 3 virtual machines | Built, documentation in progress |
| 2 | Wazuh SIEM + Sysmon + one proven detection (brute force, MITRE ATT&CK T1110) | Planned |
| 3 | SOC automation (Shuffle, TheHive, VirusTotal) | Planned |

## Architecture

![Target architecture](images/soc-lab-diagrama.png)

*Target design (labels in Portuguese). The attack, log shipping and alert shown here belong to Stage 2.*

| VM | Role | IP (host-only) |
|---|---|---|
| Ubuntu Server | SIEM server (Wazuh, Stage 2) | 192.168.56.101 |
| Windows 10 Pro | Target | 192.168.56.103 |
| Kali Linux | Attacker | 192.168.56.102 |

## How I built it

1. **Hypervisor:** installed Oracle VirtualBox on a Windows host.
2. **Ubuntu Server:** command line only, as usual for a server.
3. **Windows 10 Pro** (build 10.0.19045): chosen over Home because it can act as an RDP server, which I need for the Stage 2 attack. It uses a local account with a deliberately weak password, only because it is a disposable, isolated target.
4. **Kali Linux:** imported the official pre-built VirtualBox image, so no installation was needed.
5. **Network:** set all three VMs to a **Host-only Adapter** (192.168.56.0/24).

## Isolation test

| Test | Expected | Result |
|---|---|---|
| `ping 192.168.56.101` from Windows and Kali | Reply | 4/4 received, 0% loss on both |
| `ping 8.8.8.8` from each of the 3 VMs | Fail | No reply on any of the 3 |

Scope of this test: a host-only network still lets the host computer talk to the VMs. I have not yet tested whether the VMs can reach my home router.

**Windows**

![Windows](images/ping-windows.png)

**Kali**

![Kali](images/ping-kali.png)

**Ubuntu**

![Ubuntu](images/ping-ubuntu.png)

## Problems and fixes

| Problem | Cause | Fix |
|---|---|---|
| Antivirus flagged the Kali download | Kali ships with penetration testing tools, a common false positive | Confirmed it came from the official site before allowing it |

> Everything here runs on my own virtual machines. Do not use these techniques on systems you do not own or have permission to test.
