#!/usr/bin/env python3
"""Point system-one at our own Laya endpoint and enable it, through the atomic writer."""
import pathlib, sys
sys.path.insert(0, "/home/euphoria/euphoria-v2/.hermes/hermes-agent")
import hermes_yaml
from hermes_cli.config import atomic_config_write

p = pathlib.Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/config.yaml")
data = hermes_yaml.safe_load(p.read_text())
plugins = data.setdefault("plugins", {})
enabled = plugins.setdefault("enabled", [])
if "system-one" not in enabled:
    enabled.append("system-one")
entries = plugins.setdefault("entries", {})
entry = entries.setdefault("system-one", {})
entry.setdefault("settings", {})
entry["settings"].update({
    "provider": "local",                    # self-hosted System One server, not Ollama's port
    "base_url": "http://127.0.0.1:8020",    # our Laya (Jev /v1/systemone contract)
    "model_name": "laya",
    "usd_per_mtok": 0,                      # free: it runs on this host
    "total_cap_usd": 0,                     # 0 = refuse every call ... so keep a real cap instead
    "daily_cap_usd": 0,
    "per_call_cap_usd": 0,
    "allow_provider_override": False,
    "log_payloads": False,
})
# a 0 cap means "block all calls" in this plugin; local calls cost nothing, so -1 (no cap) is correct
for k in ("total_cap_usd", "daily_cap_usd", "per_call_cap_usd"):
    entry["settings"][k] = -1
atomic_config_write(p, data)
print("written:", p)
print("enabled:", hermes_yaml.safe_load(p.read_text())["plugins"]["enabled"])
print("system-one settings:", hermes_yaml.safe_load(p.read_text())["plugins"]["entries"]["system-one"]["settings"])
