# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Write and stream the ``blocks.symbolic`` archive member.

The member is written as valid JSON with exactly one compact record per line::

    {
    "12":{"uid":12,...},
    "13":{"uid":13,...}
    }

Any JSON reader can still decode it whole, which keeps older VeraGrid releases
compatible. The streaming reader frames that layout by its line breaks, without
decoding the records: each one is decoded once, later, when the block is built.
Other layouts (indented tables from older archives, single-line tables) are
read by the C JSON decoder, which finds the end of each record while decoding
it. Line breaks and the indentation after them are removed from each chunk as
it is read, so indented records are decoded once, at about the cost of compact
ones. Records are stored as read in a SymbolicBlockStore.
"""

from __future__ import annotations

import json
import re
import shutil
import time
import zipfile
from io import TextIOWrapper
from tempfile import TemporaryFile
from typing import Any, BinaryIO, Dict

from VeraGridEngine.IO.veragrid.generic_io_functions import CustomJSONizer
from VeraGridEngine.Utils.Symbolic.block_record_store import SymbolicBlockStore, get_record_uid


class _BlockTableReader:
    """Decode one value at a time from a streamed JSON block table.

    ``json.JSONDecoder.raw_decode`` frames and decodes a complete JSON value in
    one pass of the C decoder, so record boundaries are never searched in
    Python. The reader only keeps a bounded text window: consumed text is
    dropped whenever more input is read.

    Line breaks and the indentation after them are removed from every chunk.
    JSON strings cannot contain a raw line break, so this only touches the
    whitespace between tokens, and tokens that need a separator always have
    a comma, colon or bracket between them. Removing it lets a huge indented
    record from an older archive fit in a buffer about ten times smaller,
    so it is retried and decoded far fewer times.
    """

    __slots__ = ("_stream", "_decoder", "_buffer", "_position", "_eof", "_chunk_size", "_line_indent")

    def __init__(self, stream: TextIOWrapper, chunk_size: int) -> None:
        """Prepare bounded text reads from one archive member.

        :param stream: Text view of the member.
        :param chunk_size: Characters requested per read.
        :return: None.
        """
        self._stream: TextIOWrapper = stream
        self._decoder: json.JSONDecoder = json.JSONDecoder()
        self._buffer: str = ""
        self._position: int = 0
        self._eof: bool = False
        self._chunk_size: int = chunk_size
        # A chunk may start in the middle of an indentation run; the spaces left
        # there are ordinary JSON whitespace.
        self._line_indent: re.Pattern[str] = re.compile(r"[\r\n]+[ \t]*")

    def _read_more(self) -> None:
        """Drop consumed text and append the next part of the member.

        A record that still does not decode after a read is retried with a read
        as large as the pending text, so the buffer doubles. This keeps the work
        linear when a corrupt member forces reading up to its end.

        :return: None.
        """
        # The target counts text after the indentation is removed; otherwise an
        # indented record would grow by a tenth of a read per retry and be
        # decoded hundreds of times.
        target: int = max(self._chunk_size, len(self._buffer) - self._position)
        parts: list[str] = list()
        added: int = 0
        while added < target and not self._eof:
            chunk: str = self._stream.read(self._chunk_size)
            if len(chunk) == 0:
                self._eof = True
            else:
                # Tables saved one record per line have no indentation, so the
                # whole-chunk regex scan is skipped for them.
                has_indent: bool = "\n " in chunk or "\n\t" in chunk
                stripped: str = self._line_indent.sub("", chunk) if has_indent else chunk
                parts.append(stripped)
                added += len(stripped)
        self._buffer = self._buffer[self._position:] + "".join(parts)
        self._position = 0

    def peek(self) -> str:
        """Find the next non-whitespace character without consuming it.

        :return: Next character, or an empty string at the end of the member.
        """
        found: bool = False
        while not found:
            # Whitespace between table entries is short (a newline and the
            # indentation), so a character loop costs little here.
            while self._position < len(self._buffer) and self._buffer[self._position] in " \t\r\n":
                self._position += 1
            if self._position < len(self._buffer) or self._eof:
                found = True
            else:
                self._read_more()
        if self._position < len(self._buffer):
            return self._buffer[self._position]
        else:
            return ""

    def consume(self, expected: str) -> None:
        """Consume required JSON punctuation.

        :param expected: Required character.
        :return: None.
        """
        if self.peek() == expected:
            self._position += 1
        else:
            raise ValueError("Invalid symbolic block table: expected " + expected)

    def decode_value(self) -> tuple[Any, str]:
        """Decode the next JSON value, reading more input while it is incomplete.

        A value cut by the end of the buffer and a corrupt value raise the same
        decoder error, so the reader keeps reading until the value decodes or
        the member ends. Keys and records are strings and objects, which only
        decode once their closing delimiter is present, so a cut value can
        never decode to a shorter one.

        :return: Decoded value and the exact text it was decoded from.
        """
        self.peek()
        value: Any = None
        end: int = -1
        while end < 0:
            try:
                value, end = self._decoder.raw_decode(self._buffer, self._position)
            except json.JSONDecodeError:
                if self._eof:
                    raise
                else:
                    self._read_more()
        text: str = self._buffer[self._position:end]
        self._position = end
        return value, text


def _frame_compact_line(line: bytes, store: SymbolicBlockStore) -> bool:
    """Store one ``"uid":{...}`` line of the compact layout without decoding it.

    JSON strings cannot hold a raw line break, so a line is exactly one entry.
    The record is only checked to be an object; it is decoded, and its UID
    checked against the key, when the block is built.

    :param line: Entry line without its line break and trailing comma.
    :param store: Store receiving the record bytes.
    :return: Whether the line had the compact entry form.
    """
    key_end: int = line.find(b'":', 1)
    if line.startswith(b'"') and key_end > 1:
        key: bytes = line[1:key_end]
        record_text: bytes = line[key_end + 2:]
        if key.isdigit() and record_text.startswith(b"{") and record_text.endswith(b"}"):
            store.add_encoded(uid=int(key), record=None, encoded=record_text)
            return True
        else:
            return False
    else:
        return False


def _frame_compact_table(source: BinaryIO, store: SymbolicBlockStore, chunk_size: int) -> bool:
    """Frame the one-record-per-line layout of write_symbolic_block_table.

    Lines are split in bytes and records are stored without decoding, so each
    record is decoded once, by the parser. Any other layout, or a line that
    does not have the compact form, stops the framing; the caller then reads
    the member again with the JSON decoder, which accepts any layout.

    :param source: Binary archive member positioned at its start.
    :param store: Empty store receiving the records.
    :param chunk_size: Bytes requested per read.
    :return: Whether the whole member was framed.
    """
    buffer: bytearray = bytearray()
    # Lines are consumed by moving this position; consumed bytes are dropped
    # only when more input is read, not once per line.
    position: int = 0
    eof: bool = False
    opened: bool = False
    closed: bool = False
    # The writer puts a comma after every entry but the last one.
    expects_entry: bool = True
    valid: bool = True
    while valid and not (eof and position >= len(buffer)):
        line_end: int = buffer.find(b"\n", position)
        if line_end < 0 and not eof:
            del buffer[:position]
            position = 0
            chunk: bytes = source.read(chunk_size)
            if len(chunk) == 0:
                eof = True
            else:
                buffer += chunk
        else:
            # A line ends at its break, or at the end of the member.
            stop: int = line_end if line_end >= 0 else len(buffer)
            line: bytes = bytes(buffer[position:stop]).rstrip(b"\r")
            position = stop + 1
            if not opened:
                # "utf-8-sig" archives may start with a byte order mark.
                opened = line.removeprefix(b"\xef\xbb\xbf") == b"{"
                valid = opened
            elif closed:
                # Only blank lines may follow the closing brace.
                valid = len(line.strip()) == 0
            elif line == b"}":
                closed = True
                valid = not expects_entry
            elif expects_entry:
                has_comma: bool = line.endswith(b",")
                entry: bytes = line[:-1] if has_comma else line
                expects_entry = has_comma
                valid = _frame_compact_line(line=entry, store=store)
            else:
                valid = False
    return valid and closed


def read_symbolic_block_store(source: BinaryIO, chunk_size: int = 1 << 22) -> SymbolicBlockStore:
    """Stream a persisted JSON block table into temporary disk storage.

    Any JSON layout is accepted: the one-record-per-line layout written by
    write_symbolic_block_table, the indented layout of older archives, and
    single-line JSON.

    :param source: Binary archive member, owned by this read operation.
    :param chunk_size: Characters requested per read.
    :return: Indexed records without a whole-member JSON buffer.
    """
    store: SymbolicBlockStore = SymbolicBlockStore()
    if source.seekable():
        # Try the compact layout first; reading again from the start is only
        # needed for other layouts, so a non-seekable member skips the attempt.
        start: int = source.tell()
        framed: bool = False
        try:
            framed = _frame_compact_table(source=source, store=store, chunk_size=chunk_size)
        except Exception:
            store.close()
            raise
        if framed:
            return store
        else:
            store.close()
            store = SymbolicBlockStore()
            source.seek(start)
    else:
        pass
    # newline="" keeps the text exactly as stored; "utf-8-sig" drops a BOM.
    text_stream: TextIOWrapper = TextIOWrapper(source, encoding="utf-8-sig", newline="")
    reader: _BlockTableReader = _BlockTableReader(stream=text_stream, chunk_size=chunk_size)
    try:
        reader.consume("{")
        closed: bool = reader.peek() == "}"
        while not closed:
            key: Any
            key_text: str
            key, key_text = reader.decode_value()
            if isinstance(key, str):
                reader.consume(":")
            else:
                raise ValueError("Symbolic block table keys must be strings")
            record: Any
            record_text: str
            record, record_text = reader.decode_value()
            uid: int = get_record_uid(record)
            # The text is already free of line breaks, so it is stored as read.
            store.add_encoded(uid=uid, record=record, encoded=record_text.encode("utf-8"))
            # After a comma the next key is decoded; a trailing comma leaves "}"
            # there, which the decoder rejects.
            separator: str = reader.peek()
            if separator == ",":
                reader.consume(",")
            elif separator == "}":
                closed = True
            else:
                raise ValueError("Invalid symbolic block table separator")
        reader.consume("}")
        if reader.peek() != "":
            raise ValueError("Trailing data after symbolic block table")
        else:
            pass
    except Exception:
        store.close()
        raise
    finally:
        # The archive member belongs to the caller; do not close it with the wrapper.
        text_stream.detach()
    return store


def write_symbolic_block_table(f_zip_ptr: zipfile.ZipFile,
                               filename: str,
                               blocks: Dict[int, Dict[str, Any]]) -> None:
    """Write the block table with one compact record per line.

    Records are encoded into a temporary file first and copied into the archive
    only after all of them encoded, so an unserializable record leaves no
    partial member behind (the caller reports the TypeError and skips it). The
    whole table never exists as a single string.

    :param f_zip_ptr: Archive open for writing.
    :param filename: Member name.
    :param blocks: Block records keyed by UID.
    :return: None.
    """
    with TemporaryFile(mode="w+b") as encoded_table:
        encoded_table.write(b"{")
        first: bool = True
        uid: int
        for uid in blocks:
            if first:
                encoded_table.write(b"\n")
                first = False
            else:
                encoded_table.write(b",\n")
            # Keys are written the way json.dumps writes integer dictionary keys.
            line: str = (json.dumps(str(uid)) + ":"
                         + json.dumps(blocks[uid], separators=(",", ":"), cls=CustomJSONizer))
            encoded_table.write(line.encode("utf-8"))
        if first:
            encoded_table.write(b"}")
        else:
            encoded_table.write(b"\n}")
        # Describe the member the way ZipFile.writestr does; declaring its size
        # up front lets zipfile decide whether ZIP64 records are required.
        member_info: zipfile.ZipInfo = zipfile.ZipInfo(filename=filename,
                                                       date_time=time.localtime(time.time())[:6])
        member_info.compress_type = f_zip_ptr.compression
        member_info.external_attr = 0o600 << 16
        member_info.file_size = encoded_table.tell()
        encoded_table.seek(0)
        with f_zip_ptr.open(member_info, mode="w") as member:
            shutil.copyfileobj(encoded_table, member, 1 << 20)
