/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at http://mozilla.org/MPL/2.0/. */

#ifndef mozilla_EnterpriseRole_h
#define mozilla_EnterpriseRole_h

#include <stdint.h>

#include "mozilla/Assertions.h"

#ifdef MOZ_ENTERPRISE
extern "C" {
uint8_t felt_get_role();
void felt_init_role(uint8_t aRole);
}
#endif

namespace mozilla::EnterpriseRole {

// Keep in sync with the Role enum in toolkit/components/felt/rust/src/role.rs
// and the values in toolkit/modules/EnterpriseRole.sys.mjs.
enum class Role : uint8_t {
  // Not an enterprise build.
  None,
  // The process that starts and supervises the managed application.
  Launcher,
  // The application started by the launcher, e.g. the managed Firefox.
  ManagedApplication,
  // An enterprise build running without depending on a launcher, for
  // development and automation.
  Launcherless,
};

#ifdef MOZ_ENTERPRISE
constexpr uint8_t kRoleUnset = 0xff;

// The role is set early in startup (child processes inherit it from their
// parent), so reading it before that is a bug.
inline Role GetRole() {
  uint8_t role = felt_get_role();
  MOZ_RELEASE_ASSERT(role != kRoleUnset,
                     "The enterprise role was read before it was set");
  return static_cast<Role>(role);
}

// For entry points that do not go through XRE_main() or
// XRE_InitChildProcess(), like xpcshell and gtests.
inline void InitRole(Role aRole) {
  felt_init_role(static_cast<uint8_t>(aRole));
}
#else
inline constexpr Role GetRole() { return Role::None; }
inline void InitRole(Role) {}
#endif

inline bool IsLauncher() { return GetRole() == Role::Launcher; }
inline bool IsManagedApplication() {
  return GetRole() == Role::ManagedApplication;
}
inline bool IsLauncherless() { return GetRole() == Role::Launcherless; }

// Whether this process takes part in the launcher / managed application
// relationship, as opposed to a regular Firefox or a launcherless run.
inline bool IsManaged() { return IsLauncher() || IsManagedApplication(); }

}  // namespace mozilla::EnterpriseRole

#endif  // mozilla_EnterpriseRole_h
