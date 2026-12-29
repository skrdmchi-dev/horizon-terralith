import os, sys, json, glob
from collections import defaultdict, deque

def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: upgrade_terralith.py <terralith_dir> [vanilla_biomes_json]")
    root = sys.argv[1]
    van_biomes = sys.argv[2] if len(sys.argv) > 2 else ""

    # 1. Build vanilla canonical feature order per decoration step
    vanilla_order = {}
    if van_biomes and os.path.exists(van_biomes):
        vb = json.load(open(van_biomes, encoding="utf-8"))
        step_edges = defaultdict(lambda: defaultdict(set))
        step_nodes = defaultdict(set)
        for _, bdata in vb.items():
            if isinstance(bdata, str):
                bdata = json.loads(bdata)
            for step, flist in enumerate(bdata.get("features", [])):
                if isinstance(flist, str):
                    flist = [flist]
                for f in flist:
                    step_nodes[step].add(f)
                for i in range(len(flist) - 1):
                    if flist[i] != flist[i + 1]:
                        step_edges[step][flist[i]].add(flist[i + 1])
        for step, nodes in step_nodes.items():
            indeg = {n: 0 for n in nodes}
            for u, vs in step_edges[step].items():
                for v in vs:
                    indeg[v] += 1
            q = deque(sorted(n for n, d in indeg.items() if d == 0))
            order = []
            while q:
                u = q.popleft()
                order.append(u)
                for v in sorted(step_edges[step][u]):
                    indeg[v] -= 1
                    if indeg[v] == 0:
                        q.append(v)
            for n in sorted(nodes):
                if n not in order:
                    order.append(n)
            vanilla_order[step] = {f: i for i, f in enumerate(order)}

    # 2. Canonicalize Terralith biome feature lists to prevent 26.4.1 FeatureSorter cycles
    for fp in sorted(glob.glob(os.path.join(root, "data", "*", "worldgen", "biome", "**", "*.json"), recursive=True)):
        d = json.load(open(fp, encoding="utf-8"))
        feats = d.get("features")
        if not isinstance(feats, list):
            continue
        new_feats = []
        for step, flist in enumerate(feats):
            if not isinstance(flist, list):
                new_feats.append(flist)
                continue
            vrank = vanilla_order.get(step, {})
            uniq = list(dict.fromkeys(flist))
            ordered = sorted(uniq, key=lambda x: (0, vrank[x]) if x in vrank else (1, x))
            new_feats.append(ordered)
        d["features"] = new_feats
        with open(fp, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)
            f.write("\n")

    # 3. Upgrade 1.21.1 recipes, predicates, and loot tables to 26.4.1 schema
    def fix_provider(v):
        if isinstance(v, dict):
            if "min" in v and "max" in v and "type" not in v:
                return {"type": "minecraft:uniform", "min": fix_provider(v["min"]), "max": fix_provider(v["max"])}
            return {k: fix_provider(val) for k, val in v.items()}
        if isinstance(v, list):
            return [fix_provider(x) for x in v]
        return v

    def fix_loot_obj(obj):
        if isinstance(obj, list):
            return [fix_loot_obj(x) for x in obj]
        if not isinstance(obj, dict):
            return "minecraft:iron_chain" if obj == "minecraft:chain" else obj
        out = {}
        for k, v in obj.items():
            if k == "condition" and "type" not in obj:
                out["type"] = v
            elif k == "function" and "type" not in obj:
                out["type"] = v
            elif k in ("rolls", "bonus_rolls", "count", "damage", "levels"):
                out[k] = fix_provider(fix_loot_obj(v))
            else:
                out[k] = fix_loot_obj(v)
        if out.get("type") == "minecraft:tag" and "name" in out and "items" not in out:
            name = out.pop("name")
            out["items"] = name if name.startswith("#") else "#" + name
        return out

    def conv_ing(v):
        if isinstance(v, dict):
            if "item" in v: return v["item"]
            if "tag" in v: return "#" + v["tag"]
        if isinstance(v, list):
            return [conv_ing(x) for x in v]
        return v

    for fp in glob.glob(os.path.join(root, "data", "*", "recipe", "**", "*.json"), recursive=True):
        d = json.load(open(fp, encoding="utf-8"))
        if isinstance(d.get("key"), dict):
            d["key"] = {k: conv_ing(v) for k, v in d["key"].items()}
        if isinstance(d.get("ingredients"), list):
            d["ingredients"] = [conv_ing(x) for x in d["ingredients"]]
        for fld in ("ingredient", "template", "base", "addition"):
            if fld in d:
                d[fld] = conv_ing(d[fld])
        json.dump(d, open(fp, "w", encoding="utf-8"), indent=2)

    for folder in ("predicate", "loot_table"):
        for fp in glob.glob(os.path.join(root, "data", "*", folder, "**", "*.json"), recursive=True):
            d = fix_loot_obj(json.load(open(fp, encoding="utf-8")))
            json.dump(d, open(fp, "w", encoding="utf-8"), indent=2)

if __name__ == "__main__":
    main()
