# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0


from collections.abc import Iterable
from pathlib import Path
import sqlite3

from VeraGridEngine.Utils.app_paths import get_veragrid_user_directory


class BlockStringCache:
    """
    This class serves as cache for already generated equations in the past
    """
    # Fixed instance state keeps the cache object compact and attribute lookups direct.
    __slots__ = ("conn", "cache", "_pending", "_missing", "_closed")

    def __init__(self, db_path: str | Path | None = None) -> None:
        """

        :param db_path: Optional SQLite DB path, defaulting to VeraGrid user data.
        """
        # Prepare cleanup before opening SQLite, since construction can fail.
        self._closed: bool = True
        self.cache: dict[str, str] = dict()
        self._pending: dict[str, str] = dict()
        self._missing: set[str] = set()
        # SQLite is only the persistent second level; normal reads hit ``cache`` first.
        if db_path is None:
            database_path: Path = get_veragrid_user_directory() / "block_cache.sqlite"
        else:
            database_path = Path(db_path)
        # A finished simulation can release its cache later on the GUI thread.
        self.conn = sqlite3.connect(database_path, check_same_thread=False)
        self._closed = False
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA synchronous=NORMAL;")
        self.conn.execute("PRAGMA mmap_size=268435456;")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS blocks (id TEXT PRIMARY KEY, code TEXT)"
        )

    def _fetch(self, block_id: str) -> str | None:
        """
        Fetch from the sqlite
        :param block_id: Block identifier
        :return:
        """
        # Do not repeat a disk query for identifiers already known not to exist.
        if block_id in self._missing:
            return None
        # Load a cold entry once, then retain it in the in-memory cache for later reads.
        row = self.conn.execute(
            "SELECT code FROM blocks WHERE id = ?", (block_id,)
        ).fetchone()
        if row is None:
            self._missing.add(block_id)
            return None
        self.cache[block_id] = row[0]
        return row[0]

    def __getitem__(self, block_id: str) -> str:
        """
        Get any item given a block id
        :param block_id: Bloc identifier
        :return: equation(s) stored
        """
        # A memory-cache hit is the hot path: one dictionary lookup and no SQLite work.
        code: str | None = self.cache.get(block_id, None)
        if code is not None:
            return code
        # Only cache misses need to consult the persistent cache.
        code = self._fetch(block_id)
        if code is not None:
            return code
        raise KeyError(block_id)

    def __setitem__(self, block_id: str, code: str) -> None:
        """
        Set item
        :param block_id: Block identifier
        :param code: string associated
        :return: Nothing
        """
        self.cache[block_id] = code
        self._pending[block_id] = code
        self._missing.discard(block_id)

    def __contains__(self, block_id: str) -> bool:
        """
        Is the Block ID in the cache? else is it on the SQLIte cache?
        :param block_id: Block id
        :return: True/False
        """
        # Check local memory before potentially issuing a SQLite query.
        code: str | None = self.cache.get(block_id, None)
        if code is not None:
            return True
        code = self._fetch(block_id)
        return code is not None

    def get(self, block_id: str, default: str | None = None) -> str | None:
        """
        Get item
        :param block_id: Block identifier
        :param default:
        :return:
        """
        # Keep the common ``get`` path independent from ``__contains__`` to avoid a
        # duplicate in-memory lookup when the entry is already cached.
        code: str | None = self.cache.get(block_id, None)
        if code is not None:
            return code
        code = self._fetch(block_id)
        if code is not None:
            return code
        return default

    def prefetch(self, block_ids: Iterable[str], chunk_size=900) -> None:
        """
        Preload a bunch of block ID's
        :param block_ids: List of block id's
        :param chunk_size:  Size of the preloading chunk
        :return: Nothing
        """
        # Exclude known memory hits and misses before batching the remaining disk reads.
        to_fetch = [
            bid for bid in set(block_ids)
            if self.cache.get(bid, None) is None and bid not in self._missing
        ]
        for i in range(0, len(to_fetch), chunk_size):
            chunk = to_fetch[i : i + chunk_size]
            placeholders = ",".join("?" * len(chunk))
            rows = self.conn.execute(
                f"SELECT id, code FROM blocks WHERE id IN ({placeholders})", chunk
            ).fetchall()
            found = dict(rows)
            self.cache.update(found)
            self._missing.update(set(chunk) - found.keys())

    def flush(self) -> None:
        if self._closed:
            pass
        elif self._pending:
            with self.conn:
                self.conn.executemany(
                    "INSERT OR REPLACE INTO blocks (id, code) VALUES (?, ?)",
                    self._pending.items(),
                )
            self._pending.clear()
        else:
            pass

    def close(self) -> None:
        """
        Close DB
        :return:
        """
        if self._closed:
            pass
        else:
            self.flush()
            self.conn.close()
            self._closed = True

    def __del__(self) -> None:
        """Close a cache dropped by a short-lived editor or direct problem.

        :return: None.
        """
        if self._closed:
            pass
        else:
            self.close()

    def __enter__(self) -> "BlockStringCache":
        return self

    def __exit__(self, *exc) -> None:
        """
        On-exit, close as well
        :param exc:
        :return:
        """
        self.close()
