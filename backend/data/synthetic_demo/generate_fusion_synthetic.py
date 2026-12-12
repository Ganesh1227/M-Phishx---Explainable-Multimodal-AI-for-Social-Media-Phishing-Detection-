"""
Generates SYNTHETIC DEMONSTRATION data for the multimodal FUSION model.

WHY SYNTHETIC: Per spec Section 4, we will not artificially pair unrelated
real profile/message/URL records and present that as a genuine
multi-modal phishing event — that would misrepresent research evidence.
No public dataset exists (that we could locate) pairing profile, message
and URL evidence from the same real social-media event.

So instead of operating on raw modality content, this generator works at
the PROBABILITY level: it simulates plausible (profile_probability,
message_probability, url_probability) triples for phishing and legitimate
"events" — including the important edge case from spec Section 17,
Scenario 7 (a compromised legitimate account: normal-looking profile +
phishing message + suspicious URL) — and a genuine label, with injected
label noise. The resulting fusion_model learns a sensible late-fusion
combination rule and the whole pipeline works end-to-end, but its
reported metrics are always flagged is_demo=True and are never presented
as validated research findings.
"""
import numpy as np
import pandas as pd
import os

RNG = np.random.default_rng(7)
N_PER_SCENARIO = 600


def beta_around(center, spread=8, n=1):
    a = center * spread
    b = (1 - center) * spread
    a = max(a, 0.5)
    b = max(b, 0.5)
    return RNG.beta(a, b, size=n)


def main():
    rows = []

    scenarios = [
        # (profile_center, message_center, url_center, label, name)
        (0.85, 0.85, 0.85, 1, "S1_all_suspicious"),
        (0.20, 0.85, 0.85, 1, "S2_normal_profile_phishing_msg_suspicious_url"),
        (0.15, 0.15, 0.80, 1, "S3_normal_profile_normal_msg_suspicious_url"),
        (0.80, 0.15, 0.80, 1, "S4_suspicious_profile_normal_msg_suspicious_url"),
        (0.15, 0.15, 0.15, 0, "S5_all_legitimate"),
        (0.20, 0.80, 0.20, 1, "S6_normal_profile_phishing_msg_legit_url"),
        (0.15, 0.85, 0.80, 1, "S7_compromised_legit_account"),
    ]

    for p_c, m_c, u_c, label, name in scenarios:
        p = beta_around(p_c, n=N_PER_SCENARIO)
        m = beta_around(m_c, n=N_PER_SCENARIO)
        u = beta_around(u_c, n=N_PER_SCENARIO)
        noisy_label = np.where(RNG.random(N_PER_SCENARIO) < 0.07, 1 - label, label)
        for i in range(N_PER_SCENARIO):
            rows.append({
                "profile_probability": float(p[i]),
                "message_probability": float(m[i]),
                "url_probability": float(u[i]),
                "label": int(noisy_label[i]),
                "scenario": name,
            })

    df = pd.DataFrame(rows).sample(frac=1, random_state=7).reset_index(drop=True)
    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "fusion_synthetic.csv")
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df)} SYNTHETIC fusion rows to {out_path}")
    print(df["label"].value_counts())
    print(df["scenario"].value_counts())


if __name__ == "__main__":
    main()
