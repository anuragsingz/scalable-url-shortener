from __future__ import annotations

import secrets

BASE62_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = len(BASE62_ALPHABET)


def encode_base62(num: int) -> str:
    """Encode a non-negative integer into a Base62 string."""
    if num < 0:
        raise ValueError("Cannot Base62-encode a negative integer")
    if num == 0:
        return BASE62_ALPHABET[0]
    chars: list[str] = []
    while num > 0:
        num, rem = divmod(num, BASE)
        chars.append(BASE62_ALPHABET[rem])
    return "".join(reversed(chars))


def decode_base62(code: str) -> int:
    """Decode a Base62 string back into its non-negative integer value."""
    if not code:
        raise ValueError("Cannot decode an empty string")
    value = 0
    for ch in code:
        idx = BASE62_ALPHABET.find(ch)
        if idx == -1:
            raise ValueError(f"Invalid Base62 character: {ch!r}")
        value = value * BASE + idx
    return value


def generate_short_code(length: int = 7) -> str:
    """
    Generate a collision-resistant, non-predictable short code using Base62.

    A CSPRNG integer in [0, 62^length) is encoded via Base62 and left-padded with '0'.
    With length=7, the keyspace is 62^7 ≈ 3.52 trillion codes. Unlike sequential
    Base62(id), this avoids exposing total link volume or allowing easy enumeration,
    and requires no central ID coordinator across horizontally scaled instances.
    Uniqueness is strictly enforced at the database layer via a UNIQUE constraint
    combined with bounded collision retry.
    """
    if length < 4 or length > 32:
        raise ValueError("Short code length must be between 4 and 32")
    upper_bound = BASE**length
    num = secrets.randbelow(upper_bound)
    encoded = encode_base62(num)
    return encoded.zfill(length)
