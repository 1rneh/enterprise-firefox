/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! The role of the current process, as seen by shared Firefox code through
//! mozilla/EnterpriseRole.h and EnterpriseRole.sys.mjs.

use log::{error, trace};
use std::env;
use std::sync::OnceLock;

/// Must stay in sync with mozilla::EnterpriseRole::Role.
#[repr(u8)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Role {
    None = 0,
    Launcher = 1,
    ManagedApplication = 2,
    Launcherless = 3,
}

pub const ROLE_UNSET: u8 = 0xff;

/// Child processes cannot recompute the role from the command line, so the
/// parent exports it here. The parent never reads it back: it always derives
/// the role from its own command line.
const ROLE_ENV: &str = "MOZ_ENTERPRISE_ROLE";

static ROLE: OnceLock<Role> = OnceLock::new();

impl Role {
    const ALL: [Role; 4] = [
        Role::None,
        Role::Launcher,
        Role::ManagedApplication,
        Role::Launcherless,
    ];

    pub fn as_str(self) -> &'static str {
        match self {
            Role::None => "none",
            Role::Launcher => "launcher",
            Role::ManagedApplication => "managedApplication",
            Role::Launcherless => "launcherless",
        }
    }

    fn parse(value: &str) -> Option<Role> {
        Role::ALL.into_iter().find(|role| role.as_str() == value)
    }

    fn from_u8(value: u8) -> Option<Role> {
        Role::ALL.into_iter().find(|role| *role as u8 == value)
    }

    /// `felt_flag` is `-felt`, `chrome_flag` is `-chrome` and `bypass` is an
    /// honoured MOZ_BYPASS_FELT. `-chrome` and the bypass both mean the
    /// process runs without depending on a launcher.
    pub fn compute(felt_flag: bool, chrome_flag: bool, bypass: bool) -> Role {
        if felt_flag && !chrome_flag {
            Role::ManagedApplication
        } else if bypass || chrome_flag {
            Role::Launcherless
        } else {
            Role::Launcher
        }
    }
}

pub fn get() -> Option<Role> {
    ROLE.get().copied()
}

/// Setting the same role again is a no-op, setting a different one is a
/// programming error.
pub fn set(role: Role) {
    trace!("role::set({:?})", role);
    let current = *ROLE.get_or_init(|| role);
    assert_eq!(
        current, role,
        "Enterprise role already set to {:?}, cannot change it to {:?}",
        current, role
    );
    env::set_var(ROLE_ENV, role.as_str());
}

#[no_mangle]
pub extern "C" fn felt_get_role() -> u8 {
    get().map_or(ROLE_UNSET, |role| role as u8)
}

#[no_mangle]
pub extern "C" fn felt_init_role(role: u8) {
    match Role::from_u8(role) {
        Some(role) => set(role),
        None => panic!("Invalid enterprise role {}", role),
    }
}

/// For child processes: take over the role of the parent process. Returns
/// false if the parent did not pass a valid one.
#[no_mangle]
pub extern "C" fn felt_init_child_role() -> bool {
    match env::var(ROLE_ENV).ok().as_deref().and_then(Role::parse) {
        Some(role) => {
            set(role);
            true
        }
        None => {
            error!("felt_init_child_role(): missing or invalid {}", ROLE_ENV);
            false
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn compute_launcher() {
        assert_eq!(Role::compute(false, false, false), Role::Launcher);
    }

    #[test]
    fn compute_managed_application() {
        assert_eq!(Role::compute(true, false, false), Role::ManagedApplication);
        assert_eq!(Role::compute(true, false, true), Role::ManagedApplication);
    }

    #[test]
    fn compute_launcherless() {
        assert_eq!(Role::compute(false, false, true), Role::Launcherless);
        assert_eq!(Role::compute(false, true, false), Role::Launcherless);
        assert_eq!(Role::compute(true, true, false), Role::Launcherless);
    }

    #[test]
    fn string_and_integer_round_trips() {
        for role in Role::ALL {
            assert_eq!(Role::parse(role.as_str()), Some(role));
            assert_eq!(Role::from_u8(role as u8), Some(role));
        }
        assert_eq!(Role::parse("felt"), None);
        assert_eq!(Role::from_u8(ROLE_UNSET), None);
    }
}
