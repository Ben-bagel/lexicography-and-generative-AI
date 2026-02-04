import math
import sqlite3
import pandas as pd
import yaml

# ====== 读取配置 ======
cfg = yaml.safe_load(open("configs/default.yaml", "r", encoding="utf-8"))
db_path = cfg["paths"]["db_path"]
template_verbs = set(cfg["filters"]["template_verbs"])

# ====== 连接数据库 ======
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# ====== 计算语料中所有动词-名词共现总次数 N ======
cur.execute("SELECT SUM(freq) FROM freq_pair")
N = cur.fetchone()[0]

print(f"Total V-N co-occurrence count (N): {N}")

# ====== 读取 LLM 生成的搭配 ======
df = pd.read_csv("data/llm/collocations.csv")

results = []

for _, row in df.iterrows():
    verb = str(row["verb"]).strip()
    noun = str(row["noun"]).strip()

    # --- 查询词频 ---
    cur.execute("SELECT freq FROM freq_verb WHERE verb=?", (verb,))
    res = cur.fetchone()
    freq_verb = res[0] if res else 0

    cur.execute("SELECT freq FROM freq_noun WHERE noun=?", (noun,))
    res = cur.fetchone()
    freq_noun = res[0] if res else 0

    cur.execute("SELECT freq FROM freq_pair WHERE verb=? AND noun=?", (verb, noun))
    res = cur.fetchone()
    freq_pair = res[0] if res else 0

    # --- PMI 计算（正确尺度） ---
    if freq_pair > 0 and freq_verb > 0 and freq_noun > 0:
        pmi = math.log((freq_pair * N) / (freq_verb * freq_noun))
    else:
        pmi = float("-inf")

    # --- 动词生产力（搭配过多少不同名词）---
    cur.execute("SELECT COUNT(*) FROM freq_pair WHERE verb=?", (verb,))
    productivity = cur.fetchone()[0]

    template_flag = 1 if verb in template_verbs else 0

    # ===== 分类规则 =====
    if freq_pair == 0:
        label = "Rejected"
    elif pmi < 0:
        label = "Needs Review"
    else:
        label = "Accepted"

    results.append([
        verb, noun, freq_pair, freq_verb, freq_noun,
        round(pmi, 4), productivity, template_flag, label
    ])

conn.close()

# ===== 输出结果 =====
out_df = pd.DataFrame(results, columns=[
    "verb", "noun", "freq_pair", "freq_verb", "freq_noun",
    "PMI", "verb_productivity", "template_flag", "label"
])

out_df.to_csv("data/output/results.csv", index=False)
print("✅ Done. Results saved to data/output/results.csv")