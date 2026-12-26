# This file is part of luducat. License: GPL-3.0-or-later. Contact: luducat-project@trinity2k.net
#

"""Read-only reader for the Steam client's app info cache, sharded format v42 (SteamDatabase/
SteamAppInfo README, "Shard Files (Version 42+)"); it knows apps the store no longer describes.
"""

import logging
import struct
import zlib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

MAGIC_V42 = 0x0756442A
_HEADER = struct.Struct("<11I")
_ENTRY = struct.Struct("<4I")
# Summary fields up to and including Type: change number, last updated, PICS token, prerelease, SHA-1, type.
_SUMMARY_HEAD = struct.Struct("<IIQB20sI")
_SHARD_COUNT = 256
_MAX_SHARD_BYTES = 256 * 1024 * 1024
_MAX_DEPTH = 32

# EAppType flags (SteamKit enums.steamd), named like the store-browse types in the same cache.
_APP_TYPES = {
    1: "game", 2: "software", 4: "tool", 8: "demo", 32: "dlc", 64: "guide", 128: "driver",
    256: "config", 512: "hardware", 1024: "franchise", 2048: "video", 4096: "plugin",
    8192: "music", 16384: "series", 32768: "comic", 65536: "beta",
}


class AppInfoFormatError(ValueError):
    """A shard is not in the format this reader knows, or is damaged."""


@dataclass(frozen=True, slots=True)
class ClientAppInfo:
    app_type: str | None
    name: str | None
    prerelease: bool


def shard_index(appid: int) -> int:
    """The shard holding an app: low byte of the MurmurHash3 finalizer of its id."""
    h = appid & 0xFFFFFFFF
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return h & 0xFF


def read_client_app_info(appinfo_dir: Path, appids: Iterable[int]) -> dict[int, ClientAppInfo]:
    """Type and name of the asked apps the client cache knows; apps it does not know are left out.

    Raises AppInfoFormatError on an unknown version or a damaged shard.
    """
    wanted_by_shard: dict[int, set[int]] = {}
    for appid in appids:
        wanted_by_shard.setdefault(shard_index(appid), set()).add(appid)

    result: dict[int, ClientAppInfo] = {}
    for index, wanted in sorted(wanted_by_shard.items()):
        path = Path(appinfo_dir) / f"appinfo_{index:02x}.vdf"
        try:
            size = path.stat().st_size
        except FileNotFoundError:
            logger.debug("Steam app info shard %02x not present", index)
            continue
        if size > _MAX_SHARD_BYTES:
            raise AppInfoFormatError(f"shard {index:02x} is {size} bytes, more than any real shard")
        result.update(_read_shard(path.read_bytes(), index, wanted))
    return result


def _read_shard(raw: bytes, expected_index: int, wanted: set[int]) -> dict[int, ClientAppInfo]:
    if len(raw) < _HEADER.size:
        raise AppInfoFormatError(f"shard {expected_index:02x} is shorter than its header")
    (magic, _universe, index, count, app_count, index_size, string_count, table_size, data_size,
     index_crc, header_crc) = _HEADER.unpack_from(raw, 0)
    if magic != MAGIC_V42:
        raise AppInfoFormatError(f"unknown app info version, magic {magic:#010x}")
    if zlib.crc32(raw[:_HEADER.size - 4]) != header_crc:
        raise AppInfoFormatError(f"shard {expected_index:02x}: header CRC mismatch")
    if index != expected_index or count != _SHARD_COUNT:
        raise AppInfoFormatError(f"file of shard {expected_index:02x} holds shard {index:02x} of {count}")

    index_start = _HEADER.size
    table_start = index_start + index_size
    data_start = table_start + table_size
    if data_start + data_size != len(raw):
        raise AppInfoFormatError(f"shard {expected_index:02x}: sizes do not add up to the file length")
    if zlib.crc32(raw[index_start:data_start]) != index_crc:
        raise AppInfoFormatError(f"shard {expected_index:02x}: index CRC mismatch")

    table = _string_table(raw, table_start, data_start, string_count)
    result: dict[int, ClientAppInfo] = {}
    pos = index_start
    for _ in range(app_count):
        if pos + _ENTRY.size > table_start:
            raise AppInfoFormatError(f"shard {expected_index:02x}: index runs past its size")
        appid, data_offset, entry_size, summary_size = _ENTRY.unpack_from(raw, pos)
        summary_at = pos + _ENTRY.size
        pos = summary_at + summary_size
        if pos > table_start or summary_size < _SUMMARY_HEAD.size:
            raise AppInfoFormatError(f"shard {expected_index:02x}: summary of app {appid} out of bounds")
        if appid not in wanted:
            continue
        *_, prerelease, _sha, type_flag = _SUMMARY_HEAD.unpack_from(raw, summary_at)
        entry_start = data_start + data_offset
        entry_end = entry_start + entry_size
        if data_offset + entry_size > data_size or entry_size < 20:
            raise AppInfoFormatError(f"shard {expected_index:02x}: data of app {appid} out of bounds")
        # The entry starts with the SHA-1 of its binary VDF.
        tree = _KeyValues(raw, entry_start + 20, entry_end, table).read()
        appinfo = tree.get("appinfo", tree)
        common = appinfo.get("common") if isinstance(appinfo, dict) else None
        name = common.get("name") if isinstance(common, dict) else None
        result[appid] = ClientAppInfo(
            app_type=_APP_TYPES.get(type_flag),
            name=name if isinstance(name, str) and name else None,
            prerelease=bool(prerelease),
        )
    return result


def _string_table(raw: bytes, start: int, end: int, count: int) -> list[str]:
    strings, pos = [], start
    for _ in range(count):
        stop = raw.find(b"\0", pos, end)
        if stop < 0:
            raise AppInfoFormatError("string table ends early")
        strings.append(raw[pos:stop].decode("utf-8", "replace"))
        pos = stop + 1
    return strings


class _KeyValues:
    """Binary KeyValues 1 with keys as string table indices (ValveKeyValue, KV1 binary format)."""

    _FIXED = {2: "<i", 3: "<f", 4: "<i", 6: "<i", 7: "<Q", 10: "<q"}

    def __init__(self, raw: bytes, start: int, end: int, table: list[str]):
        self._raw, self._pos, self._end, self._table = raw, start, end, table

    def read(self) -> dict:
        tree = self._object(0)
        if self._pos != self._end:
            raise AppInfoFormatError("binary VDF does not end where its entry ends")
        return tree

    def _object(self, depth: int) -> dict:
        if depth > _MAX_DEPTH:
            raise AppInfoFormatError("binary VDF nested too deep")
        obj: dict = {}
        while True:
            kind = self._take(1)[0]
            if kind in (8, 11):  # end of object, and its alternate form
                return obj
            key_index = struct.unpack("<i", self._take(4))[0]
            if not 0 <= key_index < len(self._table):
                raise AppInfoFormatError(f"key index {key_index} outside the string table")
            key = self._table[key_index]
            if kind == 0:
                obj[key] = self._object(depth + 1)
            elif kind == 1:
                stop = self._raw.find(b"\0", self._pos, self._end)
                if stop < 0:
                    raise AppInfoFormatError("string value runs past its entry")
                obj[key] = self._raw[self._pos:stop].decode("utf-8", "replace")
                self._pos = stop + 1
            elif kind in self._FIXED:
                fmt = self._FIXED[kind]
                obj[key] = struct.unpack(fmt, self._take(struct.calcsize(fmt)))[0]
            else:
                raise AppInfoFormatError(f"unknown binary VDF value type {kind}")

    def _take(self, n: int) -> bytes:
        if self._pos + n > self._end:
            raise AppInfoFormatError("binary VDF runs past its entry")
        chunk = self._raw[self._pos:self._pos + n]
        self._pos += n
        return chunk
