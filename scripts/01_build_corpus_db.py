# scripts/01_build_corpus_db.py
import os
from collections import defaultdict

import yaml
from tqdm import tqdm
import jieba.posseg as pseg

from llmcf.text_utils import split_sentences, normalize_text
from llmcf.corpus_index import CorpusDB


def is_pos_of(pos: str, prefixes) -> bool:
    """Check if a POS tag starts with any allowed prefix."""
    return any(pos.startswith(p) for p in prefixes)


def iter_lines(path: str, max_lines: int):
    """Iterate lines from a text file with optional max_lines limit."""
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for i, line in enumerate(f):
            if max_lines != -1 and i >= max_lines:
                break
            yield line


def main():
    cfg = yaml.safe_load(open("configs/default.yaml", "r", encoding="utf-8"))

    wiki_path = cfg["paths"]["wiki_raw"]
    db_path = cfg["paths"]["db_path"]
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    max_lines = cfg["corpus"]["max_lines"]
    sent_max_len = cfg["corpus"]["sentence_max_len"]
    window_size = cfg["corpus"]["window_size"]
    min_token_len = cfg["corpus"]["min_token_len"]

    verb_prefixes = cfg["pos"]["verb_prefixes"]
    noun_prefixes = cfg["pos"]["noun_prefixes"]

    batch_commit = cfg["db"]["batch_commit"]

    if not os.path.exists(wiki_path):
        raise FileNotFoundError(f"Wiki raw file not found: {wiki_path}")

    db = CorpusDB(db_path)

    # Batch counters (to reduce DB writes)
    verb_counts = defaultdict(int)
    noun_counts = defaultdict(int)
    pair_counts = defaultdict(int)

    processed_sents = 0
    processed_lines = 0

    for line in tqdm(iter_lines(wiki_path, max_lines), desc="Reading wiki lines"):
        processed_lines += 1

        line = normalize_text(line)
        if not line:
            continue

        # Sentence split
        for sent in split_sentences(line):
            if not sent:
                continue
            if len(sent) > sent_max_len:
                continue

            # Tokenize + POS tag
            tokens = [(w, flag) for w, flag in pseg.cut(sent) if len(w) >= min_token_len]

            verb_positions = [(i, w) for i, (w, flag) in enumerate(tokens)
                              if is_pos_of(flag, verb_prefixes)]
            noun_positions = [(i, w) for i, (w, flag) in enumerate(tokens)
                              if is_pos_of(flag, noun_prefixes)]

            if not verb_positions or not noun_positions:
                continue

            # Update marginal frequencies
            for _, v in verb_positions:
                verb_counts[v] += 1
            for _, n in noun_positions:
                noun_counts[n] += 1

            # Window-based co-occurrence within sentence
            for vi, v in verb_positions:
                left = vi - window_size
                right = vi + window_size
                for ni, n in noun_positions:
                    if ni == vi:
                        continue
                    if left <= ni <= right:
                        pair_counts[(v, n)] += 1

            processed_sents += 1

            # Periodic DB flush
            if processed_sents % batch_commit == 0:
                db.upsert_counts(verb_counts, noun_counts, pair_counts)
                db.commit()
                verb_counts.clear()
                noun_counts.clear()
                pair_counts.clear()

    # Final flush
    if verb_counts or noun_counts or pair_counts:
        db.upsert_counts(verb_counts, noun_counts, pair_counts)
        db.commit()

    db.close()

    print("✅ Done building corpus DB.")
    print(f"  Lines processed: {processed_lines}")
    print(f"  Sentences processed: {processed_sents}")
    print(f"  DB saved at: {db_path}")


if __name__ == "__main__":
    main()