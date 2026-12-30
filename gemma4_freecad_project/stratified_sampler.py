import json, random
from collections import defaultdict

def stratified_split(in_path="engineering_physics_v3_30k.jsonl",
                     train_out="train_3k.jsonl",
                     val_out="val_150.jsonl",
                     total_target=3000,
                     val_ratio=0.05,
                     seed=42):
    random.seed(seed)
    buckets = defaultdict(list)
    with open(in_path, encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            buckets[item.get("_type", "unknown")].append(item)

    total_pool = sum(len(v) for v in buckets.values())
    sampled = []
    for t, items in buckets.items():
        quota = min(len(items), max(1, round(total_target * len(items) / total_pool)))
        sampled.extend(random.sample(items, quota))

    random.shuffle(sampled)
    sampled = sampled[:total_target]
    val_count = int(len(sampled) * val_ratio)
    val_set = sampled[:val_count]
    train_set = sampled[val_count:]

    for path, dataset in [(train_out, train_set), (val_out, val_set)]:
        with open(path, "w", encoding="utf-8") as f:
            for item in dataset:
                item.pop("_type", None)
                f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"[✓] Eğitim seti: {len(train_set)} örnek -> {train_out}")
    print(f"[✓] Doğrulama seti: {len(val_set)} örnek -> {val_out}")

if __name__ == "__main__":
    stratified_split()