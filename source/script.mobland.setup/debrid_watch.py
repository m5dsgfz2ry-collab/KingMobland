"""Local-only scanner for newly enabled add-ons with possible Real-Debrid support.
The only saved data are the IDs and public compatibility hints. No credentials
or other add-on profile settings are accessed. Notifications never open dialogs.
"""
import json
import os
import tempfile
from pathlib import Path

from debrid_hub import classify, get_installed, safe_id

STATE = "debrid-detected.json"
PREF = "debrid-discovery.json"
PERIOD = 120

def load(path, default):
    try:
        data = path.read_bytes()
        if len(data) > 1024 * 1024:
            return default
        return json.loads(data.decode("utf-8"))
    except (OSError, ValueError):
        return default

def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".mobland-rd-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, sort_keys=True)
        os.replace(name, str(path))
    finally:
        if os.path.exists(name):
            os.unlink(name)

def enabled(profile):
    value = load(Path(profile) / PREF, {})
    return not isinstance(value, dict) or value.get("enabled") is not False

def set_enabled(profile, value):
    atomic(Path(profile) / PREF, {"enabled": bool(value)})
    # A new baseline avoids a burst of notifications after re-enabling.
    try:
        (Path(profile) / STATE).unlink()
    except FileNotFoundError:
        pass

def scan(profile, rpc, translate, notify):
    profile = Path(profile)
    if not enabled(profile):
        return "disabled"
    # Kodi metadata failure should not be mistaken for removal of all add-ons.
    rows = classify(get_installed(rpc), translate)
    current = {row["id"]: [row["shared"], row["own"]] for row in rows
               if row["enabled"] and (row["shared"] or row["own"])}
    path = profile / STATE
    previous = load(path, None)
    if not isinstance(previous, dict) or not all(safe_id(k) for k in previous):
        atomic(path, current)
        return "baseline"
    new = [row for row in rows if row["id"] in current and
           previous.get(row["id"]) != current[row["id"]]]
    if previous != current:
        atomic(path, current)
    if not new:
        return "current"
    shared = sum(1 for row in new if row["shared"])
    individual = sum(1 for row in new if row["own"])
    parts = []
    if shared:
        parts.append(str(shared) + " shared-resolver candidate(s)")
    if individual:
        parts.append(str(individual) + " possible own-account candidate(s)")
    notify("Real-Debrid: " + ", ".join(parts) +
           ". Open Account Centre to check.")
    return "notified"
