from dataclasses import dataclass
from typing import Generator

from starknet_py.serialization._context import (
    DeserializationContext,
    SerializationContext,
)
from starknet_py.serialization.data_serializers._common import (
    deserialize_to_list,
    serialize_from_list,
)
from starknet_py.serialization.data_serializers.cairo_data_serializer import (
    CairoDataSerializer,
)
from starknet_py.serialization.data_serializers.felt_serializer import FeltSerializer

BYTES_31_SIZE = 31


@dataclass
class ByteArraySerializer(CairoDataSerializer[str, str]):
    """
    Serializer for ByteArrays. Serializes to and deserializes from str values.

    Examples:
    "" => [0,0,0]
    "hello" => [0,448378203247,5]
    """

    def deserialize_with_context(self, context: DeserializationContext) -> str:
        with context.push_entity("data_array_len"):
            [size] = context.reader.read(1)

        data = deserialize_to_list([FeltSerializer()] * size, context)

        with context.push_entity("pending_word"):
            [pending_word] = context.reader.read(1)

        with context.push_entity("pending_word_len"):
            [pending_word_len] = context.reader.read(1)

        context.ensure_valid_value(
            0 <= pending_word_len < BYTES_31_SIZE,
            f"Pending word length should be in range [0; {BYTES_31_SIZE - 1}], got: {pending_word_len}",
        )
        context.ensure_valid_value(
            pending_word < 1 << (8 * pending_word_len),
            f"Invalid length {pending_word_len} for pending word {pending_word:#x}",
        )
        for word in data:
            context.ensure_valid_value(
                word < 1 << (8 * BYTES_31_SIZE),
                f"Data word {word:#x} does not fit in {BYTES_31_SIZE} bytes",
            )

        value = b"".join(word.to_bytes(BYTES_31_SIZE, "big") for word in data)
        value += pending_word.to_bytes(pending_word_len, "big")
        return value.decode("utf-8")

    def serialize_with_context(
        self, context: SerializationContext, value: str
    ) -> Generator[int, None, None]:
        context.ensure_valid_type(value, isinstance(value, str), "str")
        # Cairo stores ByteArray strings as UTF-8 bytes
        encoded = value.encode("utf-8")
        data = [
            int.from_bytes(encoded[i : i + BYTES_31_SIZE], "big")
            for i in range(
                0, len(encoded) - len(encoded) % BYTES_31_SIZE, BYTES_31_SIZE
            )
        ]
        pending_word = encoded[len(data) * BYTES_31_SIZE :]

        yield len(data)
        yield from serialize_from_list([FeltSerializer()] * len(data), context, data)
        yield int.from_bytes(pending_word, "big")
        yield len(pending_word)
