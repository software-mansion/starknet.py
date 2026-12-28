import pytest

from starknet_py.common import create_sierra_compiled_contract
from starknet_py.hash.sierra_class_hash import compute_sierra_class_hash
from starknet_py.tests.e2e.fixtures.misc import load_contract


@pytest.mark.parametrize(
    "contract_name, expected_class_hash",
    # fmt: off
    [
        ("Account", 0x1a4ffbaab30c163fc8e98124a34b903c8de781d5f2a2d17155a51f09b46b52e),
        ("ERC20", 0x3e9601b315d2b5a87238361f9747f791e18cc2b2ac39755df1521d2bd45259f),
        ("HelloStarknet", 0x550a0d47e5c559ccc91fb50b219abf89420b61c755f79831c6ff7ac7fb42519),
        ("MinimalContract", 0x400372a922cd4a10d7494b4129f622130837066fca905f4d784a6d7618fe8f3),
        ("TestContract", 0x3fc43038b09cc369f654a5b2f8b5cf324512466ddae32e2921f22e800fb7bbf),
        ("TokenBridge", 0x751e8491fdcbdc1f793cd62d69b81870b622c6b541a4d357790bba979e90796),
    ],
    # fmt: on
)
def test_compute_sierra_class_hash(contract_name, expected_class_hash):
    sierra_contract_class_str = load_contract(
        contract_name=contract_name, package="contracts_v2"
    )["sierra"]

    sierra_contract_class = create_sierra_compiled_contract(sierra_contract_class_str)
    class_hash = compute_sierra_class_hash(sierra_contract_class)

    assert class_hash == expected_class_hash
