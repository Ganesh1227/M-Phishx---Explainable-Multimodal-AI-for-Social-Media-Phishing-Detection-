"""
Generates SYNTHETIC DEMONSTRATION data for the User Profile modality.

WHY THIS EXISTS: no public, verifiably-labeled "phishing account profile"
dataset was located (see docs/dataset_documentation.md for the search
trail). Per spec Sections 3-4, rather than fabricate a joined dataset or
silently pass off a loosely-related dataset as ground truth, we generate
a transparent, rule-based synthetic dataset for UI/API/integration
testing and demonstration ONLY. It is never presented as research
evidence — every consumer of profile_model in this codebase flags its
output is_demo=True.

The generative rule mirrors well-documented, widely-published heuristics
about inauthentic-account signals (new accounts, skewed follow ratios,
incomplete profiles, numeric-heavy usernames) with injected noise so the
classes are NOT trivially separable — this keeps the demo classifier
honest (imperfect) rather than a rigged 100% accuracy toy.
"""
import numpy as np
import pandas as pd
import os

RNG = np.random.default_rng(42)
N = 4000


def gen_class(n, phishing: bool):
    if phishing:
        account_age_days = RNG.exponential(scale=40, size=n).clip(0, 3000)
        followers = RNG.exponential(scale=60, size=n).clip(0, 20000)
        following = RNG.exponential(scale=900, size=n).clip(0, 30000)
        posts = RNG.exponential(scale=3, size=n).clip(0, 500)
        verified = RNG.choice([0, 1], size=n, p=[0.97, 0.03])
        bio_present = RNG.choice([0, 1], size=n, p=[0.6, 0.4])
        username_digit_ratio = RNG.beta(2, 3, size=n)
        username_length = RNG.integers(4, 25, size=n)
    else:
        account_age_days = RNG.exponential(scale=500, size=n).clip(0, 4000)
        followers = RNG.exponential(scale=400, size=n).clip(0, 50000)
        following = RNG.exponential(scale=300, size=n).clip(0, 5000)
        posts = RNG.exponential(scale=80, size=n).clip(0, 5000)
        verified = RNG.choice([0, 1], size=n, p=[0.85, 0.15])
        bio_present = RNG.choice([0, 1], size=n, p=[0.25, 0.75])
        username_digit_ratio = RNG.beta(1, 6, size=n)
        username_length = RNG.integers(3, 20, size=n)

    # inject label noise so the task is not trivially separable
    noise_mask = RNG.random(n) < 0.08

    df = pd.DataFrame({
        "account_age_days": account_age_days,
        "followers": followers,
        "following": following,
        "posts": posts,
        "verified": verified,
        "bio_present": bio_present,
        "username_digit_ratio": username_digit_ratio,
        "username_length": username_length,
    })
    df["followers_following_ratio"] = df["followers"] / df["following"].clip(lower=1)
    df["profile_completeness"] = (
        df["bio_present"] * 0.4 + (df["posts"] > 0).astype(float) * 0.3 +
        df["verified"] * 0.3
    ).clip(0, 1)
    label = np.where(noise_mask, 1 - int(phishing), int(phishing))
    df["label"] = label
    return df


def main():
    phishing_df = gen_class(N // 2, phishing=True)
    legit_df = gen_class(N // 2, phishing=False)
    full = pd.concat([phishing_df, legit_df], ignore_index=True)
    full = full.sample(frac=1, random_state=42).reset_index(drop=True)

    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "profile_synthetic.csv")
    full.to_csv(out_path, index=False)
    print(f"Wrote {len(full)} SYNTHETIC profile rows to {out_path}")
    print("Class balance:\n", full["label"].value_counts())


if __name__ == "__main__":
    main()
