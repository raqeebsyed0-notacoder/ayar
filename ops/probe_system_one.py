#!/usr/bin/env python3
"""Prove system-one (the marketplace plugin) talks to our own Laya on 127.0.0.1:8010."""
import json, os, sys, pathlib
plug = pathlib.Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/plugins/system-one")
sys.path.insert(0, str(plug))
sys.path.insert(0, "/home/euphoria/euphoria-v2/.hermes/hermes-agent")
import hermes_yaml
from system_one.client import Settings, SystemOne, simplify

cfg = hermes_yaml.safe_load(pathlib.Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/config.yaml").read_text())
settings_map = cfg["plugins"]["entries"]["system-one"]["settings"]
s = Settings.from_mapping(settings_map)
print("settings:", s.provider, "| model:", s.model or "(blank)", "| base:", s.base_url, "| caps:", s.caps)

so = SystemOne(s, ledger_path="/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/cache/scratch/so-ledger.json",
               get_key=lambda name: os.environ.get(name))

state = "We are not in a position to sponsor anything this quarter. Please follow up in Q2."
q = {"hard_stop": {"type": "noul", "instructions": "Is this a hard refusal that should stop contact?",
                   "criteria": {"true": "a hard refusal", "false": "still worth a reply"}}}
out = so.ask(state, q, tag="probe")
print("noul:", json.dumps(simplify(out.get("answers") or {}), ensure_ascii=False)[:200], "| usd:", out.get("usd"))

q2 = {"intent": {"type": "choice", "instructions": "What is the intent of this reply from a prospect?",
                 "criteria": ["positive interest", "asks a question", "not now", "stop contacting", "wrong person"]}}
out2 = so.ask(state, q2, tag="probe")
print("choice:", json.dumps(simplify(out2.get("answers") or {}), ensure_ascii=False)[:200])
print("ledger:", pathlib.Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/cache/scratch/so-ledger.json").exists())
