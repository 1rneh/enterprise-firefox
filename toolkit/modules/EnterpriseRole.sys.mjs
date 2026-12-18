/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at http://mozilla.org/MPL/2.0/. */

import { AppConstants } from "resource://gre/modules/AppConstants.sys.mjs";

const ROLE_NONE = "none";
const ROLE_LAUNCHER = "launcher";
const ROLE_MANAGED_APPLICATION = "managedApplication";
const ROLE_LAUNCHERLESS = "launcherless";

let gRole = null;

/**
 * The role of the current process in an enterprise deployment. This is safe to
 * use in every build: it is "none" unless MOZ_ENTERPRISE is set.
 *
 * Keep in sync with toolkit/xre/EnterpriseRole.h.
 */
export const EnterpriseRole = {
  /** Not an enterprise build. */
  ROLE_NONE,
  /** The process that starts and supervises the managed application. */
  ROLE_LAUNCHER,
  /** The application started by the launcher, e.g. the managed Firefox. */
  ROLE_MANAGED_APPLICATION,
  /**
   * An enterprise build running without depending on a launcher, for
   * development and automation.
   */
  ROLE_LAUNCHERLESS,

  /**
   * The role of the process, read once and cached. Throws in an enterprise
   * build if the role was not set yet, which is a bug.
   *
   * @type {string}
   */
  get role() {
    if (gRole === null) {
      gRole = AppConstants.MOZ_ENTERPRISE ? Services.felt.role : ROLE_NONE;
    }
    return gRole;
  },

  get isLauncher() {
    return this.role === ROLE_LAUNCHER;
  },

  get isManagedApplication() {
    return this.role === ROLE_MANAGED_APPLICATION;
  },

  get isLauncherless() {
    return this.role === ROLE_LAUNCHERLESS;
  },

  /**
   * Whether this process takes part in the launcher / managed application
   * relationship, as opposed to a regular Firefox or a launcherless run.
   *
   * @type {boolean}
   */
  get isManaged() {
    return this.isLauncher || this.isManagedApplication;
  },

  /**
   * Override the role in tests.
   *
   * @param {string|null} role
   *   One of the ROLE_* values, or null to read it again from the platform.
   */
  setRoleForTesting(role) {
    if (!Cu.isInAutomation) {
      throw new Error("setRoleForTesting is only available in automation");
    }
    gRole = role;
  },
};
