"""Adaptador privado. No decide identidades por nombre, texto o voz."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from uuid import UUID


def expired(stamp, now):
    start = datetime.fromisoformat(stamp).astimezone(timezone.utc)
    try:
        until = start.replace(year=start.year+2)
    except ValueError:
        until = start.replace(year=start.year+2, day=28)
    return now >= until or now < start


def token(text):
    return sha256(text.encode()).hexdigest()[:20]


def valid_file(root, row):
    target = (root / row["file"]).resolve()
    return (target.parent == root / "audio" and target.suffix == ".wav" and target.is_file()
            and sha256(target.read_bytes()).hexdigest() == row["sha256"])


def withdrawals(root):
    path = root / "withdrawn.json"
    if not path.exists():
        return set()
    values = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(values,list) or not all(isinstance(s,str) for s in values):
        raise ValueError("Se necesita una lista de sesiones retiradas")
    return set(values)


def classify(root, now=None):
    root = Path(root).resolve()
    now = now or datetime.now(timezone.utc)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    groups = defaultdict(list)
    mapping = root / "identities.json"
    confirmed = json.loads(mapping.read_text(encoding="utf-8-sig")) if mapping.exists() else {}
    withdrawn = withdrawals(root)
    for row in manifest:
        groups[row.get("session", "")].append(row)
    counts = Counter(row["sha256"] for row in manifest)
    bank, review = [], []
    for sid, rows in groups.items():
        errors = set()
        if len(rows) != 4 or {(r.get("phrase_id"), r.get("take")) for r in rows} != {
                (p, t) for p in "ab" for t in (1, 2)}:
            errors.add("incomplete")
        for r in rows:
            if type(r.get("age")) is not int or not 18 <= r["age"] <= 120 or r.get("review"):
                errors.add("age_review")
            if r.get("consent") is not True:
                errors.add("consent")
            if counts[r["sha256"]] > 1:
                errors.add("duplicate")
            try:
                UUID(sid)
                if expired(r["received_at"], now):
                    errors.add("retention")
            except (TypeError, ValueError, AttributeError):
                errors.add("metadata")
        for key in ("study_id", "age", "session_date", "protocol_version", "first_name", "last_name"):
            if len({r.get(key) for r in rows}) != 1:
                errors.add("metadata")
        if not all(rows[0].get(k) for k in ("protocol_version", "session_date")):
            errors.add("metadata")
        if sid in withdrawn:
            errors.add("withdrawn")
        if not errors and not all(valid_file(root, r) for r in rows):
            errors.add("integrity")
        if errors:
            review.append(dict(session=sid, reasons=sorted(errors), takes=len(rows)))
            continue
        first = rows[0]
        identity = confirmed.get(sid)
        if identity and not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", identity):
            raise ValueError("Usa códigos privados sin espacios")
        # No se etiqueta como impostor a alguien que cambió de navegador.
        candidate = first.get("study_id") or sid
        person = token("verified:"+identity if identity else "session:"+sid)
        bank.append(dict(session=sid, person=person, candidate=token(candidate),
                         confirmed=bool(identity), date=first["session_date"],
                         split=("validation" if int(person,16)%5==0 else "development")
                         if identity else "unconfirmed",
                         protocol=first["protocol_version"], device=first.get("device") or "Sin dato",
                         files={r["phrase_id"]+str(r["take"]):dict(file=r["file"],sha256=r["sha256"])
                                for r in rows}))
    known = {r["file"] for r in manifest}
    orphan_count = sum(path.relative_to(root).as_posix() not in known
                       for path in root.rglob("*.wav"))
    return dict(eligible=bank, review=review, unlisted_files=orphan_count)


def report(root):
    data = classify(root)
    tmp = root / "bank.tmp"
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(root / "bank.json")
    print("Sesiones aptas:", len(data["eligible"]), "En revisión:", len(data["review"]),
          "WAV fuera de manifiesto:", data["unlisted_files"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    report(cli.parse_args().folder)
