import json
from typing import cast

import pytest

from starknet_py.abi.v2 import Abi, AbiParser
from starknet_py.cairo.data_types import UintType
from starknet_py.constants import FIELD_PRIME
from starknet_py.serialization.factory import serializer_for_function_v1
from starknet_py.tests.e2e.fixtures.misc import load_contract


@pytest.mark.parametrize(
    "contract_name",
    [
        "AbiTypes",
        "Account",
        "ERC20",
        "Hello2",
        "HelloStarknet",
        "MinimalContract",
        "NewSyntaxTestContract",
        "TestContract",
        "TestEnum",
        "TestOption",
        "TokenBridge",
        "l1_l2",
    ],
)
def test_abi_parse(contract_name):
    abi = json.loads(
        load_contract(
            contract_name=contract_name,
            package="contracts_v2",
        )["sierra"]
    )["abi"]

    parser = AbiParser(abi)
    parsed_abi = parser.parse()

    assert isinstance(parsed_abi, Abi)


def test_bounded_int_parse_pre_2_8_0():
    abi_list = [
        {
            "type": "struct",
            "name": "core::circuit::u384",
            "members": [
                {
                    "name": "limb0",
                    "type": "core::internal::BoundedInt::<0, 79228162514264337593543950335>",
                },
                {
                    "name": "limb1",
                    "type": "core::internal::BoundedInt::<0, 79228162514264337593543950335>",
                },
                {
                    "name": "limb2",
                    "type": "core::internal::BoundedInt::<0, 79228162514264337593543950335>",
                },
                {
                    "name": "limb3",
                    "type": "core::internal::BoundedInt::<0, 79228162514264337593543950335>",
                },
            ],
        }
    ]

    parser = AbiParser(abi_list)
    parsed_abi = parser.parse()

    assert isinstance(parsed_abi, Abi)

    uint = cast(
        UintType, parsed_abi.defined_structures["core::circuit::u384"].types["limb0"]
    )
    assert uint.bits == 96


def test_bounded_int_parse_post_2_8_0():
    abi_list = [
        {
            "type": "struct",
            "name": "core::circuit::u384",
            "members": [
                {
                    "name": "limb0",
                    "type": "core::internal::bounded_int::BoundedInt::<0, 79228162514264337593543950335>",
                },
                {
                    "name": "limb1",
                    "type": "core::internal::bounded_int::BoundedInt::<0, 79228162514264337593543950335>",
                },
                {
                    "name": "limb2",
                    "type": "core::internal::bounded_int::BoundedInt::<0, 79228162514264337593543950335>",
                },
                {
                    "name": "limb3",
                    "type": "core::internal::bounded_int::BoundedInt::<0, 79228162514264337593543950335>",
                },
            ],
        }
    ]

    parser = AbiParser(abi_list)
    parsed_abi = parser.parse()

    assert isinstance(parsed_abi, Abi)

    uint = cast(
        UintType, parsed_abi.defined_structures["core::circuit::u384"].types["limb0"]
    )
    assert uint.bits == 96


def test_generic_types_with_different_arguments():
    # Subset of the Pyth oracle ABI, where the same generic enum is used with different arguments.
    # https://github.com/pyth-network/pyth-crosschain/blob/main/target_chains/starknet/sdk/js/src/abi/pyth.json
    price = "pyth::pyth::interface::Price"
    price_feed = "pyth::pyth::interface::PriceFeed"
    unsafe_error = "pyth::pyth::errors::GetPriceUnsafeError"
    price_result = f"core::result::Result::<{price}, {unsafe_error}>"
    price_feed_result = f"core::result::Result::<{price_feed}, {unsafe_error}>"

    def result_enum(name: str, ok_type: str) -> dict:
        return {
            "type": "enum",
            "name": name,
            "variants": [
                {"name": "Ok", "type": ok_type},
                {"name": "Err", "type": unsafe_error},
            ],
        }

    abi = [
        {
            "type": "struct",
            "name": "core::integer::u256",
            "members": [
                {"name": "low", "type": "core::integer::u128"},
                {"name": "high", "type": "core::integer::u128"},
            ],
        },
        {
            "type": "struct",
            "name": price,
            "members": [
                {"name": "price", "type": "core::integer::i64"},
                {"name": "conf", "type": "core::integer::u64"},
                {"name": "expo", "type": "core::integer::i32"},
                {"name": "publish_time", "type": "core::integer::u64"},
            ],
        },
        {
            "type": "struct",
            "name": price_feed,
            "members": [
                {"name": "id", "type": "core::integer::u256"},
                {"name": "price", "type": price},
                {"name": "ema_price", "type": price},
            ],
        },
        {
            "type": "enum",
            "name": unsafe_error,
            "variants": [{"name": "PriceFeedNotFound", "type": "()"}],
        },
        result_enum(price_result, price),
        result_enum(price_feed_result, price_feed),
        {
            "type": "function",
            "name": "query_price_feed_unsafe",
            "inputs": [{"name": "price_id", "type": "core::integer::u256"}],
            "outputs": [{"type": price_feed_result}],
            "state_mutability": "view",
        },
    ]

    function = AbiParser(abi).parse().functions["query_price_feed_unsafe"]
    result = serializer_for_function_v1(function).deserialize(
        [0, 1, 2, 434661160827, 196240368, FIELD_PRIME - 8, 1757415278]
        + [435674140000, 167756579, FIELD_PRIME - 8, 1757415278]
    )[0]

    assert result.variant == "Ok"
    assert result.value == {
        "id": 1 + 2 * 2**128,
        "price": {
            "price": 434661160827,
            "conf": 196240368,
            "expo": -8,
            "publish_time": 1757415278,
        },
        "ema_price": {
            "price": 435674140000,
            "conf": 167756579,
            "expo": -8,
            "publish_time": 1757415278,
        },
    }
