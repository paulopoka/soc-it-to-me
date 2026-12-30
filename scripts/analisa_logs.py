#!/usr/bin/env python3
"""
analisa_logs.py - mostra quais contas foram alvo de logon falho (Event ID 4625)
e quantas vezes, a partir de logs exportados (JSON/NDJSON, CSV ou texto).

Uso:
    python analisa_logs.py export.json
    python analisa_logs.py export.csv --min 3
    python analisa_logs.py eventos.txt --por-ip
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter

# Campos onde o nome da conta costuma aparecer (Wazuh / ECS / Windows)
USER_KEYS = ("related.user", "user.name", "data.win.eventdata.targetusername",
             "data.win.eventdata.targetusername", "targetusername", "user")
IP_KEYS = ("source.ip", "data.win.eventdata.ipaddress", "ipaddress", "srcip")
CODE_KEYS = ("event.code", "data.win.system.eventid", "eventid", "event_id")

# Regex para texto livre. Docs: https://docs.python.org/3/library/re.html
RE_USER = re.compile(
    r'(?:Account Name|TargetUserName|target_user|user(?:name)?)["\s:=]+([\w.$@\\-]+)',
    re.IGNORECASE)
RE_IP = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
RE_4625 = re.compile(r'\b4625\b')
RE_TITULO = re.compile(r'Logon failed\s*-\s*(\S+)', re.IGNORECASE)
IGNORAR = {"-", "", "n/a", "null", "none", "system"}


def achatar(obj, prefixo=""):
    """Transforma JSON aninhado em {'a.b.c': valor} (chaves em minúsculas)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from achatar(v, f"{prefixo}{k}.".lower() if isinstance(v, (dict, list)) else f"{prefixo}{k}".lower())
    elif isinstance(obj, list):
        for item in obj:
            yield from achatar(item, prefixo)
    else:
        yield prefixo.rstrip("."), obj


def primeiro(campos, chaves):
    for c in chaves:
        for k, v in campos.items():
            if k == c or k.endswith("." + c):
                if v not in (None, ""):
                    return str(v)
    return None


def processa_registro(reg, users, ips):
    campos = dict(achatar(reg)) if isinstance(reg, dict) else {k.lower(): v for k, v in reg.items()}
    codigo = primeiro(campos, CODE_KEYS)
    if codigo and codigo != "4625":
        return
    user = primeiro(campos, USER_KEYS)
    if not user:  # plano B: conta no título da regra ("Logon failed - testuser")
        titulo = primeiro(campos, ("wazuh.rule.title", "rule.description")) or ""
        m = RE_TITULO.search(titulo)
        user = m.group(1) if m else None
    if user and user.lower() not in IGNORAR:
        users[user] += 1
        ip = primeiro(campos, IP_KEYS)
        if ip and ip != "-":
            ips[(user, ip)] += 1


def ler_json(caminho, users, ips):
    with open(caminho, encoding="utf-8-sig") as f:
        texto = f.read()
    try:  # JSON único (lista ou objeto com hits)
        dados = json.loads(texto)
        if isinstance(dados, dict):
            dados = dados.get("hits", {}).get("hits", [dados])
        for reg in dados:
            processa_registro(reg.get("_source", reg), users, ips)
    except json.JSONDecodeError:  # NDJSON: um JSON por linha
        for linha in texto.splitlines():
            if linha.strip():
                processa_registro(json.loads(linha), users, ips)


def ler_csv(caminho, users, ips):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        for reg in csv.DictReader(f):
            processa_registro(reg, users, ips)


def ler_texto(caminho, users, ips):
    with open(caminho, encoding="utf-8", errors="replace") as f:
        for linha in f:
            if not RE_4625.search(linha):
                continue
            m = RE_USER.search(linha)
            if m and m.group(1).lower() not in IGNORAR:
                users[m.group(1)] += 1
                ip = RE_IP.search(linha)
                if ip:
                    ips[(m.group(1), ip.group())] += 1


def main():
    ap = argparse.ArgumentParser(description="Contas alvo de logon falho (4625).")
    ap.add_argument("arquivo")
    ap.add_argument("--min", type=int, default=1, help="mostrar só contas com >= N tentativas")
    ap.add_argument("--por-ip", action="store_true", help="detalhar origem (IP) por conta")
    args = ap.parse_args()

    users, ips = Counter(), Counter()
    ext = args.arquivo.lower().rsplit(".", 1)[-1]
    leitor = {"json": ler_json, "ndjson": ler_json, "csv": ler_csv}.get(ext, ler_texto)
    try:
        leitor(args.arquivo, users, ips)
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"Erro ao ler {args.arquivo}: {e}")

    if not users:
        sys.exit("Nenhum logon falho (4625) com conta identificada. Confira o formato do arquivo.")

    print(f"{'CONTA':<25} TENTATIVAS")
    print("-" * 36)
    for conta, n in users.most_common():
        if n >= args.min:
            print(f"{conta:<25} {n}")
            if args.por_ip:
                for (c, ip), qtd in ips.most_common():
                    if c == conta:
                        print(f"   └─ de {ip}: {qtd}")
    print(f"\nTotal: {sum(users.values())} eventos em {len(users)} conta(s).")


if __name__ == "__main__":
    main()
