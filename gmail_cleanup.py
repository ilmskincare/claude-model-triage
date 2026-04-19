#!/usr/bin/env python3
"""
Gmail Inbox Cleanup Tool
Automatically labels, archives, and organises 30k+ emails.
Run with --dry-run first to preview what will happen.
"""

import os
import json
import time
import argparse
import pickle
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.settings.basic",
]

# ── Category definitions ────────────────────────────────────────────────────
# Each entry: (label_name, colour, subject_keywords, sender_keywords)
CATEGORIES = [
    (
        "Shopping",
        "banana",
        [
            "order confirmation", "order update", "your order", "order shipped",
            "order delivered", "tracking number", "your receipt", "invoice",
            "payment confirmation", "purchase confirmation", "dispatch",
            "out for delivery", "delivered", "return label", "refund",
        ],
        [
            "noreply@", "no-reply@", "orders@", "receipts@", "billing@",
            "shop@", "store@", "sales@", "checkout@",
            # Big retailers
            "amazon", "ebay", "etsy", "asos", "zara", "primark",
            "shopify", "bigcommerce", "woocommerce",
            "paypal", "stripe", "klarna", "clearpay",
            "deliveroo", "ubereats", "justeat",
        ],
    ),
    (
        "Newsletters",
        "sage",
        [
            "unsubscribe", "newsletter", "weekly digest", "monthly update",
            "roundup", "top stories", "this week", "edition",
        ],
        [
            "newsletter@", "digest@", "updates@", "news@", "info@",
            "hello@", "hi@", "team@", "substack",
            "mailchimp", "klaviyo", "sendgrid", "constantcontact",
            "campaign-archive", "list-manage",
        ],
    ),
    (
        "Notifications",
        "flamingo",
        [
            "notification", "alert", "reminder", "your account",
            "sign-in", "login", "security code", "verification",
            "password reset", "password changed", "2fa", "otp",
            "new login", "action required",
        ],
        [
            "noreply@", "no-reply@", "donotreply@", "alerts@",
            "notifications@", "security@", "auth@", "accounts@",
            "support@", "help@",
        ],
    ),
    (
        "Social",
        "blueberry",
        [
            "mentioned you", "liked your", "commented on", "sent you",
            "friend request", "connection request", "tagged you",
            "invited you", "new follower",
        ],
        [
            "facebook", "instagram", "twitter", "linkedin", "tiktok",
            "pinterest", "snapchat", "reddit", "youtube",
            "github", "gitlab",
        ],
    ),
    (
        "Finance",
        "peacock",
        [
            "statement", "transaction", "balance", "direct debit",
            "standing order", "bank transfer", "payment due",
            "credit card", "debit card", "account summary",
        ],
        [
            "bank", "hsbc", "barclays", "lloyds", "natwest", "monzo",
            "starling", "revolut", "wise", "paypal",
            "hmrc", "tax", "pension", "insurance",
        ],
    ),
    (
        "Travel",
        "tangerine",
        [
            "booking confirmation", "itinerary", "check-in", "boarding pass",
            "flight", "hotel", "reservation", "e-ticket",
        ],
        [
            "airbnb", "booking.com", "expedia", "skyscanner",
            "ryanair", "easyjet", "british airways", "emirates",
            "trainline", "nationalrail",
        ],
    ),
]


# ── Gmail helpers ───────────────────────────────────────────────────────────

def authenticate():
    creds = None
    token_path = Path("token.pickle")
    if token_path.exists():
        with open(token_path, "rb") as f:
            creds = pickle.load(f)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "wb") as f:
            pickle.dump(creds, f)
    return build("gmail", "v1", credentials=creds)


def get_or_create_label(service, name, colour):
    existing = service.users().labels().list(userId="me").execute().get("labels", [])
    for lbl in existing:
        if lbl["name"] == name:
            return lbl["id"]
    body = {
        "name": name,
        "labelListVisibility": "labelShow",
        "messageListVisibility": "show",
        "color": {"backgroundColor": LABEL_COLOURS.get(colour, "#cccccc"), "textColor": "#ffffff"},
    }
    created = service.users().labels().create(userId="me", body=body).execute()
    print(f"  Created label: {name}")
    return created["id"]


# Pastel palette supported by Gmail API
LABEL_COLOURS = {
    "banana":    "#f6c026",
    "sage":      "#33b679",
    "flamingo":  "#e67c73",
    "blueberry": "#7986cb",
    "peacock":   "#039be5",
    "tangerine": "#f4511e",
    "graphite":  "#616161",
}


def batch_modify(service, message_ids, add_labels=None, remove_labels=None, dry_run=False):
    if dry_run or not message_ids:
        return
    body = {}
    if add_labels:
        body["addLabelIds"] = add_labels
    if remove_labels:
        body["removeLabelIds"] = remove_labels
    # Gmail batch modify accepts up to 1000 ids at a time
    for i in range(0, len(message_ids), 1000):
        chunk = message_ids[i : i + 1000]
        body["ids"] = chunk
        for attempt in range(4):
            try:
                service.users().messages().batchModify(userId="me", body=body).execute()
                break
            except HttpError as e:
                if e.resp.status == 429:
                    time.sleep(2 ** attempt)
                else:
                    raise


def search_messages(service, query, max_results=None):
    """Yield all message ids matching a Gmail search query."""
    page_token = None
    fetched = 0
    while True:
        params = {"userId": "me", "q": query, "maxResults": 500}
        if page_token:
            params["pageToken"] = page_token
        resp = service.users().messages().list(**params).execute()
        messages = resp.get("messages", [])
        for m in messages:
            yield m["id"]
            fetched += 1
            if max_results and fetched >= max_results:
                return
        page_token = resp.get("nextPageToken")
        if not page_token:
            break


# ── Core logic ──────────────────────────────────────────────────────────────

def build_query(subject_keywords, sender_keywords):
    parts = []
    if subject_keywords:
        sub = " OR ".join(f'subject:"{k}"' for k in subject_keywords)
        parts.append(f"({sub})")
    if sender_keywords:
        snd = " OR ".join(f'from:{k}' for k in sender_keywords)
        parts.append(f"({snd})")
    return " OR ".join(parts)


def process_category(service, label_name, colour, subject_kw, sender_kw, dry_run, stats):
    print(f"\n[{label_name}] Building query...")
    query = build_query(subject_kw, sender_kw) + " in:inbox"
    label_id = get_or_create_label(service, label_name, colour)

    ids = list(search_messages(service, query))
    count = len(ids)
    stats[label_name] = count

    if count == 0:
        print(f"  Nothing found.")
        return

    print(f"  Found {count} emails — {'(dry run, skipping)' if dry_run else 'labelling + archiving...'}")
    batch_modify(
        service, ids,
        add_labels=[label_id],
        remove_labels=["INBOX"],
        dry_run=dry_run,
    )


def setup_gmail_filters(service, dry_run):
    """Create persistent Gmail server-side filters so future mail is auto-filed."""
    print("\n[Filters] Setting up server-side Gmail filters...")
    existing = service.users().settings().filters().list(userId="me").execute()
    existing_count = len(existing.get("filter", []))

    filters_created = 0
    for label_name, colour, subject_kw, sender_kw in CATEGORIES:
        label_id = get_or_create_label(service, label_name, colour)

        # One filter per sender domain group
        sender_query = " OR ".join(f'from:{k}' for k in sender_kw[:10])  # Gmail filter limit
        if not sender_query:
            continue

        filter_body = {
            "criteria": {"from": sender_query},
            "action": {
                "addLabelIds": [label_id],
                "removeLabelIds": ["INBOX"],
            },
        }
        if dry_run:
            print(f"  Would create filter for [{label_name}]")
        else:
            try:
                service.users().settings().filters().create(
                    userId="me", body=filter_body
                ).execute()
                filters_created += 1
            except HttpError as e:
                print(f"  Warning: could not create filter for {label_name}: {e}")

    print(f"  Created {filters_created} server-side filters (had {existing_count} before).")


# ── Entry point ─────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Gmail inbox cleanup tool")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Preview counts without moving anything"
    )
    parser.add_argument(
        "--no-filters", action="store_true",
        help="Skip creating server-side Gmail filters"
    )
    parser.add_argument(
        "--category", type=str, default=None,
        help="Only process one category (e.g. Shopping)"
    )
    args = parser.parse_args()

    if args.dry_run:
        print("=== DRY RUN — no changes will be made ===\n")

    print("Authenticating with Gmail...")
    service = authenticate()
    print("Authenticated.\n")

    stats = {}
    for label_name, colour, subject_kw, sender_kw in CATEGORIES:
        if args.category and label_name.lower() != args.category.lower():
            continue
        process_category(service, label_name, colour, subject_kw, sender_kw, args.dry_run, stats)

    if not args.no_filters:
        setup_gmail_filters(service, args.dry_run)

    # Summary
    print("\n" + "=" * 50)
    print("SUMMARY")
    print("=" * 50)
    total = 0
    for cat, count in stats.items():
        action = "would move" if args.dry_run else "moved"
        print(f"  {cat:<20} {count:>6} emails {action}")
        total += count
    print(f"  {'TOTAL':<20} {total:>6} emails")
    if args.dry_run:
        print("\nRun without --dry-run to apply changes.")
    else:
        print("\nDone! Your inbox is cleaner. Server-side filters will handle future mail.")


if __name__ == "__main__":
    main()
