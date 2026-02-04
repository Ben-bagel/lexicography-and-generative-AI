import pandas as pd

RESULTS_PATH = "data/output/results.csv"

def main():
    df = pd.read_csv(RESULTS_PATH)

    # 统一一下列名（防止大小写/空格）
    df.columns = [c.strip() for c in df.columns]

    total = len(df)
    counts = df["label"].value_counts()

    # ===== 1) 总体分布 =====
    print("===== Overall counts =====")
    print(f"Total collocations: {total}")
    for k in ["Accepted", "Needs Review", "Rejected"]:
        v = int(counts.get(k, 0))
        pct = (v / total * 100) if total else 0
        print(f"{k:12s}: {v:4d} ({pct:5.1f}%)")

    # ===== 2) 组内统计（论文表格用） =====
    metrics = [
        "freq_pair", "PMI", "freq_verb", "freq_noun",
        "verb_productivity", "template_flag"
    ]
    existing_metrics = [m for m in metrics if m in df.columns]

    summary = df.groupby("label")[existing_metrics].agg(["mean", "median", "min", "max"])
    print("\n===== Group summary =====")
    print(summary)

    # 保存 summary（扁平化列名）
    out_summary_path = "data/output/summary_stats.csv"
    summary_flat = summary.copy()
    summary_flat.columns = [f"{a}_{b}" for a, b in summary_flat.columns]
    summary_flat.to_csv(out_summary_path)
    print(f"\n✅ Saved summary table to: {out_summary_path}")

    # ===== 3) 抽样例子（论文展示用） =====
    print("\n===== Sample examples (top by freq_pair) =====")
    show_cols = [c for c in ["verb", "noun", "freq_pair", "PMI", "verb_productivity", "template_flag"] if c in df.columns]

    for label in ["Accepted", "Needs Review", "Rejected"]:
        sub = df[df["label"] == label].copy()
        if sub.empty:
            print(f"\n--- {label} --- (no rows)")
            continue

        # Accepted/Review 按 freq_pair 降序；Rejected 就按原样（多为 0）
        if "freq_pair" in sub.columns:
            sub = sub.sort_values(by="freq_pair", ascending=False)

        print(f"\n--- {label} (top 20) ---")
        print(sub[show_cols].head(20).to_string(index=False))

    # ===== 4) 专门导出 Needs Review（你做人工分析用） =====
    review_path = "data/output/needs_review.csv"
    df[df["label"] == "Needs Review"].to_csv(review_path, index=False)
    print(f"\n✅ Saved Needs Review list to: {review_path}")

if __name__ == "__main__":
    main()