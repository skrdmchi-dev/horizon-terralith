<p align="center">
  <img src="docs/images/title.png" alt="Terralith for Horizon" width="580">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Horizon-26.4.1-blue?style=for-the-badge" alt="Horizon 26.4.1">
  <img src="https://img.shields.io/badge/Biomes-95%2B%20Overworld%20Biomes-brightgreen?style=for-the-badge" alt="95+ Biomes">
  <img src="https://img.shields.io/badge/Tectonic-Terratonic%20Ready-blueviolet?style=for-the-badge" alt="Terratonic Ready">
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="MIT License">
</p>

<p align="center">
  <b>Over 95 handcrafted overworld biomes, updated vanilla terrain, custom cave biomes, and iconic structures (Mage Towers, Fortified Villages, Skylands) — fully upgraded for Horizon 26.4.1.</b>
</p>

---

## Showcase

<p align="center">
  <img src="docs/images/terralith_alpine_highlands.png" alt="Terralith Alpine Highlands, Village, Mage Tower, and Stone Arch at 48 Chunks" width="88%">
  <br>
  <em>48-chunk Horizon panorama of Terralith Alpine Highlands: autumn-tinted spruce forests, a riverside village, a distant Mage Tower, soaring peaks, and a natural stone cliff arch.</em>
</p>

<p align="center">
  <img src="docs/images/terralith_valley_vista.png" alt="Terralith Morning Forest Valley Vista" width="88%">
  <br>
  <em>Rolling mixed-forest hills, rocky outcrops, and winding rivers stretching smoothly to the horizon with zero missing-stone or tag errors.</em>
</p>

---

## What's Upgraded for Horizon 26.4.1

Running a legacy 1.21.1 Terralith pack directly on Horizon `26.4.1` hits schema mismatches, missing underground stone, broken biome/structure tags, and feature-order cycles. This repo's [`upgrade_terralith.py`](upgrade_terralith.py) pipeline fixes all of them cleanly:

- **Solid Underground Stone:** Sets `overworld.json` to Horizon 26.4.1's `minecraft:overworld` material rule, `minecraft:water` default fluid, and real `preliminary_surface_level` / `chunk_surface_level` density references.
- **100+ Placed &amp; Configured Features Upgraded:** Converts `RuleBasedBlockStateProvider`, `NormalNoise` parity parameters, `forest_rock` &rarr; `block_blob`, `dripstone_cluster` &rarr; `speleothem_cluster`, `large_dripstone`, `multiface_growth`, `huge_*_mushroom`, `root_system`, `offset` clamps, and `chain` &rarr; `iron_chain`.
- **Zero Tag Load Errors:** Marks custom `terralith:*` entries in biome &amp; structure tags optional so vanilla tags (`minecraft:is_overworld`, `minecraft:has_structure/stronghold`, village maps, etc.) load with zero errors.
- **Cycle-Free Feature Ordering:** Canonicalizes biome decoration feature order against Horizon's vanilla biomes so `FeatureSorter` never throws cycles.

---

## Installation

1. Obtain the official **Terralith** datapack from [Stardust Labs on Modrinth](https://modrinth.com/datapack/terralith).
2. Upgrade it for Horizon `26.4.1` using `upgrade_terralith.py` (passing Horizon's `26.4.1` vanilla biome directory as the optional 2nd argument to preserve canonical feature ordering):
   ```powershell
   python upgrade_terralith.py <path-to-terralith-folder> <path-to-horizon-26.4.1-biomes>
   ```
3. Copy the upgraded `terralith/` folder into `<your-horizon-instance>/new-world-datapacks/terralith/`.
4. Optionally pair with **Horizon Tectonic** (`-WithTerralith`) for **Terratonic** continents + Terralith biomes!

---

## Credits &amp; License

- Original worldgen pack: **Terralith** by **Stardust Labs**.
- Horizon `26.4.1` upgrader &amp; companion wrapper. Licensed under **MIT**.
