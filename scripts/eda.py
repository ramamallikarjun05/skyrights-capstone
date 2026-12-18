"""Exploratory data analysis: section counts and lengths per Part. Writes assets/*.png and outputs/eda_summary.csv."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from skyrights.chunking import build_chunks
from skyrights.config import load_config
from skyrights.preprocess import load_sections

cfg = load_config()
secs = load_sections(cfg["paths"]["sections_csv"])
df = pd.DataFrame(secs)
df["words"] = df["text"].str.split().str.len()
chunks = pd.DataFrame(build_chunks(secs, cfg))
summary = df.groupby("part").agg(sections=("section", "count"), words=("words", "sum"),
                                 median_words=("words", "median"), max_words=("words", "max"))
summary["chunks"] = chunks.groupby("part").size()
(ROOT / "outputs").mkdir(exist_ok=True)
summary.to_csv(ROOT / "outputs" / "eda_summary.csv")
print(summary.to_string())
print(f"\nTotal: {len(df)} sections, {int(df.words.sum())} words, {len(chunks)} chunks")

(ROOT / "assets").mkdir(exist_ok=True)
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
summary["sections"].plot.bar(ax=ax[0], color="#2a6f97"); ax[0].set_title("Sections per Part"); ax[0].set_xlabel("14 CFR Part")
ax[1].hist(df["words"], bins=30, color="#2a6f97"); ax[1].set_title("Section length (words)"); ax[1].set_xlabel("words")
plt.tight_layout(); plt.savefig(ROOT / "assets" / "eda_overview.png", dpi=130)
