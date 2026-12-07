import re

import pytest

from starknet_py.abi.v2 import AbiParser
from starknet_py.constants import FIELD_PRIME
from starknet_py.serialization.data_serializers.array_serializer import ArraySerializer
from starknet_py.serialization.data_serializers.felt_serializer import FeltSerializer
from starknet_py.serialization.data_serializers.fixed_size_array_serializer import (
    FixedSizeArraySerializer,
)
from starknet_py.serialization.errors import InvalidValueException
from starknet_py.serialization.factory import serializer_for_function_v1


@pytest.mark.parametrize(
    "serializer, value, serialized_value",
    [
        (FixedSizeArraySerializer(FeltSerializer(), 0), [], []),
        (
            FixedSizeArraySerializer(FeltSerializer(), 3),
            [1, 2, FIELD_PRIME - 1],
            [1, 2, FIELD_PRIME - 1],
        ),
        # Arrays inside a fixed-size array keep their own length prefix
        (
            FixedSizeArraySerializer(ArraySerializer(FeltSerializer()), 2),
            [[22, 38], []],
            [2, 22, 38, 0],
        ),
        # Nested fixed-size arrays have no length prefix at any level
        (
            FixedSizeArraySerializer(FixedSizeArraySerializer(FeltSerializer(), 2), 2),
            [[1, 2], [3, 4]],
            [1, 2, 3, 4],
        ),
    ],
)
def test_valid_values(serializer, value, serialized_value):
    serialized = serializer.serialize(value)
    deserialized = serializer.deserialize(serialized_value)

    assert deserialized == value
    assert serialized == serialized_value


def test_serialize_tuple():
    serializer = FixedSizeArraySerializer(FeltSerializer(), 2)

    assert serializer.serialize((1, 2)) == [1, 2]


@pytest.mark.parametrize("value", [[1, 2], [1, 2, 3, 4]])
def test_invalid_length(value):
    serializer = FixedSizeArraySerializer(FeltSerializer(), 3)

    with pytest.raises(
        InvalidValueException,
        match=re.escape(f"expected 3 elements, {len(value)} provided"),
    ):
        serializer.serialize(value)


def test_not_enough_data():
    serializer = FixedSizeArraySerializer(FeltSerializer(), 3)

    with pytest.raises(InvalidValueException, match="Not enough data"):
        serializer.deserialize([1, 2])


# Shaped like `ExampleStruct` in the `AbiTypes` mock contract
abi = [
    {
        "type": "struct",
        "name": "abi_types::Fixed",
        "members": [
            {"name": "field_g", "type": "[core::integer::u64; 5]"},
            {"name": "field_h", "type": "[core::integer::i128; 5]"},
            {
                "name": "recipient",
                "type": "core::starknet::contract_address::ContractAddress",
            },
        ],
    },
    {
        "type": "function",
        "name": "echo",
        "inputs": [{"name": "value", "type": "abi_types::Fixed"}],
        "outputs": [{"type": "abi_types::Fixed"}],
        "state_mutability": "view",
    },
]


def test_function_with_fixed_size_arrays():
    serializer = serializer_for_function_v1(AbiParser(abi).parse().functions["echo"])
    value = {
        "field_g": [1, 2, 3, 4, 5],
        "field_h": [-2000, -1000, 0, 1000, 2000],
        "recipient": 0x123,
    }
    # Cairo's `Serde` writes `[T; N]` as its elements only, like a tuple
    serialized = [
        *[1, 2, 3, 4, 5],
        *[FIELD_PRIME - 2000, FIELD_PRIME - 1000, 0, 1000, 2000],
        0x123,
    ]

    assert serializer.serialize(value=value) == serialized
    assert serializer.deserialize(serialized) == (value,)
