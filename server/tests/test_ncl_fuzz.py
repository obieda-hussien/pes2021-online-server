"""Prototype (local copy): mutated NCL frames must fail cleanly or decode, never hang or leak odd exceptions."""
import random
import pytest
from pesserver import ncl

SEED_MSGS = [
    {"msgid": "CMD_GET_SVRLIST", "rqid": 1, "svrtype": "GATE", "client": "NETCLIENT", "lang": "ANY"},
    {"msgid": "CMD_LOGIN", "rqid": 2, "username": "x" * 40, "hash": "ab" * 16, "platform": "PC"},
    {"msgid": "BIG", "rqid": 3, "blob": "z" * 5000},   # multi-frame, compressed path
]
OK_ERRORS = (ncl.ProtocolError,) if hasattr(ncl, "ProtocolError") else (ValueError,)


def _mutate(rng, b):
    b = bytearray(b)
    for _ in range(rng.randint(1, 4)):
        op = rng.choice("flip trunc ins del".split())
        if not b:
            break
        i = rng.randrange(len(b))
        if op == "flip": b[i] ^= 1 << rng.randrange(8)
        elif op == "trunc": del b[i:]
        elif op == "ins": b.insert(i, rng.randrange(256))
        else: del b[i]
    return bytes(b)


@pytest.mark.parametrize("n", range(len(SEED_MSGS)))
def test_mutated_stream_fails_cleanly(n):
    rng = random.Random(1234 + n)
    wire = ncl.encode_message(SEED_MSGS[n])
    assert ncl.decode_stream(wire)  # sanity: unmutated decodes
    stray = {}
    for _ in range(1500):
        try:
            ncl.decode_stream(_mutate(rng, wire))
        except OK_ERRORS:
            pass
        except Exception as e:  # anything else is worth a look
            stray[type(e).__module__ + "." + type(e).__name__] = stray.get(type(e).__name__, 0) + 1
    assert not stray, stray
