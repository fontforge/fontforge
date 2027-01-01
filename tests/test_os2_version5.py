"""Version 5 of the OS/2 table ends with a range of optical sizes (issue #5440)."""

from pathlib import Path
import struct
import sys
import tempfile

import fontforge


def os2_entry(data):
    """Return the position of the table's directory entry, its offset and length."""
    count = struct.unpack_from(">H", data, 4)[0]
    for pos in range(12, 12 + 16 * count, 16):
        tag, _, offset, length = struct.unpack_from(">4sIII", data, pos)
        if tag == b"OS/2":
            return pos, offset, length
    raise AssertionError("Missing OS/2 table")


def check(path, version, *sizes):
    data = path.read_bytes()
    _, offset, length = os2_entry(data)
    assert struct.unpack_from(">H", data, offset)[0] == version
    assert length == 96 + 2 * len(sizes), (path, length)
    found = struct.unpack_from(">%dH" % len(sizes), data, offset + 96)
    assert found == sizes, (path, found)


def convert(source, target):
    font = fontforge.open(str(source))
    if target.suffix == ".sfd":
        font.save(str(target))
    else:
        font.generate(str(target))
    font.close()


with tempfile.TemporaryDirectory() as directory:
    directory = Path(directory)
    plain = directory / "plain.ttf"

    font = fontforge.open(sys.argv[1])
    font.os2_version = 4
    font.generate(str(plain))
    check(plain, 4)
    font.os2_version = 5
    font.generate(str(plain))
    font.close()
    # No optical sizes were given, so the font is meant for all of them
    check(plain, 5, 0, 0xFFFF)

    # A font made for 12pt up to 18pt, in twentieths of a point
    data = bytearray(plain.read_bytes())
    entry, offset, _ = os2_entry(data)
    struct.pack_into(">HH", data, offset + 96, 240, 360)
    ranged = directory / "ranged.ttf"
    ranged.write_bytes(data)
    convert(ranged, directory / "again.ttf")
    check(directory / "again.ttf", 5, 240, 360)
    convert(ranged, directory / "ranged.sfd")
    convert(directory / "ranged.sfd", directory / "from_sfd.ttf")
    check(directory / "from_sfd.ttf", 5, 240, 360)

    # FontForge used to leave the two fields out, do not read past the table
    struct.pack_into(">I", data, entry + 12, 96)
    short = directory / "short.ttf"
    short.write_bytes(data)
    convert(short, directory / "repaired.ttf")
    check(directory / "repaired.ttf", 5, 0, 0xFFFF)
