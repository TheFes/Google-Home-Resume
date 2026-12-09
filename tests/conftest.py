"""Pytest harness rendering the templates of google_home_resume.yaml outside Home Assistant.

The package is loaded with PyYAML (anchors and aliases are resolved), and the
`variables` steps of the scripts are rendered in order, like Home Assistant
does: each value is rendered with the variables defined before it, and the
result is converted to native types with literal_eval.

Stubs every Home Assistant template extension the package uses, mirroring
homeassistant/helpers/template.py:
  - globals: now(), as_timestamp(), states (callable, iterable, states.domain,
    states['entity_id']), state_attr(), is_state(), is_state_attr(),
    has_value(), expand(), integration_entities(), area_entities(),
    device_entities(), device_attr(), config_entry_id(), iif(), timedelta(),
    as_timedelta()
  - filters: expand, area_entities, device_entities, config_entry_id,
    state_attr, is_state, has_value, iif, bool, round (forgiving_round),
    is_number, as_timestamp, as_timedelta, from_json, to_json
  - tests:   match, search, is_state, has_value, is_number, list, string
  - jinja2 extensions: do, loopcontrols

Entities are registered with add_entity(), which also stores the integration,
config entry, device and area of the entity. The registry is cleared before
every test. Undefined variables which are actually used in a template (printed,
iterated, compared) are logged in UNDEFINED_USED, like Home Assistant logs a
warning for them; the `no_undefined` fixture fails a test when that happens.
"""
from __future__ import annotations

import ast
import json
import math
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jinja2
import pytest
import yaml
from jinja2.sandbox import ImmutableSandboxedEnvironment

ROOT = Path(__file__).resolve().parent.parent
PACKAGE_FILE = ROOT / "google_home_resume.yaml"


def load_package() -> dict:
    return yaml.safe_load(PACKAGE_FILE.read_text(encoding="utf-8"))


PACKAGE = load_package()
SCRIPTS = PACKAGE["script"]
SETTINGS = PACKAGE["homeassistant"]["customize"]["script.google_home_resume"]["settings"]
NOW = datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)

# ---------------------------------------------------------------------------
# entity, device and config entry registry stubs
# ---------------------------------------------------------------------------


@dataclass
class State:
    entity_id: str
    state: str
    attributes: dict = field(default_factory=dict)
    last_updated: datetime = NOW
    last_changed: datetime = NOW

    @property
    def domain(self) -> str:
        return self.entity_id.split(".", 1)[0]

    @property
    def object_id(self) -> str:
        return self.entity_id.split(".", 1)[1]

    @property
    def name(self) -> str:
        return self.attributes.get("friendly_name", self.object_id.replace("_", " "))


@dataclass
class Registry:
    integration: str | None = None
    config_entry: str | None = None
    device: str | None = None
    area: str | None = None


STATES: dict[str, State] = {}
REGISTRY: dict[str, Registry] = {}
DEVICES: dict[str, dict] = {}
UNDEFINED_USED: list[str] = []


def add_entity(
    entity_id: str,
    state="on",
    /,
    *,
    integration: str | None = None,
    config_entry: str | None = None,
    device: str | None = None,
    area: str | None = None,
    **attributes,
) -> State:
    """Register a state and its registry information."""
    st = State(entity_id, str(state), attributes)
    STATES[entity_id] = st
    REGISTRY[entity_id] = Registry(integration, config_entry, device, area)
    return st


def add_device(device_id: str, name: str, area: str | None = None) -> None:
    DEVICES[device_id] = {"id": device_id, "name": name, "area_id": area}


def add_cast(entity_id: str, state="idle", *, name: str | None = None, device_name: str | None = None, **attributes) -> State:
    """Add a cast media_player. Players without device_class are players with a screen."""
    name = name or entity_id.split(".", 1)[1].replace("_", " ").title()
    device = f"device_{entity_id.split('.', 1)[1]}"
    add_device(device, device_name or name)
    attributes.setdefault("friendly_name", name)
    attributes.setdefault("volume_level", 0.3)
    return add_entity(entity_id, state, integration="cast", config_entry="cast_entry", device=device, **attributes)


def add_spotcast_device(spotify_name: str, account: str, entry_id: str, active: bool) -> State:
    """Add a Spotify Connect device like Spotcast v6 creates it for an account."""
    slug = re.sub(r"[^a-z0-9]+", "_", f"{spotify_name}_{account}".lower()).strip("_")
    return add_entity(
        f"media_player.{slug}_spotcast",
        "on" if active else "off",
        integration="spotcast",
        config_entry=entry_id,
        friendly_name=f"Spotcast ({account}) - {spotify_name}",
        name=spotify_name,
        is_active=active,
        type="Speaker",
    )


def add_spotcast_devices_sensor(account: str, entry_id: str, devices: list, state=None) -> State:
    """Add the Spotify Devices sensor of a Spotcast account, its state is the number of devices."""
    return add_entity(
        f"sensor.spotcast_{account}_spotify_devices",
        len(devices) if state is None else state,
        integration="spotcast",
        config_entry=entry_id,
        devices=devices,
    )


def add_spotcast_account(account: str, entry_id: str, default: bool = False) -> None:
    """Add the profile sensor and default account binary sensor of a Spotcast account."""
    add_entity(f"sensor.spotcast_{account}_spotify_profile", "ok", integration="spotcast", config_entry=entry_id, id=account, entry_id=entry_id)
    add_entity(
        f"binary_sensor.spotcast_{account}_is_default_account",
        "on" if default else "off",
        integration="spotcast",
        config_entry=entry_id,
    )


@pytest.fixture(autouse=True)
def _clear_registry():
    STATES.clear()
    REGISTRY.clear()
    DEVICES.clear()
    UNDEFINED_USED.clear()
    yield


@pytest.fixture()
def no_undefined():
    """Fail the test when a template used an undefined variable."""
    yield
    assert UNDEFINED_USED == [], f"undefined variables used: {UNDEFINED_USED}"


# ---------------------------------------------------------------------------
# template function stubs
# ---------------------------------------------------------------------------

_SENTINEL = object()


def _state_obj(entity_id):
    return STATES.get(entity_id) if isinstance(entity_id, str) else None


def _states_call(entity_id, *args, **kwargs):
    st = _state_obj(entity_id)
    return st.state if st else "unknown"


class _Domain:
    def __init__(self, domain):
        self._domain = domain

    def __iter__(self):
        return iter(sorted((s for s in STATES.values() if s.domain == self._domain), key=lambda s: s.entity_id))

    def __getattr__(self, object_id):
        if object_id.startswith("_"):
            raise AttributeError(object_id)
        return STATES.get(f"{self._domain}.{object_id}")


class _States:
    def __call__(self, entity_id, *args, **kwargs):
        return _states_call(entity_id)

    def __iter__(self):
        return iter(sorted(STATES.values(), key=lambda s: s.entity_id))

    def __getitem__(self, entity_id):
        return STATES.get(entity_id)

    def __getattr__(self, domain):
        if domain.startswith("_"):
            raise AttributeError(domain)
        return _Domain(domain)


def _state_attr(entity_id, attribute):
    st = _state_obj(entity_id)
    return st.attributes.get(attribute) if st else None


def _is_state(entity_id, value) -> bool:
    st = _state_obj(entity_id)
    values = value if isinstance(value, list) else [value]
    return st is not None and st.state in values


def _is_state_attr(entity_id, attribute, value) -> bool:
    st = _state_obj(entity_id)
    return st is not None and attribute in st.attributes and st.attributes[attribute] == value


def _has_value(entity_id) -> bool:
    st = _state_obj(entity_id)
    return st is not None and st.state not in ("unknown", "unavailable")


def _expand(*args) -> list:
    """HA expand: entities and lists of entities, groups are replaced by their members."""
    search = list(args)
    found = {}
    while search:
        entity = search.pop()
        if isinstance(entity, str):
            entity_id = entity
            entity = STATES.get(entity)
            if entity is None:
                continue
        elif isinstance(entity, State):
            entity_id = entity.entity_id
        elif isinstance(entity, (list, tuple, set)) or hasattr(entity, "__iter__") and not isinstance(entity, (dict, jinja2.Undefined)):
            search += list(entity)
            continue
        else:
            continue
        if entity_id.startswith("group.") or (REGISTRY.get(entity_id) and REGISTRY[entity_id].integration == "group"):
            search += list(entity.attributes.get("entity_id", []))
        else:
            found[entity_id] = entity
    return sorted(found.values(), key=lambda s: s.entity_id)


def _integration_entities(integration: str) -> list:
    return [e for e, r in REGISTRY.items() if r.integration == integration]


def _config_entry_id(entity_id):
    reg = REGISTRY.get(entity_id)
    return reg.config_entry if reg else None


def _device_id(entity_id):
    reg = REGISTRY.get(entity_id)
    return reg.device if reg else None


def _device_attr(device_or_entity_id, attr):
    device = DEVICES.get(device_or_entity_id) or DEVICES.get(_device_id(device_or_entity_id))
    return device.get(attr) if device else None


def _device_entities(device_id) -> list:
    return [e for e, r in REGISTRY.items() if r.device == device_id]


def _area_entities(area_id) -> list:
    entities = [e for e, r in REGISTRY.items() if r.area == area_id]
    devices = [d for d, info in DEVICES.items() if info.get("area_id") == area_id]
    entities += [e for e, r in REGISTRY.items() if r.device in devices and r.area is None and e not in entities]
    return entities


def _iif(value, if_true=True, if_false=False, if_none=_SENTINEL):
    if value is None and if_none is not _SENTINEL:
        return if_none
    return if_true if value else if_false


def _ha_bool(value, default=_SENTINEL):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        v = value.lower().strip()
        if v in ("1", "true", "yes", "on", "enable"):
            return True
        if v in ("0", "false", "no", "off", "disable"):
            return False
    if default is _SENTINEL:
        raise ValueError(f"bool got invalid input {value!r}")
    return default


def _ha_round(value, precision=0, method="common", default=_SENTINEL):
    try:
        value = float(value)
        if method == "ceil":
            value = math.ceil(value * 10**precision) / 10**precision
        elif method == "floor":
            value = math.floor(value * 10**precision) / 10**precision
        else:
            value = round(value, precision)
        return int(value) if precision == 0 else value
    except (ValueError, TypeError):
        if default is _SENTINEL:
            raise
        return default


def _is_number(value) -> bool:
    try:
        fvalue = float(value)
    except (ValueError, TypeError):
        return False
    return not (math.isnan(fvalue) or math.isinf(fvalue))


def _as_timestamp(value, default=_SENTINEL):
    if isinstance(value, datetime):
        return value.timestamp()
    try:
        return datetime.fromisoformat(str(value)).timestamp()
    except ValueError:
        if default is _SENTINEL:
            raise
        return default


_DURATION = re.compile(
    r"^(?:(?P<days>-?\d+) (days?, )?)?"
    r"(?P<sign>-?)"
    r"((?:(?P<hours>\d+):)(?=\d+:\d+))?"
    r"(?:(?P<minutes>\d+):)?"
    r"(?P<seconds>\d+)(?:[.,](?P<microseconds>\d{1,6})\d{0,6})?$"
)


def _as_timedelta(value):
    """homeassistant.util.dt.parse_duration (Django's standard duration format), None if it can't be parsed."""
    match = _DURATION.match(str(value))
    if not match:
        return None
    kw = match.groupdict()
    sign = -1 if kw.pop("sign", "+") == "-" else 1
    if kw.get("microseconds"):
        kw["microseconds"] = kw["microseconds"].ljust(6, "0")
    days = timedelta(float(kw.pop("days", 0) or 0))
    parts = {k: float(v) for k, v in kw.items() if v is not None and k in ("hours", "minutes", "seconds", "microseconds")}
    return days + sign * timedelta(**parts)


def _regex_match(value, pattern="") -> bool:
    if not isinstance(value, str):
        value = str(value)
    return re.match(pattern, value) is not None


def _regex_search(value, pattern="") -> bool:
    if not isinstance(value, str):
        value = str(value)
    return re.search(pattern, value) is not None


class TrackingUndefined(jinja2.Undefined):
    """Like Home Assistant's LoggingUndefined: log when an undefined value is used."""

    def _log(self):
        UNDEFINED_USED.append(self._undefined_name or self._undefined_hint or "?")

    def __str__(self):
        self._log()
        return ""

    def __iter__(self):
        self._log()
        return iter(())

    def __bool__(self):
        self._log()
        return False

    def __len__(self):
        self._log()
        return 0

    def __eq__(self, other):
        self._log()
        return type(self) is type(other)

    def __ne__(self, other):
        return not self.__eq__(other)

    def __hash__(self):
        return id(type(self))


class Context:
    def __init__(self, context_id="01KBCONTEXTID0000000000000"):
        self.id = context_id
        self.parent_id = None
        self.user_id = None

    def __str__(self):
        return f"<Context id={self.id}>"


def make_env() -> jinja2.Environment:
    env = ImmutableSandboxedEnvironment(
        extensions=["jinja2.ext.do", "jinja2.ext.loopcontrols"],
        undefined=TrackingUndefined,
    )
    env.globals.update(
        now=lambda: NOW,
        utcnow=lambda: NOW,
        as_timestamp=_as_timestamp,
        states=_States(),
        state_attr=_state_attr,
        is_state=_is_state,
        is_state_attr=_is_state_attr,
        has_value=_has_value,
        expand=_expand,
        integration_entities=_integration_entities,
        area_entities=_area_entities,
        device_entities=_device_entities,
        device_attr=_device_attr,
        config_entry_id=_config_entry_id,
        iif=_iif,
        timedelta=timedelta,
        as_timedelta=_as_timedelta,
    )
    env.filters.update(
        expand=_expand,
        area_entities=_area_entities,
        device_entities=_device_entities,
        config_entry_id=_config_entry_id,
        state_attr=_state_attr,
        is_state=_is_state,
        has_value=_has_value,
        iif=_iif,
        bool=_ha_bool,
        round=_ha_round,
        is_number=_is_number,
        as_timestamp=_as_timestamp,
        as_timedelta=_as_timedelta,
        from_json=json.loads,
        to_json=lambda value: json.dumps(value),
    )
    env.tests.update(
        match=_regex_match,
        search=_regex_search,
        is_state=_is_state,
        has_value=_has_value,
        is_number=_is_number,
        list=lambda value: isinstance(value, list),
        string=lambda value: isinstance(value, str),
    )
    return env


ENV = make_env()

# ---------------------------------------------------------------------------
# rendering like Home Assistant does
# ---------------------------------------------------------------------------


def native(text: str):
    """Home Assistant converts template results to native types with literal_eval."""
    stripped = text.strip()
    try:
        result = ast.literal_eval(stripped)
    except (ValueError, SyntaxError, MemoryError, TypeError):
        return stripped
    if isinstance(result, str):
        return stripped
    return result


def render(source: str, **variables):
    """Render one template string to its text output."""
    return ENV.from_string(source).render(**variables)


def render_complex(value, variables: dict):
    """Render a template, or a dict/list of templates, to native types."""
    if isinstance(value, str):
        if "{{" in value or "{%" in value:
            return native(render(value, **variables))
        return value
    if isinstance(value, dict):
        return {render_complex(k, variables): render_complex(v, variables) for k, v in value.items()}
    if isinstance(value, list):
        return [render_complex(v, variables) for v in value]
    return value


def render_variables(block: dict, values: dict) -> dict:
    """Render a variables block in order; later variables can use earlier ones."""
    values = dict(values)
    for name, source in block.items():
        values[name] = render_complex(source, values)
    return values


def base_variables(**extra) -> dict:
    """The variables every script run has."""
    return dict(this={"entity_id": "script.google_home_resume", "attributes": {"current": 1}}, context=Context(), **extra)


def find_step(sequence: list, alias: str) -> dict:
    """Find a step by its alias, also in nested if/then/else, choose and sequence blocks."""
    for step in walk_steps(sequence):
        if step.get("alias") == alias:
            return step
    raise KeyError(alias)


def walk_steps(sequence):
    """Yield every step of a sequence, including nested steps."""
    for step in sequence or []:
        if not isinstance(step, dict):
            continue
        yield step
        for key in ("then", "else", "sequence", "default"):
            if isinstance(step.get(key), list):
                yield from walk_steps(step[key])
        if isinstance(step.get("repeat"), dict):
            yield from walk_steps(step["repeat"].get("sequence"))
        if isinstance(step.get("choose"), list):
            for option in step["choose"]:
                yield from walk_steps(option.get("sequence"))
        if isinstance(step.get("parallel"), list):
            for branch in step["parallel"]:
                yield from walk_steps(branch.get("sequence") if isinstance(branch, dict) and "sequence" in branch else [branch])


def run_variables_until(script: str, stop_alias: str | None, values: dict, skip: tuple = ()) -> dict:
    """Render the top level `variables` steps of a script in order, until the step with stop_alias.

    Only variables steps are rendered, other actions are skipped (like in a trace
    where all conditions are false). Variables steps whose alias is in `skip` are
    not rendered.
    """
    values = dict(values)
    seq = SCRIPTS[script]["sequence"] if isinstance(script, str) else script
    for step in seq:
        if stop_alias is not None and step.get("alias") == stop_alias:
            break
        if "variables" in step and step.get("alias") not in skip:
            values = render_variables(step["variables"], values)
    return values
