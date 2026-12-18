/* Any copyright is dedicated to the Public Domain.
   https://creativecommons.org/publicdomain/zero/1.0/ */

"use strict";

const { EnterpriseRole } = ChromeUtils.importESModule(
  "resource://gre/modules/EnterpriseRole.sys.mjs"
);

const CHROME_URL = "chrome://browser/content/browser.xhtml";

function withRole(role, fn) {
  const realRole = EnterpriseRole.role;
  EnterpriseRole.setRoleForTesting(role);
  try {
    return fn();
  } finally {
    EnterpriseRole.setRoleForTesting(realRole);
  }
}

function handleChromeFlag() {
  const cmdLine = Cu.createCommandLine(
    ["-chrome", CHROME_URL],
    Services.dirsvc.get("CurWorkD", Ci.nsIFile),
    Ci.nsICommandLine.STATE_REMOTE_EXPLICIT
  );
  Cc["@mozilla.org/browser/clh;1"]
    .getService(Ci.nsICommandLineHandler)
    .handle(cmdLine);
  return cmdLine;
}

function windowCount() {
  return [...Services.wm.getEnumerator(null)].length;
}

add_task(async function test_chrome_flag_ignored_in_felt_ui() {
  const before = windowCount();
  const cmdLine = withRole(EnterpriseRole.ROLE_LAUNCHER, handleChromeFlag);
  Assert.ok(cmdLine.preventDefault, "The --chrome flag is consumed");
  Assert.equal(windowCount(), before, "No window is opened in Felt UI");
});

add_task(async function test_chrome_flag_opens_window_outside_felt_ui() {
  const newWinPromise = BrowserTestUtils.domWindowOpenedAndLoaded();
  withRole(EnterpriseRole.ROLE_LAUNCHERLESS, handleChromeFlag);
  const win = await newWinPromise;
  Assert.equal(
    win.document.documentURI,
    CHROME_URL,
    "The --chrome window opens outside Felt UI"
  );
  await BrowserTestUtils.closeWindow(win);
});
