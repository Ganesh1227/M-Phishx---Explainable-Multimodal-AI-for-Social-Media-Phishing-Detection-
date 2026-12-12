"""
Loads the actual saved *_model_meta.json metrics produced by training and
assembles them for the research report. Computes nothing new — just reads
what training actually measured, so nothing here can drift from ground
truth.
"""
import json
import os

MODELS_DIR = os.path.join("backend", "models", "saved")


def load_meta(name):
    path = os.path.join(MODELS_DIR, f"{name}_meta.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def collect_all():
    return {
        "profile_model": load_meta("profile_model"),
        "message_model": load_meta("message_model"),
        "url_model": load_meta("url_model"),
        "fusion_model": load_meta("fusion_model"),
    }


if __name__ == "__main__":
    print(json.dumps(collect_all(), indent=2))
