//! Terralith Horizon Bridge (MIT wrapper; Terralith data remains © Stardust Labs).
//! Standalone Horizon mod — zero physblock dependency.
//! Run `install-terralith.ps1` to download the unmodified official Modrinth Terralith jar
//! and locally upgrade it into `<instance>/new-world-datapacks/terralith/` for Horizon 26.4.1.

use mod_api::{Hooks, Registrar, RegistrationContext};

#[derive(Default)]
struct TerralithHorizon;

#[mod_api::horizon_mod]
impl Hooks for TerralithHorizon {
    fn register(&self, _r: &mut dyn Registrar, _cx: &RegistrationContext) {}
}
