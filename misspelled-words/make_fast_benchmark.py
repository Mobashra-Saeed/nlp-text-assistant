import csv
import random
import re
from pathlib import Path


def load_pairs(filepath: Path, source: str) -> list[dict]:
  pairs = []
  if not filepath.exists():
    return pairs

  with filepath.open("r", encoding="utf-8", errors="ignore") as f:
    for line in f:
      line = line.strip()
      if ":" not in line:
        continue
      target_part, errors_part = line.split(":", 1)
      target = target_part.strip().lower()
      if not re.fullmatch(r"[a-z']+", target):
        continue
      for err in errors_part.split():
        misspelled = err.strip().lower()
        if re.fullmatch(r"[a-z']+", misspelled) and misspelled != target:
          pairs.append({
              "misspelled_word": misspelled,
              "correct_target": target,
              "source": source,
          })
  return pairs


def main() -> None:
  base = Path(".")
  aspell_pairs = load_pairs(base / "aspell.txt", "aspell")
  testset1_pairs = load_pairs(base / "spell-testset1.txt", "testset1")
  birkbeck_pairs = load_pairs(base / "birkbeck.txt", "birkbeck")

  # Deduplicate while keeping order
  seen = set()
  combined = []
  for row in aspell_pairs + testset1_pairs + birkbeck_pairs:
    key = (row["misspelled_word"], row["correct_target"])
    if key not in seen:
      seen.add(key)
      combined.append(row)

  rng = random.Random(42)
  sample_size = min(500, len(combined))
  sampled = rng.sample(combined, sample_size)

  out_path = base / "real_benchmark_500.csv"
  with out_path.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f, fieldnames=["misspelled_word", "correct_target", "source"]
    )
    writer.writeheader()
    writer.writerows(sampled)

  print(f"Wrote {len(sampled)} pairs to {out_path.resolve()}")


if __name__ == "__main__":
  main()