"""
Builds backend/evaluation/research_report.json — the single source of
truth served by GET /api/research/evaluate and shown on the Research page.

RESEARCH-INTEGRITY DESIGN (Sections 2, 4, 14, 15, 21, 29):
- Experiments B (Message-only) and C (URL-only) use REAL, verifiably
  sourced, independently labeled datasets. Their metrics are reported as
  real research results.
- Experiment A (Profile-only) has no real public dataset (see
  dataset_documentation.md for the search trail) and is reported using the
  SYNTHETIC demonstration dataset, clearly flagged — never presented as
  validated research evidence.
- Experiments D, E, F, G (any combination requiring paired modality
  records from the same real social-media event) are marked explicitly
  "Research evaluation unavailable" because no such dataset exists and we
  refuse to artificially stitch unrelated records together and call it
  research evidence (spec Section 4, explicit prohibition). A synthetic,
  probability-level fusion demo is shown separately, clearly labeled, to
  prove the pipeline is functional — never mixed into the "real" numbers.

Re-run this script any time training/*.py has been re-run.
"""
import json
import os
import datetime

MODELS_DIR = os.path.join("backend", "models", "saved")
OUT_PATH = os.path.join("backend", "evaluation", "research_report.json")


def load_meta(name):
    path = os.path.join(MODELS_DIR, f"{name}_meta.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def main():
    profile_meta = load_meta("profile_model")
    message_meta = load_meta("message_model")
    url_meta = load_meta("url_model")
    fusion_meta = load_meta("fusion_model")

    experiments = {
        "A_profile_only": {
            "label": "Profile only",
            "status": "SYNTHETIC_DEMO_ONLY" if profile_meta else "NOT_TRAINED",
            "note": ("No verified public dataset pairs profile signals with phishing "
                     "ground truth (see dataset_documentation.md). Metrics below are from "
                     "a SYNTHETIC demonstration dataset and must not be cited as research "
                     "evidence."),
            "dataset": profile_meta["dataset_name"] if profile_meta else None,
            "metrics": profile_meta["metrics"] if profile_meta else None,
        },
        "B_message_only": {
            "label": "Message only",
            "status": "REAL_RESEARCH_DATA" if message_meta else "NOT_TRAINED",
            "note": ("Real, independently sourced labeled dataset (SMS Spam Collection, "
                     "UCI). Used as a general spam/scam-content proxy for phishing-message "
                     "signal, not a phishing-specific corpus — see dataset_documentation.md."),
            "dataset": message_meta["dataset_name"] if message_meta else None,
            "metrics": message_meta["metrics"] if message_meta else None,
        },
        "C_url_only": {
            "label": "URL only",
            "status": "REAL_RESEARCH_DATA" if url_meta else "NOT_TRAINED",
            "note": ("Real, independently sourced labeled dataset (~420K URLs, good/bad). "
                     "General malicious-URL proxy, not phishing-specific — see "
                     "dataset_documentation.md. Stratified subsample used for tractability."),
            "dataset": url_meta["dataset_name"] if url_meta else None,
            "metrics": url_meta["metrics"] if url_meta else None,
        },
        "D_profile_message": {
            "label": "Profile + Message",
            "status": "UNAVAILABLE",
            "note": "Research evaluation unavailable — no dataset pairs profile and message evidence from the same real social-media event.",
        },
        "E_message_url": {
            "label": "Message + URL",
            "status": "UNAVAILABLE",
            "note": "Research evaluation unavailable — no dataset pairs message and URL evidence from the same real social-media event.",
        },
        "F_profile_url": {
            "label": "Profile + URL",
            "status": "UNAVAILABLE",
            "note": "Research evaluation unavailable — no dataset pairs profile and URL evidence from the same real social-media event.",
        },
        "G_profile_message_url": {
            "label": "Profile + Message + URL (full multimodal fusion — proposed approach)",
            "status": "SYNTHETIC_DEMO_ONLY" if fusion_meta else "NOT_TRAINED",
            "note": ("No dataset exists pairing all three modalities from the same real "
                     "event. Metrics below come from a SYNTHETIC probability-level "
                     "demonstration dataset (see fusion_synthetic.csv generator) and prove "
                     "the fusion pipeline works end-to-end. They are NOT validated research "
                     "evidence and must not be compared against experiments A-C as if on "
                     "equal footing."),
            "dataset": fusion_meta["dataset_name"] if fusion_meta else None,
            "metrics": fusion_meta["metrics"] if fusion_meta else None,
        },
    }

    report = {
        "generated_at": datetime.datetime.utcnow().isoformat(),
        "research_question": (
            "Does combining user-profile, message-content, and URL evidence improve "
            "phishing detection compared with using individual modalities alone?"
        ),
        "answer_status": (
            "PARTIALLY ANSWERABLE WITH CURRENT DATA. Real, independent evaluation is only "
            "available for the Message-only and URL-only unimodal experiments (B, C). No "
            "verified real dataset exists to evaluate the Profile modality or any "
            "multimodal combination (A, D, E, F, G) against real, paired, phishing-labeled "
            "evidence, so the core research question cannot be answered from real data in "
            "this prototype. See docs/research_methodology.md and "
            "docs/dataset_documentation.md for the full discussion and what a real-data "
            "study would require."
        ),
        "experiments": experiments,
    }

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w") as f:
        json.dump(report, f, indent=2)

    print(f"[PASS] Wrote research report to {OUT_PATH}")


if __name__ == "__main__":
    main()
