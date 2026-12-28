from collections import OrderedDict
from typing import Dict, Union

import pytest

from starknet_py.cairo.data_types import (
    ArrayType,
    EnumType,
    FeltType,
    FixedSizeArrayType,
    OptionType,
    StructType,
    TupleType,
    UintType,
    UnitType,
)
from starknet_py.cairo.v2.type_parser import TypeParser, UnknownCairoTypeError


@pytest.mark.parametrize(
    "type_string, expected",
    [
        ("core::felt252", FeltType()),
        ("core::array::Array::<core::felt252>", ArrayType(FeltType())),
        (
            "(core::felt252, core::felt252, core::felt252, core::felt252)",
            TupleType([FeltType()] * 4),
        ),
        ("(,)", TupleType([])),
        ("()", UnitType()),
        (
            "(core::felt252, (core::felt252, (core::array::Array::<core::felt252>, core::felt252)))",
            TupleType(
                [
                    FeltType(),
                    TupleType(
                        [
                            FeltType(),
                            TupleType(
                                [
                                    ArrayType(FeltType()),
                                    FeltType(),
                                ]
                            ),
                        ]
                    ),
                ]
            ),
        ),
    ],
)
def test_parse_without_defined_types(type_string, expected):
    parsed = TypeParser({}).parse_inline_type(type_string)
    assert parsed == expected


uint256_type = StructType("Uint256", OrderedDict(low=FeltType(), high=FeltType()))
wrapped_felt_type = StructType("WrappedFelt", OrderedDict(value=FeltType()))


@pytest.mark.parametrize(
    "type_string, expected",
    [
        ("Uint256", uint256_type),
        ("core::array::Array::<Uint256>", ArrayType(uint256_type)),
        (
            "(Uint256, WrappedFelt)",
            TupleType([uint256_type, wrapped_felt_type]),
        ),
        (
            "(Uint256, (WrappedFelt, (core::array::Array::<core::felt252>, core::array::Array::<WrappedFelt>)))",
            TupleType(
                [
                    uint256_type,
                    TupleType(
                        [
                            wrapped_felt_type,
                            TupleType(
                                [
                                    ArrayType(FeltType()),
                                    ArrayType(wrapped_felt_type),
                                ]
                            ),
                        ]
                    ),
                ]
            ),
        ),
    ],
)
def test_parse_with_defined_types(type_string, expected):
    types: Dict[str, Union[StructType, EnumType]] = {
        "Uint256": uint256_type,
        "WrappedFelt": wrapped_felt_type,
    }
    parsed = TypeParser(types).parse_inline_type(type_string)  # pyright: ignore
    assert parsed == expected


def test_missing_type():
    with pytest.raises(
        UnknownCairoTypeError, match="Type 'Uint256' is not defined"
    ) as err_info:
        TypeParser({}).parse_inline_type("Uint256")

    assert err_info.value.type_name == "Uint256"


def test_names_not_matching():
    with pytest.raises(
        ValueError, match="Keys must match name of type, 'OtherName' != 'Uint256'."
    ):
        TypeParser({"OtherName": uint256_type})


pair_felt_type = StructType(
    "test::Pair::<core::felt252>", OrderedDict(a=FeltType(), b=FeltType())
)
pair_u256_type = StructType(
    "test::Pair::<core::integer::u256>",
    OrderedDict(a=UintType(256), b=UintType(256)),
)
result_unit_type = EnumType(
    "core::result::Result::<(), core::felt252>",
    OrderedDict(Ok=UnitType(), Err=FeltType()),
)
result_pair_type = EnumType(
    "core::result::Result::<test::Pair::<core::integer::u256>, core::felt252>",
    OrderedDict(Ok=pair_u256_type, Err=FeltType()),
)
generic_types = [pair_felt_type, pair_u256_type, result_unit_type, result_pair_type]


@pytest.mark.parametrize("defined_types", [generic_types, generic_types[::-1]])
@pytest.mark.parametrize("generic_type", generic_types)
def test_parse_generic_types(defined_types, generic_type):
    parser = TypeParser({type_.name: type_ for type_ in defined_types})
    name = generic_type.name

    assert parser.parse_inline_type(name) is generic_type
    assert parser.parse_inline_type(f"core::array::Array::<{name}>") == ArrayType(
        generic_type
    )
    assert parser.parse_inline_type(f"core::array::Span::<{name}>") == ArrayType(
        generic_type
    )
    assert parser.parse_inline_type(f"core::option::Option::<{name}>") == OptionType(
        generic_type
    )
    assert parser.parse_inline_type(f"[{name}; 2]") == FixedSizeArrayType(
        generic_type, 2
    )
    assert parser.parse_inline_type(f"({name}, core::felt252)") == TupleType(
        [generic_type, FeltType()]
    )


def test_generic_type_missing_in_abi():
    # Cairo compilers older than 2.1.0 omit some of the used generic types from the ABI
    parser = TypeParser({pair_felt_type.name: pair_felt_type})

    assert parser.parse_inline_type(pair_u256_type.name) is pair_felt_type
