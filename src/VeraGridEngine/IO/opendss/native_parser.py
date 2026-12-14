# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Read an OpenDSS master script into an inspectable intermediate model.

This is a deliberately partial interpreter; diagnostics identify commands and
syntax that it cannot apply. It does not execute OpenDSS or solve a circuit.
"""

from pathlib import Path
import re

from VeraGridEngine.basic_structures import Logger


class DSSObject:
    """An OpenDSS object and the properties assigned to it, in script order."""

    __slots__ = ('class_name', 'name', 'properties', 'linecode_states', 'property_directories')

    def __init__(self, class_name: str, name: str) -> None:
        """Create an object with its OpenDSS class and name.

        :param class_name: Object class.
        :param name: Object name.
        """
        self.class_name: str = class_name.lower()
        self.name: str = name.lower()
        self.properties: list[tuple[str, str]] = list()
        self.linecode_states: dict[int, list[tuple[str, str]]] = dict()
        self.property_directories: dict[str, Path] = dict()


class DSSCircuit:
    """Objects and diagnostics produced by interpreting a master script."""

    __slots__ = ('objects', 'logger', 'active', 'directory', 'files', 'options')

    def __init__(self, logger: Logger) -> None:
        """Create an empty interpreter state.

        :param logger: Diagnostic destination.
        """
        self.objects: dict[str, DSSObject] = dict()
        self.options: dict[str, str] = dict()
        self.logger: Logger = logger
        self.active: DSSObject | None = None
        self.directory: Path = Path.cwd()
        self.files: list[Path] = list()


def _properties(text: str) -> list[tuple[str, str]] | None:
    """Parse named assignments while retaining their order and original values.

    :param text: Assignment text following a command.
    :return: Assignments, or None when unsupported syntax is encountered.
    """
    pattern: str = r'''\s*([^\s=,]+)\s*=\s*("[^"]*"|'[^']*'|\([^)]*\)|\[[^]]*\]|\{[^}]*\}|[^\s,]+)\s*,?'''
    result: list[tuple[str, str]] = list()
    position: int = 0
    while position < len(text):
        match: re.Match[str] | None = re.match(pattern, text[position:])
        if match is None:
            if text[position:].strip():
                return None
            else:
                break
        else:
            result.append((match.group(1).lower(), match.group(2).strip('"\'')))
            position += match.end()
    return result



def _positional_properties(text: str, class_name: str) -> list[tuple[str, str]] | None:
    """Resolve positional parameters using the OpenDSS device property order.

    :param text: Assignment text.
    :param class_name: Device class.
    :return: Ordered named properties, or None for unsupported positions.
    """
    orders: dict[str, list[str]] = {
        'circuit': ['bus1', 'basekv', 'pu', 'angle', 'frequency', 'phases', 'mvasc3', 'mvasc1', 'x1r1', 'x0r0', 'isc3', 'isc1', 'r1', 'x1', 'r0', 'x0'],
        'vsource': ['bus1', 'basekv', 'pu', 'angle', 'frequency', 'phases', 'mvasc3', 'mvasc1', 'x1r1', 'x0r0', 'isc3', 'isc1', 'r1', 'x1', 'r0', 'x0'],
        'line': ['bus1', 'bus2', 'linecode', 'length', 'phases', 'r1', 'x1', 'r0', 'x0', 'c1', 'c0', 'rmatrix', 'xmatrix', 'cmatrix', 'switch'],
        'load': ['phases', 'bus1', 'kv', 'kw', 'pf', 'model', 'yearly', 'daily', 'duty', 'growth', 'conn', 'kvar'],
    }
    order: list[str] | None = orders.get(class_name, None)
    pattern: str = r'''\s*(?:([^\s=,]+)\s*=\s*)?("[^"]*"|'[^']*'|\([^)]*\)|\[[^]]*\]|\{[^}]*\}|[^\s,=]+)\s*,?'''
    result: list[tuple[str, str]] = list()
    position: int = 0
    pointer: int = -1
    while position < len(text):
        match: re.Match[str] | None = re.match(pattern, text[position:])
        if match is None:
            if text[position:].strip():
                return None
            else:
                break
        else:
            name: str = match.group(1).lower() if match.group(1) else ''
            value: str = match.group(2).strip('"\'')
            if name:
                if order is not None and name in order:
                    pointer = order.index(name)
                else:
                    pass
            elif order is not None and pointer + 1 < len(order):
                pointer += 1
                name = order[pointer]
            else:
                return None
            result.append((name, value))
            position += match.end()
    return result

def _apply(circuit: DSSCircuit, obj: DSSObject, text: str, location: str) -> None:
    """Apply named assignments, including a same-class Like operation.

    :param circuit: Interpreter state.
    :param obj: Active object.
    :param text: Property assignments.
    :param location: Source file and line for diagnostics.
    """
    assignments: list[tuple[str, str]] | None = _properties(text)
    if assignments is None:
        assignments = _positional_properties(text, obj.class_name)
    else:
        pass
    if assignments is None:
        circuit.logger.add_warning(msg="Unsupported property syntax", device=f"{obj.class_name}.{obj.name}", value=f'{text} ({location})', device_class="OpenDSS parser")
    else:
        for name, value in assignments:
            # These unambiguous aliases occur in EPRI feeder load definitions.
            if obj.class_name == 'load' and name == 'bus':
                name = 'bus1'
            elif obj.class_name == 'load' and name == 'mode':
                name = 'model'
            else:
                pass
            if name == 'like':
                source: DSSObject | None = circuit.objects.get(f'{obj.class_name}.{value.lower()}', None)
                if source is None or source is obj:
                    circuit.logger.add_warning(msg="Unknown Like target", device=f"{obj.class_name}.{obj.name}", value=f'{value} ({location})', device_class="OpenDSS parser")
                else:
                    offset: int = len(obj.properties)
                    obj.properties.extend(source.properties)
                    obj.property_directories.update(source.property_directories)
                    for index, properties in source.linecode_states.items():
                        obj.linecode_states[offset + index] = list(properties)
            else:
                if obj.class_name == 'line' and name == 'linecode':
                    code: DSSObject | None = circuit.objects.get(f'linecode.{value.lower()}', None)
                    if code is None:
                        circuit.logger.add_warning(msg='Unknown LineCode', device=f'{obj.class_name}.{obj.name}', value=f'{value} ({location})', device_class='OpenDSS parser')
                    else:
                        obj.linecode_states[len(obj.properties)] = list(code.properties)
                else:
                    pass
                obj.properties.append((name, value))
                obj.property_directories[name] = circuit.directory


def _read_file(circuit: DSSCircuit, path: Path, compile_file: bool) -> None:
    """Interpret a file recursively, preserving Redirect and Compile directories.

    :param circuit: Interpreter state.
    :param path: File path, relative to the current DSS directory.
    :param compile_file: Whether Compile changes the current directory.
    """
    requested: Path = (circuit.directory / path).resolve()
    # Resolve each path component because DSS projects often come from Windows.
    resolved: Path = Path(requested.anchor)
    for component in requested.parts[1:]:
        candidate: Path = resolved / component
        if not candidate.exists() and resolved.is_dir():
            matches: list[Path] = [item for item in resolved.iterdir() if item.name.lower() == component.lower()]
            candidate = matches[0] if len(matches) == 1 else candidate
        else:
            pass
        resolved = candidate
    if not resolved.is_file() and not resolved.suffix:
        candidate = resolved.with_suffix('.dss')
        if not candidate.is_file() and candidate.parent.is_dir():
            matches = [item for item in candidate.parent.iterdir() if item.name.lower() == candidate.name.lower()]
            candidate = matches[0] if len(matches) == 1 else candidate
        else:
            pass
        resolved = candidate
    else:
        pass
    if resolved in circuit.files:
        circuit.logger.add_error(msg="Recursive OpenDSS file reference", value=resolved, device_class="OpenDSS parser")
        return
    else:
        pass
    if not resolved.is_file():
        circuit.logger.add_error(msg="OpenDSS file not found", value=resolved, device_class="OpenDSS parser")
        return
    else:
        pass
    previous: Path = circuit.directory
    circuit.directory = resolved.parent
    circuit.files.append(resolved)
    circuit.logger.add_info(msg='Read OpenDSS file', value=resolved, device_class='OpenDSS import')
    try:
        block_comment: bool = False
        for number, raw in enumerate(resolved.read_text(encoding='utf-8-sig').splitlines(), 1):
            if raw.startswith('/*'):
                block_comment = True
            else:
                pass
            if block_comment:
                if '*/' in raw:
                    block_comment = False
                else:
                    pass
                raw = ''
            else:
                pass
            # Strip comments only outside quoted values.
            quote: str = ''
            end: int = len(raw)
            for index, character in enumerate(raw):
                if character in ('"', "'"):
                    if quote == character:
                        quote = ''
                    elif not quote:
                        quote = character
                    else:
                        pass
                elif not quote and (character == '!' or raw[index:index + 2] == '//'):
                    end = index
                    break
                else:
                    pass
            line: str = raw[:end].strip()
            if line:
                _command(circuit, line, f'{resolved}:{number}')
            else:
                pass
    finally:
        circuit.files.pop()
        if not compile_file:
            circuit.directory = previous
        else:
            pass


def _command(circuit: DSSCircuit, line: str, location: str) -> None:
    """Apply one supported command to the intermediate circuit.

    :param circuit: Interpreter state.
    :param line: Command text.
    :param location: Source file and line for diagnostics.
    """
    parts: list[str] = line.split(None, 1)
    command: str = parts[0].lower()
    rest: str = parts[1].strip() if len(parts) > 1 else ''
    if command in ('redirect', 'compile'):
        delimiters: dict[str, str] = {'(': ')', '[': ']', '"': '"', "'": "'"}
        closing: str | None = delimiters.get(rest[:1], None)
        if closing is not None and rest.endswith(closing) and len(rest) >= 2:
            filename: str = rest[1:-1]
        elif rest and not any(character.isspace() for character in rest):
            filename = rest
        else:
            filename = ''
        if filename:
            _read_file(circuit, Path(filename.replace('\\', '/')), command == 'compile')
        else:
            circuit.logger.add_error(msg="Invalid OpenDSS file reference", device=location, value=rest, device_property=command, device_class="OpenDSS parser")
    elif command == 'set':
        options: list[tuple[str, str]] | None = _properties(rest)
        if options is None:
            circuit.logger.add_warning(msg='Unsupported Set syntax', device=location, value=line, device_class='OpenDSS parser')
        else:
            for option_name, option_value in options:
                circuit.options[option_name] = option_value
    elif command == 'clear':
        circuit.objects.clear()
        circuit.active = None
    elif command in ('new', 'edit'):
        target: list[str] = rest.split(None, 1)
        if not target or '.' not in target[0]:
            circuit.logger.add_warning(msg="Invalid object command", device=location, value=line, device_class="OpenDSS parser")
        else:
            key: str = target[0].lower().removeprefix('object=')
            obj: DSSObject | None = circuit.objects.get(key, None)
            if command == 'new' and obj is None:
                class_name, name = key.split('.', 1)
                obj = DSSObject(class_name, name)
                circuit.objects[key] = obj
            elif command == 'new':
                # OpenDSS treats a duplicate New as an edit by default.
                circuit.logger.add_warning(msg='Duplicate New edits existing object', device=key, value=location, device_class='OpenDSS parser')
            elif obj is None:
                circuit.logger.add_warning(msg="Unknown object", device=key, value=location, device_class="OpenDSS parser")
            else:
                pass
            circuit.active = obj
            if obj is not None and len(target) > 1:
                _apply(circuit, obj, target[1], location)
            else:
                pass
    elif command in ('select', 'enable', 'disable'):
        target_name: str = rest.split(None, 1)[0].lower().removeprefix('object=') if rest else ''
        target_object: DSSObject | None = circuit.objects.get(target_name, None)
        if target_object is None:
            circuit.logger.add_warning(msg='Unknown object', device=target_name, value=location, device_class='OpenDSS parser')
        else:
            circuit.active = target_object
            if command in ('enable', 'disable'):
                target_object.properties.append(('enabled', 'yes' if command == 'enable' else 'no'))
            else:
                pass
    elif command in ('~', 'more'):
        if circuit.active is None:
            circuit.logger.add_warning(msg="Continuation without an active object", device=location, device_class="OpenDSS parser")
        else:
            _apply(circuit, circuit.active, rest, location)
    elif '=' in parts[0] and parts[0].count('.') >= 2:
        # The default executive command is an edit of class.name.property.
        address, first_value = parts[0].split('=', 1)
        class_name, object_name, property_name = address.lower().split('.', 2)
        target_object = circuit.objects.get(f'{class_name}.{object_name}', None)
        if target_object is None:
            circuit.logger.add_warning(msg='Unknown object', device=f'{class_name}.{object_name}', value=location, device_class='OpenDSS parser')
        else:
            circuit.active = target_object
            _apply(circuit, target_object, f'{property_name}={first_value} {rest}', location)
    else:
        circuit.logger.add_warning(msg="Unsupported OpenDSS command", device=location, value=line, device_class="OpenDSS parser")


def parse_opendss(path: str, logger: Logger | None = None) -> DSSCircuit:
    """Interpret a master DSS file and return its intermediate object model.

    Relative Redirect paths are resolved from the file containing the command;
    Compile changes the interpreter's current directory. Unimplemented commands
    are reported to the logger, so callers can assess model completeness.

    :param path: Path to the master file.
    :param logger: Optional destination for diagnostics.
    :return: Intermediate OpenDSS circuit.
    """
    import_logger: Logger = logger if logger is not None else Logger()
    circuit: DSSCircuit = DSSCircuit(import_logger)
    master: Path = Path(path).resolve()
    _read_file(circuit, master, True)
    return circuit
