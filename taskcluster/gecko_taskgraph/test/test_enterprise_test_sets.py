# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

import pytest
from mozunit import main
from taskgraph.util.yaml import load_yaml

from gecko_taskgraph import TEST_CONFIGS
from gecko_taskgraph.target_tasks import ENTERPRISE_DISABLED_TESTS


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


if __name__ == "__main__":
    main()
