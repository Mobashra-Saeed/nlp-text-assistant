import json
import re
from collections import Counter
from pathlib import Path

import nltk
from nltk.corpus import brown


PROJECT_DIR = Path(__file__).resolve().parents[1]
NLTK_DATA_DIR = PROJECT_DIR / "nltk_data"
OUTPUT_PATH = PROJECT_DIR / "brown_word_counts.json"


def main() -> None:
    nltk.data.path.insert(0, str(NLTK_DATA_DIR))
    try:
        words = brown.words()
    except LookupError as error:
        raise SystemExit(
            f"Brown corpus is missing. Extract it under {NLTK_DATA_DIR / 'corpora' / 'brown'}."
        ) from error

    counts = Counter(
        word.lower()
        for word in words
        if re.fullmatch(r"[a-z]+", word.lower())
    )
    if not counts:
        raise SystemExit("Brown corpus contained no lowercase alphabetic words.")

    OUTPUT_PATH.write_text(
        json.dumps(dict(sorted(counts.items())), separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(
        f"Wrote {sum(counts.values())} tokens across {len(counts)} words "
        f"to {OUTPUT_PATH} ({OUTPUT_PATH.stat().st_size} bytes)."
    )


if __name__ == "__main__":
    main()
