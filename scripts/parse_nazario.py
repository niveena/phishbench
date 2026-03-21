import mailbox
from email import message_from_bytes, header
from pathlib import Path
import json

RAW_DIR = Path("data/nazario_raw")
OUT_PATH = Path("data/nazario/nazario_phish.jsonl")

def iter_mbox_messages():
    for path in sorted(RAW_DIR.glob("*.mbox")):
        def factory(f):
            data = f.read()
            try:
                return message_from_bytes(data)
            except Exception:
                return None

        mbox = mailbox.mbox(path, factory=factory)
        for msg in mbox:
            if msg is None:
                continue
            yield msg, path.name

def decode_header_value(value):
    if value is None:
        return ""
    if isinstance(value, header.Header):
        value = value.encode()
    if isinstance(value, bytes):
        try:
            return value.decode(errors="ignore")
        except Exception:
            return value.decode("latin1", errors="ignore")
    return str(value)

def get_subject(msg):
    raw = msg.get("subject")
    return decode_header_value(raw).strip()

def get_body(msg):
    if msg.is_multipart():
        parts = []
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = (part.get("Content-Disposition") or "").lower()
            if ctype.startswith("text/") and "attachment" not in disp:
                payload = part.get_payload(decode=True)
                if payload is not None:
                    parts.append(payload.decode(errors="ignore"))
        return "\n".join(parts).strip()
    else:
        payload = msg.get_payload(decode=True)
        if payload is not None:
            return payload.decode(errors="ignore").strip()
        return (msg.get_payload() or "").strip()

def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with OUT_PATH.open("w", encoding="utf-8") as out_f:
        for msg, source_file in iter_mbox_messages():
            subject = get_subject(msg)
            body = get_body(msg)
            if not subject and not body:
                continue
            rec = {
                "label": "phish_human",
                "source": "nazario",
                "source_file": source_file,
                "subject": subject,
                "body": body,
            }
            out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            count += 1

    print(f"Wrote {count} Nazario phishing emails to {OUT_PATH}")

if __name__ == "__main__":
    main()
