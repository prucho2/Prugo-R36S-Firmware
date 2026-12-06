#!/usr/bin/env python3
"""Offline verification of the exact Gaminja stock PMIC transport. No device I/O."""
import argparse
import gzip
import hashlib
import json
import struct
import zlib
from pathlib import Path

DUMP_SHA = "58090a956adba5575155e92a2ee92b37f4f3c8177f156a8d5340b39b63a4fcb5"
PAYLOAD_SHA = "62858ed8999aae2e8eb3319b72861fb85dc6be65b46a4b3a7fc892149d811e8e"
IMAGE_SHA = "b5d8e64765fbf74d47295a8cb71cd58dfb32730d19e22360cca42b06ce921826"
CONFIG_SHA = "e8da8fe8a3841af98e06a236ccb6d0f16ade27b9845a21bdf3797f5893da91b6"
BASE = 0xc0008000

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def word(data, offset):
    return struct.unpack_from("<I", data, offset)[0]

def verify(dump):
    require(sha(dump) == DUMP_SHA, "unknown factory prefix")
    offset = 0x18c6200
    header = dump[offset:offset+64]
    magic, hcrc, _, size, _, _, dcrc = struct.unpack_from(">7I", header)
    require(magic == 0x27051956, "bad uImage magic")
    require(zlib.crc32(header[:4]+b"\0"*4+header[8:]) == hcrc, "bad header CRC")
    payload = dump[offset+64:offset+64+size]
    require(len(payload) == size and zlib.crc32(payload) == dcrc, "bad payload CRC")
    require(sha(payload) == PAYLOAD_SHA, "unexpected zImage")
    kernel = zlib.decompress(payload[0x3f7f:], 31)
    require(sha(kernel) == IMAGE_SHA, "unexpected decompressed kernel")
    start = kernel.index(b"IKCFG_ST")+8
    end = kernel.index(b"IKCFG_ED", start)
    config = gzip.decompress(kernel[start:end])
    require(sha(config) == CONFIG_SHA, "unexpected embedded config")
    flags = ["CONFIG_ARCH_SUN8IW5P1=y", "CONFIG_SUNXI_ARISC=y",
             "CONFIG_AW_AXP22=y", "# CONFIG_AXP_TWI_USED is not set"]
    require(set(flags) <= set(config.decode().splitlines()), "PMIC flags differ")
    exports = {}
    for off, name in [(0x6a1090,"arisc_rsb_read_block_data"),
                      (0x6a10a0,"arisc_rsb_set_rtsaddr"),
                      (0x6a7cc0,"axp_read")]:
        fn, ptr = struct.unpack_from("<II", kernel, off)
        pos = ptr-BASE
        require(kernel[pos:pos+len(name)+1] == name.encode()+b"\0", "export differs")
        exports[name] = fn-BASE
    require(word(kernel,0x361b8c) == 0x13a0302d, "default runtime address differs")
    bl = word(kernel,0x361bc4)
    require(bl >> 24 == 0xeb, "expected ARM BL")
    imm = bl & 0xffffff
    if imm & 0x800000:
        imm -= 1 << 24
    require(0x361bc4+8+4*imm == exports["arisc_rsb_read_block_data"], "read target differs")
    return {"factory_sha256": DUMP_SHA, "config_sha256": CONFIG_SHA,
            "flags": flags, "exports": exports, "stock_transport": "ARISC-mediated RSB",
            "generic_axp_read_default_runtime_address": "0x2d",
            "mainline_hardware_address_candidate": "0x3a3",
            "exact_variant": None, "activation_authorized": False}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image", type=Path)
    args = p.parse_args()
    # Read only the original 34 MiB prefix, even for a larger file.
    with args.image.open("rb") as f:
        print(json.dumps(verify(f.read(34*1024*1024)), indent=2))
