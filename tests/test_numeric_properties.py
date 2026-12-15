"""Deterministic numeric boundary and differential properties, review scope."""
from fractions import Fraction
import math
import random
import struct
import unittest
from conformance.numeric import scale
from conformance.binary32 import convert

MIN, MAX = -(2**31), 2**31-1


def oracle_scale(a,b,d):
    f = Fraction(a*b,d)
    n = math.floor(abs(f) + Fraction(1,2))
    n = -n if f < 0 else n
    return ("OK",n) if MIN <= n <= MAX else ("OVERFLOW",None)


def oracle_binary32(bits):
    value = struct.unpack(">f",bits.to_bytes(4,"big"))[0]
    if not math.isfinite(value):
        return "INVALID",None
    n = math.floor(abs(value)+0.5)
    n = -n if value < 0 else n
    return ("OK",n) if MIN <= n <= MAX else ("OVERFLOW",None)


class NumericPropertiesTests(unittest.TestCase):
    def test_scale_differential(self):
        rng = random.Random(20261215)
        limits = [MIN,MIN+1,-2,-1,0,1,2,MAX-1,MAX]
        cases = [(a,b,d) for a in limits for b in limits for d in (1,2,3,65536,MAX)]
        cases += [(rng.randint(MIN,MAX),rng.randint(MIN,MAX),rng.randint(1,MAX)) for _ in range(512)]
        for a,b,d in cases:
            self.assertEqual(scale(a,b,d),oracle_scale(a,b,d),(a,b,d))

    def test_binary32_differential(self):
        rng = random.Random(20261215)
        values = [rng.getrandbits(32) for _ in range(2048)]
        values += [(sign<<31)|(exp<<23)|frac for sign in (0,1)
                   for exp in range(256) for frac in (0,1,0x3fffff,0x400000,0x7fffff)]
        for bits in values:
            self.assertEqual(convert(bits),oracle_binary32(bits),bits)
