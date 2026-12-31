"""Local transport simulator. Only explicitly named inputs, no background service."""
import argparse
import json
import os
import sqlite3
import stat
from pathlib import Path
from bridge import LIMIT, Inbox, Outbox, decode_snapshot, identifier, pump


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', required=True, type=Path, help='dedicated local directory (0700)')
    ap.add_argument('--device', required=True, type=identifier, help='local source label, not authentication')
    actions = ap.add_subparsers(dest='action', required=True)
    for verb in ('allow', 'revoke', 'status', 'deliver'):
        actions.add_parser(verb)
    add = actions.add_parser('enqueue')
    add.add_argument('kind', choices=LIMIT)
    add.add_argument('key', type=identifier)
    add.add_argument('file', type=Path)
    args = ap.parse_args()
    os.umask(0o077)
    rx, tx = Inbox(args.root), Outbox(args.root)
    device = args.device
    result = {}
    if args.action == 'allow':
        rx.allow(device)
    elif args.action == 'revoke':
        rx.revoke(device)
    elif args.action == 'enqueue':
        with open(args.file, 'rb', opener=lambda p, flags: os.open(p, flags | os.O_NOFOLLOW | os.O_NONBLOCK)) as f:
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                raise ValueError('regular file required')
            data = f.read(LIMIT[args.kind]+1)
        event = tx.enqueue(device, args.key, args.kind, data)
        result['queued_seq'] = event.seq
        if args.kind == 'pocket':
            result['snapshot_generation'] = decode_snapshot(data)[0]
    elif args.action == 'deliver':
        result['events_sent'], result['bytes_sent'] = pump(tx, rx, device)
    result['verified_through'] = rx.cursor(device)
    result['total_events'], result['total_objects'] = rx.stats()
    result['pending'] = tx.next(device) is not None
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except (OSError, sqlite3.Error, ValueError) as exc:
        raise SystemExit('No confirmation: ' + type(exc).__name__)
