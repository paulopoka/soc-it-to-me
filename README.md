# SOC It To Me

**English** | [Português](README.pt-BR.md)

![Wazuh](https://img.shields.io/badge/SIEM-Wazuh%205.0-005792) ![Sysmon](https://img.shields.io/badge/Telemetry-Sysmon-5c2d91) ![VirtualBox](https://img.shields.io/badge/Virtualization-VirtualBox-183a61) ![Kali](https://img.shields.io/badge/Attack-Kali%20%7C%20Hydra-367588) ![MITRE](https://img.shields.io/badge/MITRE%20ATT%26CK-T1110-b22222)

SOC home lab: brute-force detection with Wazuh.

> **Status:** Stage 1 (isolated lab) done. Stage 2 done: Wazuh server, Windows agent, Sysmon, a Hydra brute-force attack and confirmed detection (MITRE ATT&CK T1110). Stage 3 is not started.

## Goal

Build a small, isolated Security Operations Center lab where I can attack a machine, collect its logs and detect the attack.

## Skills demonstrated

- **SIEM administration:** installing and operating Wazuh 5.0 (manager, indexer and dashboard).
- **Windows log analysis:** reading security events (Event ID 4625) and enriching them with Sysmon.
- **MITRE ATT&CK:** mapping real telemetry to techniques (T1110 Brute Force, T1078 Valid Accounts).
- **Network security:** segmentation and isolation of the environment (host-only network, no internet).
- **Attack simulation:** reconnaissance with Nmap and brute force with Hydra against RDP.
- **Python for log analysis:** script that parses the Wazuh export and counts targeted accounts.
- **Methodical troubleshooting:** layer-by-layer network diagnosis (see [Investigation](#investigation-host-could-not-reach-the-vms)).

## Table of contents

- [Goal](#goal)
- [Skills demonstrated](#skills-demonstrated)
- [Roadmap](#roadmap)
- [Architecture](#architecture)
- [How I built it](#how-i-built-it)
- [Isolation test](#isolation-test)
- [Stage 2: Wazuh server](#stage-2-wazuh-server)
- [Stage 2: Windows agent](#stage-2-windows-agent)
- [Stage 2: Sysmon](#stage-2-sysmon)
- [Stage 2: brute-force attack and detection](#stage-2-brute-force-attack-and-detection-mitre-attck-t1110)
- [Problems and fixes](#problems-and-fixes)

## Roadmap

| Stage | Scope | Status |
|---|---|---|
| 1 | Isolated lab with 3 virtual machines | Done |
| 2 | Wazuh SIEM + Sysmon + one proven detection (brute force, MITRE ATT&CK T1110) | Done |
| 3 | SOC automation (Shuffle, TheHive, VirusTotal) | Planned |

## Architecture

![Target architecture](images/soc-lab-diagrama-en.png)

*Target design. The attack, log shipping and alert shown here belong to Stage 2.*

| VM | Role | IP (host-only) |
|---|---|---|
| Ubuntu Server | SIEM server (Wazuh 5.0, all-in-one) | 192.168.56.101 |
| Windows 10 Pro | Target (Wazuh agent + Sysmon) | 192.168.56.103 |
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

Scope of this test: it proves the VMs have no route to the internet. Reaching the host computer over this network was not part of the test (see Problems and fixes).

![Kali ping confirming isolation](images/ping-kali.png)

*Same result (4/4 received, no route to the internet) on all three VMs; the Kali screenshot shown here as an example.*

## Stage 2: Wazuh server

Wazuh 5.0 installed in all-in-one mode (manager, indexer and dashboard on the same VM).

| Item | Value |
|---|---|
| OS | Ubuntu Server 26.04.1 LTS |
| Resources | 8 GB RAM, 4 vCPUs, 60 GB disk (the LVM root volume was extended to use the whole disk) |
| Install | `curl -sO https://packages.wazuh.com/production/5.x/installation-assistant/wazuh-install-5.0.0.sh && sudo bash ./wazuh-install-5.0.0.sh -a -id` |
| Check | `wazuh-manager`, `wazuh-indexer` and `wazuh-dashboard` all `active (running)` |
| Access | `https://192.168.56.101` from the host, over the host-only network |

The VM's NAT adapter was on only for the installation (package download) and is off again, so the lab is isolated. The dashboard opens with the NAT adapter disabled.

![Wazuh dashboard](images/wazuh-dashboard.png)

*Wazuh dashboard after the first login. No agents are registered yet, which is expected: the Windows agent comes next.*

## Stage 2: Windows agent

The Windows VM has no internet access (on purpose), so the agent installer reaches it through the Ubuntu VM:

1. On the host: download the Wazuh agent `.msi` (the dashboard's *Deploy new agent* page generates the exact command and an enrollment token).
2. Copy it to the Ubuntu VM with `scp`.
3. On Ubuntu: serve the folder with `python3 -m http.server 8000`.
4. On Windows: download it from `http://192.168.56.101:8000/` and install it with `msiexec` (agent name `windows-alvo`, manager `192.168.56.101`), then `NET START Wazuh`.

The enrollment token is created in the dashboard (default lifetime: 1 day) and is not stored in this repository. The temporary files on Ubuntu were deleted afterwards.

![Agent active in the dashboard](images/wazuh-agente-ativo.png)

*Endpoints summary: agent `windows-alvo` (192.168.56.103, Windows 10 Pro, version 5.0.0) is active.*

![Wazuh overview with one agent](images/wazuh-dashboard-1-agente.png)

*Overview now reports "1 of 1 agents active". The first panels already fill in with Windows data (configuration assessment, file integrity monitoring).*

## Stage 2: Sysmon

Sysmon adds detailed process, network and DNS events to the Windows logs. I installed it with the community configuration from SwiftOnSecurity, delivered the same way as the agent (host, `scp`, `http.server`, Windows).

The Wazuh agent only reads the Application, Security and System channels by default, so I added the Sysmon channel to the agent's `ossec.conf` (`C:\Program Files (x86)\ossec-agent\ossec.conf`) and restarted the agent:

```xml
<localfile>
  <location>Microsoft-Windows-Sysmon/Operational</location>
  <log_format>eventchannel</log_format>
</localfile>
```

**Check 1, on Windows:** after opening Notepad, `Get-WinEvent -LogName Microsoft-Windows-Sysmon/Operational -MaxEvents 3` returns Sysmon events: ID 1 (process create) and ID 22 (DNS query).

![Sysmon events on Windows](images/sysmon-eventos-windows.png)

**Check 2, in Wazuh:** the Threat Hunting page shows findings from the Sysmon events, mapped to MITRE ATT&CK (Account Discovery, Create or Modify System Process). All are low severity. Two come from the Sysmon installation itself. The other two are `net.exe` runs by the SYSTEM account that I did not start and did not investigate further; none is an attack.

![Sysmon findings](images/wazuh-sysmon-findings.png)

![Top rules and MITRE techniques](images/wazuh-sysmon-regras-mitre.png)

## Stage 2: brute-force attack and detection (MITRE ATT&CK T1110)

With the server, the agent and Sysmon all working, the final step of Stage 2 was to run a real attack against the Windows VM and confirm Wazuh detects and classifies it correctly.

**1. Target setup (Windows):**

- Created an isolated test account, used only as the attack target (so the real account was never at risk): `net user testuser Teste@123 /add`.
- Confirmed Remote Desktop (RDP, port 3389) was already enabled in Settings → System → Remote Desktop.

![Test account created](images/ataque-usuario-teste.png)

![RDP enabled](images/ataque-rdp-habilitado.png)

**2. Recon (Kali):**

- `nmap -n -p 3389 192.168.56.103` confirmed port 3389 open on the target (`-n` skips DNS resolution to avoid a Nmap bug in this environment).

**3. Brute-force attack (Kali):**

- Built a small wordlist with `echo -e "123456\nsenha123\nTeste@123\nadmin123" > ~/senhas.txt`.
- Launched the attack with Hydra: `hydra -l testuser -P ~/senhas.txt rdp://192.168.56.103 -V`.
- Hydra found the correct password (`Teste@123`) and generated several logon attempts against the `testuser` account, all from the Kali IP (`192.168.56.102`).

**4. Detection in Wazuh (MITRE ATT&CK technique T1110 — Brute Force):**

Wazuh's Threat Hunting module grouped the failed logon attempts and automatically classified the pattern as brute force:

![Brute-force events detected](images/wazuh-brute-force-eventos.png)

*7 events from the "Logon failed - testuser" rule, all from agent `windows-alvo`.*

![Event detail](images/wazuh-brute-force-evento-detalhe.png)

*Detail of one event: `event.code: 4625` (Windows failed logon), `source.ip: 192.168.56.102` (the Kali box), `related.user: testuser`.*

![MITRE ATT&CK classification](images/wazuh-brute-force-mitre.png)

*Wazuh automatically mapped the attack to `wazuh.rule.mitre.technique.id: T1110` (Brute Force) and `T1078` (Valid Accounts), with the Initial Access, Persistence, Privilege Escalation and Credential Access tactics.*

**Why does this become T1110?** Each failed Windows logon generates an Event ID 4625. A single failure is normal noise; what defines brute force is the *pattern*: several 4625s against the same account, from the same source, in a short window. The Wazuh rule that fires ("Logon failed - testuser") already carries the MITRE mapping, so technique T1110 showed up without me writing any custom rule — the detection came out of the box in the default installation.

**Result (numbers):** 4 passwords tried by Hydra → **7 correlated 4625 events** in Wazuh → automatically classified as **T1110 (Brute Force)** and **T1078 (Valid Accounts)**, with the source correctly attributed to Kali (`192.168.56.102`) and target `windows-alvo`. Stage 2 goal reached: a real attack collected by the agent, processed by the manager and shown on the dashboard, already mapped to the right technique.

### Analyzing the logs with Python

To avoid relying only on the dashboard, I wrote a script that reads the Wazuh export and counts which accounts were targeted by failed logons (Event ID 4625). The code is in [`scripts/analisa_logs.py`](scripts/analisa_logs.py) and the sample export in [`scripts/export.csv`](scripts/export.csv).

```
python analisa_logs.py export.csv
```

![Python script counting attempts per account](images/analise-python-logs.png)

*The result matches the dashboard: 7 attempts against `testuser`. The script also reads JSON and plain text, and supports `--por-ip` (source) and `--min N` (filter).*

### Alert triage (analyst view)

Building the detection is half of SOC work; the other half is knowing what to do when the alert fires. How I would handle this alert on the job:

| Question | Answer in this case |
|---|---|
| **What does the alert mean?** | Several failed logons (4625) against `testuser`, from the same source, within seconds — a classic brute-force pattern (T1110). |
| **Is it a true positive?** | Yes. Source `192.168.56.102` (Kali), not a legitimate workstation; the volume and cadence don't match a user mistyping a password. |
| **Did the attack succeed?** | Check for a **4624 (successful logon)** of `testuser` from the same IP right after the failures. If present, the account was compromised (confirmed T1078). |
| **What would the response be?** | Block the source IP at the firewall, disable/reset the `testuser` account, and check other hosts' logs for the same IP (sign of lateral movement). |
| **How to prevent it?** | Account lockout policy after N attempts, MFA on RDP (or RDP behind a VPN), and never expose 3389 to an open network. |

## Problems and fixes

| Problem | Cause | Fix |
|---|---|---|
| Antivirus flagged the Kali download | Kali ships with penetration testing tools, a common false positive | Confirmed it came from the official site before allowing it |
| Stage 2: the host computer could not reach the Ubuntu VM over the host-only network | Broken VirtualBox host-only network driver on Windows | Reinstalled VirtualBox and recreated the host-only adapter (full investigation below) |
| `ssh` refused the connection after a reboot | The SSH service was not running (Ubuntu starts it on demand) | `sudo systemctl enable --now ssh` |

<details>
<summary><strong>Full investigation: host could not reach the VMs</strong> (click to expand — 10 hypotheses tested in order)</summary>

**Symptom.** From the Windows host, `ping 192.168.56.101` and `ssh` to the Ubuntu VM timed out, later "destination host unreachable". From the VM, `ping 192.168.56.1` (the host) had 100% loss. The VMs still reached each other, and the VM's NAT adapter reached the internet.

**What I checked, in order:**

| # | Hypothesis | Test | Result |
|---|---|---|---|
| 1 | VM attached to the wrong host-only network | VM Settings, Network, Adapter 1: attachment, adapter name, list of host-only adapters | Correct: only one host-only adapter exists, and the VM uses it |
| 2 | Virtual cable disconnected | Checked "Cable Connected", then unplugged and replugged it | Already connected, no change |
| 3 | Host adapter stuck | Disabled and re-enabled "Ethernet 2" in Windows | No change |
| 4 | Wrong IP on the host | `ipconfig`, `Get-NetIPAddress`, `VBoxManage list hostonlyifs` | Correct: 192.168.56.1/24 |
| 5 | Windows Firewall | Turned all profiles off for one test, then back on | Still failed, so not the firewall |
| 6 | Do the packets reach the VM? | `sudo tcpdump -ni enp0s3 icmp or arp` on the VM while pinging from the host | Nothing from 192.168.56.1 arrived. Only VirtualBox's DHCP server (192.168.56.100) was seen |
| 7 | Missing route on Windows | `Get-NetRoute`, `Find-NetRoute` | The 192.168.56.0/24 route existed on "Ethernet 2" |
| 8 | Ping leaving through the right adapter? | `ping -S 192.168.56.1 192.168.56.101` | Host answered itself with "destination host unreachable": its ARP requests never got an answer |
| 9 | VPN filter on the adapter | `Get-NetAdapterBinding` showed "ExpressVPN Packet Filter" bound; disabled it, then stopped the VPN service | No change, so not the VPN |
| 10 | Broken VirtualBox network driver | VirtualBox Repair | After repair the adapter disappeared and `VBoxManage hostonlyif create` failed with "Could not find Host Interface Networking driver" |

**Conclusion.** IPs, route, firewall and VM settings were all correct, and the packets died between the Windows adapter and VirtualBox. That left the host-only driver itself. The Repair confirmed it: the driver was missing.

**Fix.** Uninstalled VirtualBox, rebooted, reinstalled it with "VirtualBox Host-Only Networking" selected, recreated the host-only adapter with 192.168.56.1/24 and reattached Adapter 1 of all three VMs. Result: `ping 192.168.56.101` from the host, 4/4 replies. The VMs and their disks were not affected.

**Workaround used while investigating.** NAT port forwarding on the Ubuntu VM's second adapter: host `127.0.0.1:2222` to guest port 22 for SSH, and `127.0.0.1:8443` to guest port 443 for the Wazuh dashboard. It is no longer needed.

</details>

### Network design decision

The Wazuh installer needs to download packages, so the Ubuntu VM has a second NAT adapter that is on **only during installation**. It is disabled afterwards to restore the isolation proven above. The Windows and Kali VMs stay host-only the whole time.

> Everything here runs on my own virtual machines. Do not use these techniques on systems you do not own or have permission to test.
