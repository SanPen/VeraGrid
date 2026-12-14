# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Keep persisted dynamic block records on disk, decoding one at a time.

A large dynamic grid holds tens of thousands of block records. Holding them
all decoded at once costs gigabytes, so the records are kept as JSON bytes in
an anonymous temporary file, indexed by block UID, and decoded only when a
caller asks for one. Archives fill the store while streaming
``blocks.symbolic``; in-memory tables are wrapped with build_symbolic_block_store
so every consumer reads blocks the same way.
"""

from __future__ import annotations

import json
from io import SEEK_END
from tempfile import TemporaryFile
from typing import Any, BinaryIO, Dict, List

from VeraGridEngine.basic_structures import Logger


class StoredBlockInfo:
    """Keep the record position and, once indexed, its hierarchy links."""

    __slots__ = ("offset", "length", "links_indexed", "children", "parameter_uids", "mapping_names")

    def __init__(self, offset: int, length: int, record: Dict[str, Any] | None) -> None:
        """Locate a record, indexing its links when it was already decoded.

        :param offset: Record position in the temporary backing file.
        :param length: Encoded record length in bytes.
        :param record: Decoded block record, or None when it was framed
            without decoding; its links are then indexed on first request.
        :return: None.
        """
        self.offset: int = offset
        self.length: int = length
        self.links_indexed: bool = False
        self.children: tuple[int, ...] = tuple()
        self.parameter_uids: frozenset[int] = frozenset()
        self.mapping_names: frozenset[str] | None = frozenset()
        if record is not None:
            self.index_links(record=record)
        else:
            pass

    def index_links(self, record: Dict[str, Any]) -> None:
        """Index the hierarchy links without retaining expression dictionaries.

        :param record: Decoded block record.
        :return: None.
        """
        self.children = tuple(record.get("children", tuple()))
        # Malformed parameter containers are ignored, as the legacy migrations did.
        raw_parameters: Any = record.get("parameters", list())
        parameter_items: List[Any] = raw_parameters if isinstance(raw_parameters, list) else list()
        self.parameter_uids = frozenset(
            item["var"] for item in parameter_items
            if isinstance(item, dict) and isinstance(item.get("var", None), int))
        # Static mapping names let the legacy migrations decode only the records
        # they could change; None marks a malformed mapping container.
        raw_mapping: Any = record.get("api_obj_mapping", dict())
        self.mapping_names = frozenset(raw_mapping) if isinstance(raw_mapping, dict) else None
        self.links_indexed = True


class SymbolicBlockStore:
    """Own persisted block records on disk while a grid is being parsed.

    Every read decodes a new, independent record, so a caller that changes a
    record must store it again with set_record.
    """

    __slots__ = ("_file", "_index")

    def __init__(self) -> None:
        """Create an automatically cleaned temporary record file.

        :return: None.
        """
        self._file: BinaryIO = TemporaryFile(mode="w+b")
        self._index: Dict[int, StoredBlockInfo] = dict()

    def get_record(self, uid: int) -> Dict[str, Any]:
        """Decode one block record.

        :param uid: Persisted block identity; it must be in the store.
        :return: One independently decoded record.
        """
        info: StoredBlockInfo = self._index[uid]
        self._file.seek(info.offset)
        record: Dict[str, Any] = json.loads(self._file.read(info.length))
        # Framed records were indexed by their table key; the record UID is
        # authoritative, so a hand-edited key that disagrees is rejected.
        if get_record_uid(record) == uid:
            return record
        else:
            raise ValueError(f"Symbolic block table key {uid} does not match its record uid")

    def set_record(self, uid: int, record: Dict[str, Any]) -> None:
        """Store a record, replacing any previous one with the same UID.

        The new bytes are appended; the old ones stay unused in the file until
        the store is closed. A replaced UID keeps its place in the table order.

        :param uid: Authoritative persisted block identity.
        :param record: Current record, including compatibility migrations.
        :return: None.
        """
        encoded: bytes = json.dumps(record, separators=(",", ":")).encode("utf-8")
        self.add_encoded(uid=uid, record=record, encoded=encoded)

    def add_encoded(self, uid: int, record: Dict[str, Any] | None, encoded: bytes) -> None:
        """Append the bytes a record was read from, without encoding it again.

        :param uid: Authoritative persisted block identity.
        :param record: Decoded record, used only to index its links, or None
            when it was framed without decoding.
        :param encoded: Valid JSON for exactly this record.
        :return: None.
        """
        self._file.seek(0, SEEK_END)
        offset: int = self._file.tell()
        self._file.write(encoded)
        self._index[uid] = StoredBlockInfo(offset, len(encoded), record)

    def has_record(self, uid: int) -> bool:
        """Check whether a block exists, without reading it.

        :param uid: Candidate persisted identity.
        :return: Whether the record exists.
        """
        return uid in self._index

    def get_uids(self) -> List[int]:
        """List the block identities in table order, without decoding records.

        :return: Block UIDs.
        """
        return list(self._index)

    def get_info(self, uid: int) -> StoredBlockInfo | None:
        """Read the hierarchy links, decoding a framed record the first time.

        Only the legacy migrations ask for it, so files that skip them never
        decode a record outside the parser.

        :param uid: Persisted block identity.
        :return: Lightweight metadata, or None for an absent record.
        """
        info: StoredBlockInfo | None = self._index.get(uid, None)
        if info is not None and not info.links_indexed:
            info.index_links(record=self.get_record(uid))
        else:
            pass
        return info

    def close(self) -> None:
        """Release the backing file once the records are no longer needed.

        :return: None.
        """
        self._file.close()
        self._index.clear()


def get_record_uid(record: Any) -> int:
    """Validate a decoded record and return its authoritative UID.

    :param record: Decoded JSON value.
    :return: Block UID.
    """
    uid: Any = record.get("uid", None) if isinstance(record, dict) else None
    if isinstance(uid, int) and not isinstance(uid, bool):
        return uid
    else:
        raise ValueError("Symbolic block records must be JSON objects with an integer uid")


def build_symbolic_block_store(blocks: SymbolicBlockStore | Dict[Any, Dict[str, Any]],
                               logger: Logger | None) -> SymbolicBlockStore:
    """Give a block table as a store, wrapping an in-memory table into one.

    Archives already give a store, which is returned as is. An in-memory table
    (JSON objects keyed by any transport key) is re-keyed by each record's own
    UID, because JSON may have turned the outer key into a string. Records
    without a valid UID are reported and skipped.

    :param blocks: Streamed store, or decoded records keyed by any key.
    :param logger: Receives a warning for each skipped record, if given.
    :return: Store holding the table.
    """
    if isinstance(blocks, SymbolicBlockStore):
        return blocks
    else:
        store: SymbolicBlockStore = SymbolicBlockStore()
        record: Any
        for record in blocks.values():
            uid: Any = record.get("uid", None) if isinstance(record, dict) else None
            if isinstance(uid, int) and not isinstance(uid, bool):
                store.set_record(uid=uid, record=record)
            elif logger is not None:
                logger.add_warning(msg="Invalid dynamic block UID",
                                   device="",
                                   value=None,
                                   device_property="uid",
                                   device_class="Block:0")
            else:
                pass
        return store
