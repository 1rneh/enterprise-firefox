# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

import pytest
from mozunit import main
from taskgraph.task import Task
from taskgraph.util.yaml import load_yaml

from gecko_taskgraph import TEST_CONFIGS
from gecko_taskgraph.target_tasks import (
    ENTERPRISE_DISABLED_TESTS,
    is_skipped_on_enterprise,
)

# What a push to enterprise-firefox runs on every enterprise test platform.
# Changing a test set, a platform or ENTERPRISE_DISABLED_TESTS has to update
# this list, so that the change is visible in review and in merges.
ENTERPRISE_PUSH_SUITES = {
    "enterprise-end2end-current",
    "enterprise-end2end-main",
    "enterprise-end2end-minimal",
    "gtest",
    "marionette-enterprise",
    "marionette-integration",
    "mochitest-plain",
    "xpcshell",
}


@pytest.fixture(scope="module")
def test_sets():
    return load_yaml(TEST_CONFIGS, "test-sets.yml")


@pytest.fixture(scope="module")
def test_platforms():
    return load_yaml(TEST_CONFIGS, "test-platforms.yml")


def test_every_enterprise_test_set_is_used(test_sets, test_platforms):
    """A set that no platform lists silently runs nothing, which is how
    upstream's `linux-enterprise-tests` ended up shadowed by a fork-only set."""
    used = {s for cfg in test_platforms.values() for s in cfg["test-sets"]}
    unused = {name for name in test_sets if "enterprise" in name} - used
    assert not unused, f"Enterprise test sets not used by any platform: {unused}"


def test_enterprise_platforms_use_defined_sets(test_sets, test_platforms):
    for platform, cfg in test_platforms.items():
        if "enterprise" not in platform:
            continue
        missing = set(cfg["test-sets"]) - set(test_sets)
        assert not missing, f"{platform} lists undefined test sets: {missing}"


def test_disabled_tests_are_enterprise_suites(test_sets, test_platforms):
    """A typo or an upstream rename must not leave a stale entry that silently
    stops disabling anything."""
    enabled = {
        name
        for platform, cfg in test_platforms.items()
        if "enterprise" in platform
        for test_set in cfg["test-sets"]
        for name in test_sets[test_set]
    }
    unknown = ENTERPRISE_DISABLED_TESTS - enabled
    assert not unknown, f"Disabled tests not in any enterprise test set: {unknown}"


def _enterprise_platforms(test_platforms):
    return sorted(p for p in test_platforms if "enterprise" in p)


def test_enterprise_platforms_are_found(test_platforms):
    assert len(_enterprise_platforms(test_platforms)) == 6


def test_suites_run_by_a_push(test_sets, test_platforms):
    for platform in _enterprise_platforms(test_platforms):
        names = {
            name
            for test_set in test_platforms[platform]["test-sets"]
            for name in test_sets[test_set]
        }
        running = {
            name
            for name in names
            if not is_skipped_on_enterprise(
                Task(
                    kind="test",
                    label=f"test-{platform}-{name}",
                    attributes={"test_platform": platform, "unittest_try_name": name},
                    task={},
                )
            )
        }
        assert running == ENTERPRISE_PUSH_SUITES, platform


if __name__ == "__main__":
    main()
