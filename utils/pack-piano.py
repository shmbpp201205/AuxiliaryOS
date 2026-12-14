"""Build a Piano AuxOS image from the stock SunUEFI template and ARM64 outputs."""

import argparse
import gzip
import hashlib
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

REFERENCE_SHA256 = "50ef86ca374b765593b68fd990fd8a9ada5086675dd48ec870f66c2229404735"
BASE_DTB_SHA256 = "259084c9e516a67cfea83e06b62fe490857b09c351da5366b26219418a73879f"
MERGED_DTB_SHA256 = "9496ed249218a92cca086864759ec69db2fadc68614961d3dd024b86564abc11"
PAGE = 2048
IMAGE_SIZE = 96 * 1024 * 1024
FOOTER_SIZE = 64


def align(value, alignment):
    return (value + alignment - 1) // alignment * alignment


def boot_id(payload, ramdisk):
    digest = hashlib.sha1()
    for section in (payload, ramdisk, b""):
        digest.update(section)
        digest.update(struct.pack("<I", len(section)))
    return digest.digest()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def split_image(image):
    if len(image) != IMAGE_SIZE or image[:8] != b"ANDROID!":
        raise ValueError("Unexpected Piano Android boot image")
    kernel_size, _, ramdisk_size, _, second_size, _, _, page, version = struct.unpack_from("<9I", image, 8)
    if (page, version, second_size) != (PAGE, 0, 0):
        raise ValueError("Unsupported boot header")
    payload = image[PAGE:PAGE + kernel_size]
    ramdisk_at = PAGE + align(kernel_size, PAGE)
    ramdisk = image[ramdisk_at:ramdisk_at + ramdisk_size]
    if image[576:596] != boot_id(payload, ramdisk):
        raise ValueError("Boot payload SHA-1 mismatch")
    decoder = zlib.decompressobj(31)
    kernel = decoder.decompress(payload)
    dtb = decoder.unused_data
    if not decoder.eof or kernel[56:60] != b"ARM\x64" or ramdisk[:6] != b"070701":
        raise ValueError("Invalid kernel or initramfs")
    if len(dtb) < 40 or struct.unpack_from(">II", dtb) != (0xD00DFEED, len(dtb)):
        raise ValueError("Invalid device tree")
    magic, major, minor, original_size, vbmeta_at, vbmeta_size = struct.unpack_from(
        ">4sIIQQQ", image, len(image) - FOOTER_SIZE
    )
    if (magic, major, minor) != (b"AVBf", 1, 0):
        raise ValueError("Invalid reference AVB footer")
    if original_size != align(ramdisk_at + ramdisk_size, PAGE):
        raise ValueError("Invalid AVB original size")
    if not align(original_size, 4096) <= vbmeta_at <= len(image) - FOOTER_SIZE - vbmeta_size:
        raise ValueError("Overlapping AVB layout")
    vbmeta = image[vbmeta_at:vbmeta_at + vbmeta_size]
    if vbmeta[:4] != b"AVB0":
        raise ValueError("Missing reference VBMeta")
    return kernel, dtb, ramdisk, vbmeta, vbmeta_at


def piano_dtb(stock):
    if sha256(stock) != BASE_DTB_SHA256:
        raise ValueError("Unexpected SunUEFI device tree")
    # Keep the host override. The BOE build uses the default peripheral settings.
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "board.dtb"
        path.write_bytes(stock)
        subprocess.run([
            "fdtput", "-d", str(path), "/soc@0/spmi@c400000/pmic@7/phy@fd00",
            "qcom,param-override-seq",
        ], check=True)
        result = path.read_bytes()
    if sha256(result) != MERGED_DTB_SHA256:
        raise ValueError("Rebuilt Piano device tree differs from the tested version")
    return result


def pack(reference, kernel, ramdisk):
    if sha256(reference) != REFERENCE_SHA256:
        raise ValueError("Expected the stock vendor/auxos/AuxiliaryOS.img from SunUEFI 0dc76ef9")
    _, original_dtb, _, vbmeta, original_vbmeta_at = split_image(reference)
    dtb = piano_dtb(original_dtb)
    if kernel[56:60] != b"ARM\x64" or ramdisk[:6] != b"070701":
        raise ValueError("Invalid build outputs")
    header = bytearray(reference[:PAGE])
    payload = gzip.compress(kernel, compresslevel=9, mtime=0) + dtb
    struct.pack_into("<I", header, 8, len(payload))
    struct.pack_into("<I", header, 16, len(ramdisk))
    header[576:608] = boot_id(payload, ramdisk).ljust(32, b"\0")
    body = bytes(header) + payload.ljust(align(len(payload), PAGE), b"\0")
    body += ramdisk.ljust(align(len(ramdisk), PAGE), b"\0")
    vbmeta_at = max(original_vbmeta_at, align(len(body), 4096))
    remaining = IMAGE_SIZE - FOOTER_SIZE - vbmeta_at - len(vbmeta)
    if remaining < 0:
        raise ValueError("Build does not fit the image")
    footer = bytearray(reference[-FOOTER_SIZE:])
    struct.pack_into(">QQ", footer, 12, len(body), vbmeta_at)
    # Preserve the existing unlocked-bootloader packaging convention.
    # The reference VBMeta signature is not a signature of the rebuilt payload.
    image = body.ljust(vbmeta_at, b"\0") + vbmeta + bytes(remaining) + footer
    if split_image(image) != (kernel, dtb, ramdisk, vbmeta, vbmeta_at):
        raise ValueError("Packed image read-back differs from the inputs")
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "kernel", "ramdisk", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    image = pack(
        args.reference.read_bytes(),
        args.kernel.read_bytes(),
        args.ramdisk.read_bytes(),
    )
    with args.output.open("xb") as output:
        output.write(image)
    print(sha256(image), args.output.name)


if __name__ == "__main__":
    main()
