#!/usr/bin/env python3
"""Riorganizza la inbox Gmail applicando regole di etichettatura/archiviazione configurabili."""

import argparse
import os
import sys

import yaml
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


def get_credentials(credentials_path, token_path):
    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w") as f:
            f.write(creds.to_json())
    return creds


def load_rules(config_path):
    with open(config_path) as f:
        config = yaml.safe_load(f)
    return config.get("rules", [])


def get_or_create_label(service, label_cache, name):
    if name in label_cache:
        return label_cache[name]
    labels = service.users().labels().list(userId="me").execute().get("labels", [])
    for label in labels:
        if label["name"] == name:
            label_cache[name] = label["id"]
            return label["id"]
    created = (
        service.users()
        .labels()
        .create(
            userId="me",
            body={
                "name": name,
                "labelListVisibility": "labelShow",
                "messageListVisibility": "show",
            },
        )
        .execute()
    )
    label_cache[name] = created["id"]
    return created["id"]


def list_message_ids(service, query, max_results):
    ids = []
    page_token = None
    while True:
        resp = (
            service.users()
            .messages()
            .list(userId="me", q=query, pageToken=page_token, maxResults=min(500, max_results - len(ids)))
            .execute()
        )
        ids.extend(m["id"] for m in resp.get("messages", []))
        page_token = resp.get("nextPageToken")
        if not page_token or len(ids) >= max_results:
            break
    return ids[:max_results]


def batch_modify(service, message_ids, add_label_ids, remove_label_ids):
    for i in range(0, len(message_ids), 1000):
        chunk = message_ids[i : i + 1000]
        service.users().messages().batchModify(
            userId="me",
            body={
                "ids": chunk,
                "addLabelIds": add_label_ids,
                "removeLabelIds": remove_label_ids,
            },
        ).execute()


def apply_rule(service, label_cache, rule, dry_run, max_results):
    query = rule["query"]
    message_ids = list_message_ids(service, query, max_results)

    add_label_ids = [get_or_create_label(service, label_cache, name) for name in rule.get("add_labels", [])]
    remove_label_ids = [get_or_create_label(service, label_cache, name) for name in rule.get("remove_labels", [])]
    if rule.get("archive"):
        remove_label_ids.append("INBOX")
    if rule.get("mark_read"):
        remove_label_ids.append("UNREAD")

    print(f"[{rule['name']}] query={query!r} -> {len(message_ids)} messaggi")
    if dry_run or not message_ids:
        return len(message_ids)

    batch_modify(service, message_ids, add_label_ids, remove_label_ids)
    return len(message_ids)


def main():
    parser = argparse.ArgumentParser(description="Riorganizza la inbox Gmail in base a regole configurabili.")
    parser.add_argument("--config", default="config.yaml", help="Percorso del file di regole (YAML)")
    parser.add_argument("--credentials", default="credentials.json", help="Client secret OAuth scaricato da Google Cloud Console")
    parser.add_argument("--token", default="token.json", help="Percorso in cui salvare/leggere il token OAuth")
    parser.add_argument("--max-results", type=int, default=500, help="Numero massimo di messaggi da elaborare per regola")
    parser.add_argument("--dry-run", action="store_true", help="Mostra cosa verrebbe fatto senza modificare nulla")
    args = parser.parse_args()

    if not os.path.exists(args.config):
        sys.exit(f"File di configurazione non trovato: {args.config} (vedi config.example.yaml)")

    rules = load_rules(args.config)
    creds = get_credentials(args.credentials, args.token)
    service = build("gmail", "v1", credentials=creds)

    label_cache = {}
    total = 0
    for rule in rules:
        total += apply_rule(service, label_cache, rule, args.dry_run, args.max_results)

    mode = "DRY-RUN (nessuna modifica applicata)" if args.dry_run else "APPLICATO"
    print(f"\n{mode}: {total} messaggi totali elaborati su {len(rules)} regole.")


if __name__ == "__main__":
    main()
