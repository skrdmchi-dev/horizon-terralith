import os, sys, json, glob, math
from collections import defaultdict, deque


def _build_octaves(base_amplitude, count, mods):
    amplitude = base_amplitude * (0.5 ** -(count - 1) / (0.5 ** -count - 1.0))
    out = []
    for i in range(count):
        m = mods[i] if i < len(mods) else 1.0
        if m != 0.0:
            out.append(amplitude * m)
        amplitude *= 0.5
    return out


def _parity_base_amplitude(amps):
    octaves = _build_octaves(1.0, len(amps), amps)
    target = sum(abs(a) for a in octaves)
    variance = sum((0.2702247831245211 * abs(a)) ** 2 for a in octaves)
    deviation = math.sqrt(variance)
    if deviation == 0.0:
        return 1.0
    new_norm = target * (1.0 / 3.0) / (deviation * math.sqrt(2.0))
    if new_norm == 0.0:
        return 1.0
    nonzero = [i for i, m in enumerate(amps) if m != 0.0]
    if not nonzero:
        return 1.0
    span = max(nonzero) - min(nonzero)
    old_norm = 0.5 * (1.0 / 3.0) / (0.1 * (1.0 + 1.0 / float(span + 1)))
    return old_norm / new_norm


def upgrade_noise_params(v):
    if not isinstance(v, dict) or "firstOctave" not in v or "amplitudes" not in v:
        return v
    first = int(v["firstOctave"])
    amps = [float(x) for x in v["amplitudes"]]
    if not amps:
        return {"base_octave": 0, "amplitude_modifiers": [0.0]}
    out = {}
    base = _parity_base_amplitude(amps)
    if base != 1.0:
        out["base_amplitude"] = base
    out["base_octave"] = first
    if len(amps) != 1:
        out["octave_count"] = len(amps)
    if any(a != 1.0 for a in amps):
        out["amplitude_modifiers"] = amps
    return out


FEATURE_REF_RENAMES = {
    "minecraft:patch_grass": "minecraft:grass",
    "minecraft:patch_brown_mushroom": "minecraft:brown_mushroom",
    "minecraft:patch_red_mushroom": "minecraft:red_mushroom",
    "minecraft:patch_pumpkin": "minecraft:pumpkin",
    "minecraft:chain": "minecraft:iron_chain",
}


def clamp_offset_provider(v):
    if isinstance(v, int):
        return max(-16, min(16, v))
    if isinstance(v, dict):
        out = dict(v)
        for k in ("min", "min_inclusive", "max", "max_inclusive", "max_exclusive"):
            if k in out and isinstance(out[k], int):
                out[k] = max(-16, min(16, out[k]))
        if "plateau" in out and isinstance(out["plateau"], int):
            lo = out.get("min", out.get("min_inclusive", -16))
            hi = out.get("max", out.get("max_inclusive", 16))
            if isinstance(lo, int) and isinstance(hi, int):
                out["plateau"] = min(out["plateau"], max(0, hi - lo))
        return out
    return v


def upgrade_feature_node(node):
    if isinstance(node, list):
        return [upgrade_feature_node(x) for x in node]
    if not isinstance(node, dict):
        return FEATURE_REF_RENAMES.get(node, node) if isinstance(node, str) else node

    # Fix upstream Terralith typo {"Name": "minecraft:basalt", "Properites": {...}}
    if "Name" in node and "id" not in node and ("Properites" in node or "Properties" in node or len(node) == 1):
        out = {"id": node["Name"]}
        props = node.get("Properties") or node.get("Properites")
        if props:
            out["properties"] = props
        return out

    # Upgrade legacy {firstOctave, amplitudes} inside noise/dual_noise state providers
    if "firstOctave" in node and "amplitudes" in node:
        return upgrade_noise_params(node)

    out = {k: upgrade_feature_node(v) for k, v in node.items()}

    # RuleBasedBlockStateProvider missing "type": "minecraft:rule_based"
    if "fallback" in out and "rules" in out and "type" not in out:
        out["type"] = "minecraft:rule_based"

    t = out.get("type")

    # minecraft:forest_rock -> minecraft:block_blob
    if t == "minecraft:forest_rock":
        out["type"] = "minecraft:block_blob"
        out.setdefault(
            "can_place_on",
            {
                "type": "minecraft:matching_block_tag",
                "tag": "minecraft:forest_rock_can_place_on",
            },
        )

    # minecraft:dripstone_cluster -> minecraft:speleothem_cluster
    elif t == "minecraft:dripstone_cluster":
        out["type"] = "minecraft:speleothem_cluster"
        out.setdefault("base_block", "minecraft:dripstone_block")
        out.setdefault("pointed_block", "minecraft:pointed_dripstone")
        out.setdefault("replaceable_blocks", "#minecraft:dripstone_replaceable_blocks")
        for old_k, new_k in (
            ("dripstone_block_layer_thickness", "speleothem_block_layer_thickness"),
            (
                "chance_of_dripstone_column_at_max_distance_from_center",
                "chance_of_speleothem_at_max_distance_from_center",
            ),
            (
                "max_distance_from_edge_affecting_chance_of_dripstone_column",
                "max_distance_from_edge_affecting_chance_of_speleothem",
            ),
        ):
            if old_k in out and new_k not in out:
                out[new_k] = out.pop(old_k)

    # minecraft:large_dripstone requires replaceable_blocks and no floor_to_ceiling_search_range in 26.4.1
    elif t == "minecraft:large_dripstone":
        out.setdefault("replaceable_blocks", "#minecraft:dripstone_replaceable_blocks")
        out.pop("floor_to_ceiling_search_range", None)

    # minecraft:matching_blocks with a #tag string -> minecraft:matching_block_tag
    elif t == "minecraft:matching_blocks" and isinstance(out.get("blocks"), str) and out["blocks"].startswith("#"):
        out["type"] = "minecraft:matching_block_tag"
        out["tag"] = out.pop("blocks")[1:]

    # minecraft:multiface_growth requires block in 26.4.1
    elif t == "minecraft:multiface_growth":
        out.setdefault("block", "minecraft:glow_lichen")

    # minecraft:huge_brown_mushroom / huge_red_mushroom require can_place_on in 26.4.1
    elif t == "minecraft:huge_brown_mushroom":
        out.setdefault(
            "can_place_on",
            {
                "type": "minecraft:matching_block_tag",
                "tag": "minecraft:huge_brown_mushroom_can_place_on",
            },
        )
    elif t == "minecraft:huge_red_mushroom":
        out.setdefault(
            "can_place_on",
            {
                "type": "minecraft:matching_block_tag",
                "tag": "minecraft:huge_red_mushroom_can_place_on",
            },
        )

    # minecraft:root_system requires level_test_distance in 0..=16 and max_level_deviation in 0..=64
    elif t == "minecraft:root_system":
        if "level_test_distance" not in out or not isinstance(out["level_test_distance"], int):
            out["level_test_distance"] = 0
        else:
            out["level_test_distance"] = max(0, min(16, out["level_test_distance"]))
        if "max_level_deviation" not in out or not isinstance(out["max_level_deviation"], int):
            out["max_level_deviation"] = 0
        else:
            out["max_level_deviation"] = max(0, min(64, out["max_level_deviation"]))

    # minecraft:offset placement bounds must be within [-16, 16]
    elif t == "minecraft:offset":
        for axis in ("x", "y", "z"):
            if axis in out:
                out[axis] = clamp_offset_provider(out[axis])

    # Placed feature reference renames
    if "feature" in out and isinstance(out["feature"], str):
        out["feature"] = FEATURE_REF_RENAMES.get(out["feature"], out["feature"])

    return out


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: upgrade_terralith.py <terralith_dir> [vanilla_biomes_json]")
    root = sys.argv[1]
    van_biomes = sys.argv[2] if len(sys.argv) > 2 else ""

    # 1. Build vanilla canonical feature order AND canonical decoration step
    vanilla_order = {}
    vanilla_step = {}
    vb_items = []
    if van_biomes and os.path.isdir(van_biomes):
        for bp in sorted(glob.glob(os.path.join(van_biomes, "**", "*.json"), recursive=True)):
            vb_items.append((bp, json.load(open(bp, encoding="utf-8"))))
    elif van_biomes and os.path.isfile(van_biomes):
        vb = json.load(open(van_biomes, encoding="utf-8"))
        for k, v in vb.items():
            vb_items.append((k, json.loads(v) if isinstance(v, str) else v))
    if vb_items:
        step_edges = defaultdict(lambda: defaultdict(set))
        step_nodes = defaultdict(set)
        feat_step_counts = defaultdict(lambda: defaultdict(int))
        for _, bdata in vb_items:
            for step, flist in enumerate(bdata.get("features", [])):
                if isinstance(flist, str):
                    flist = [flist]
                for f in flist:
                    step_nodes[step].add(f)
                    feat_step_counts[f][step] += 1
                for i in range(len(flist) - 1):
                    if flist[i] != flist[i + 1]:
                        step_edges[step][flist[i]].add(flist[i + 1])
        for f, sc in feat_step_counts.items():
            vanilla_step[f] = max(sc.items(), key=lambda kv: (kv[1], -kv[0]))[0]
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

    # 2. Canonicalize Terralith biome feature lists & steps ONLY when vanilla_order was provided!
    if vanilla_order:
        biome_files = sorted(glob.glob(os.path.join(root, "data", "*", "worldgen", "biome", "**", "*.json"), recursive=True))
        # First find canonical step for any custom feature appearing in >1 step
        custom_step_counts = defaultdict(lambda: defaultdict(int))
        for fp in biome_files:
            d = json.load(open(fp, encoding="utf-8"))
            feats = d.get("features")
            if not isinstance(feats, list):
                continue
            for step, flist in enumerate(feats):
                if isinstance(flist, list):
                    for f in flist:
                        if f not in vanilla_step:
                            custom_step_counts[f][step] += 1
        custom_step = {
            f: max(sc.items(), key=lambda kv: (kv[1], kv[0]))[0]
            for f, sc in custom_step_counts.items()
        }

        for fp in biome_files:
            d = json.load(open(fp, encoding="utf-8"))
            feats = d.get("features")
            if not isinstance(feats, list):
                continue
            buckets = [[] for _ in range(max(11, len(feats)))]
            for step, flist in enumerate(feats):
                if not isinstance(flist, list):
                    continue
                for f in flist:
                    target_step = vanilla_step.get(f, custom_step.get(f, step))
                    if target_step >= len(buckets):
                        buckets.extend([] for _ in range(target_step + 1 - len(buckets)))
                    buckets[target_step].append(f)
            # Trim trailing empty steps only if > 11
            while len(buckets) > 11 and not buckets[-1]:
                buckets.pop()
            new_feats = []
            for step, flist in enumerate(buckets):
                vrank = vanilla_order.get(step, {})
                uniq = list(dict.fromkeys(flist))
                ordered = sorted(uniq, key=lambda x: (0, vrank[x]) if x in vrank else (1, x))
                new_feats.append(ordered)
            d["features"] = new_feats
            with open(fp, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=2)
                f.write("\n")

    # 3. Fix overworld noise_settings: use vanilla material_rule so stone generates solidly!
    ow_ns = os.path.join(root, "data", "minecraft", "worldgen", "noise_settings", "overworld.json")
    if os.path.exists(ow_ns):
        ns_data = json.load(open(ow_ns, encoding="utf-8"))
        ns_data["material_rule"] = "minecraft:overworld"
        ns_data["default_fluid"] = "minecraft:water"
        if isinstance(ns_data.get("aquifers"), dict):
            if ns_data["aquifers"].get("surface_level") == "minecraft:overworld/upgraded/preliminary_surface_level":
                ns_data["aquifers"]["surface_level"] = "minecraft:overworld/preliminary_surface_level"
        if isinstance(ns_data.get("noise_router"), dict):
            csl = ns_data["noise_router"].get("chunk_surface_level")
            if isinstance(csl, dict) and csl.get("input") == "minecraft:overworld/upgraded/preliminary_surface_level":
                ns_data["noise_router"]["chunk_surface_level"] = "minecraft:overworld/chunk_surface_level"
        with open(ow_ns, "w", encoding="utf-8") as f:
            json.dump(ns_data, f, indent=2)
            f.write("\n")

    # Remove broken upgraded/material_rule.json and bogus 0.0 preliminary_surface_level.json
    for rel in (
        os.path.join("data", "minecraft", "worldgen", "material_rule", "overworld", "upgraded", "material_rule.json"),
        os.path.join("data", "minecraft", "worldgen", "density_function", "overworld", "upgraded", "preliminary_surface_level.json"),
    ):
        p = os.path.join(root, rel)
        if os.path.exists(p):
            os.remove(p)

    # 4. Upgrade all features & placed_features to 26.4.1 schema
    for kind in ("feature", "placed_feature"):
        for fp in sorted(glob.glob(os.path.join(root, "data", "*", "worldgen", kind, "**", "*.json"), recursive=True)):
            d = json.load(open(fp, encoding="utf-8"))
            new_d = upgrade_feature_node(d)
            if new_d != d:
                with open(fp, "w", encoding="utf-8") as f:
                    json.dump(new_d, f, indent=2)
                    f.write("\n")

    # 5. Mark terralith:* biome & structure tag entries optional (required: false) so vanilla tags never fail
    #    to load while Horizon's server registries only expose built-in biomes/structures.
    for tag_kind in ("biome", "structure"):
      for fp in sorted(glob.glob(os.path.join(root, "data", "*", "tags", "worldgen", tag_kind, "**", "*.json"), recursive=True)):
        d = json.load(open(fp, encoding="utf-8"))
        vals = d.get("values")
        if not isinstance(vals, list):
            continue
        changed = False
        new_vals = []
        for entry in vals:
            if isinstance(entry, str) and (entry.startswith("terralith:") or entry.startswith("#terralith:")):
                new_vals.append({"id": entry, "required": False})
                changed = True
            elif isinstance(entry, dict):
                eid = entry.get("id", "")
                if (eid.startswith("terralith:") or eid.startswith("#terralith:")) and entry.get("required") is not False:
                    e2 = dict(entry)
                    e2["required"] = False
                    new_vals.append(e2)
                    changed = True
                else:
                    new_vals.append(entry)
            else:
                new_vals.append(entry)
        if changed:
            d["values"] = new_vals
            with open(fp, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=2)
                f.write("\n")

    # 6. Upgrade 1.21.1 recipes, predicates, and loot tables to 26.4.1 schema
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
