# Terralith for Horizon

Standalone Horizon integration for [Terralith](https://modrinth.com/datapack/terralith) by **Stardust Labs**.
Works completely standalone — **zero `physblock` or Create dependency**, and compatible alongside `physblock` + Create addons.

## License & Attribution
- **Terralith** is created by **Stardust Labs** (`https://modrinth.com/datapack/terralith`) and licensed under the **Stardust Labs License** (which prohibits redistributing modified copies).
- Accordingly, **no Terralith files or jars are committed to or redistributed by this repository**.
- Instead, `install-terralith.ps1` downloads the **unmodified official Modrinth release** (`Terralith_1.21.1_v2.6.2_Neoforge.jar`, verified by SHA-512), runs Horizon's own `horizon-port-pack upgrade-datapack` locally on your machine, canonicalizes 26.4.1 biome feature step ordering and loot/recipe/predicate formats locally, and installs it into `<instance>/new-world-datapacks/terralith/`.

## Usage
```powershell
.\install-terralith.ps1 -InstanceDir "$env:APPDATA\horizon\instances\<your-instance>"
```
Once installed, every new world created in that Horizon instance automatically enables `[file/terralith (world)]` (and you can toggle it in **Create New World → Data Packs**).

### Using with Tectonic (Terratonic combo)
After installing Terralith, run `horizon-tectonic`'s installer with `-WithTerralith` to activate Tectonic's `overlay.terratonic` compatibility layer on top of Terralith.
