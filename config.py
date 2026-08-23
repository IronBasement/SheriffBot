import json

with open("config.json", "r") as f:
    cfg=json.load(f)


def save_config():
    with open("config.json", "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
