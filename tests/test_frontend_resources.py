# Copyright (C) 2026 Alexandre-Codes
# SPDX-License-Identifier: GPL-3.0-or-later
# See <https://www.gnu.org/licenses/gpl-3.0.html>
"""Tests for the registration of the JS files as Lovelace resources."""

from __future__ import annotations

from types import SimpleNamespace

from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.components.lovelace.resources import (
    ResourceStorageCollection,
    ResourceYAMLCollection,
)

from custom_components.irrisynk import (
    _DIALOG_JS_URL,
    _JS_URL,
    _async_ensure_lovelace_resource,
)

STORAGE_KEY = "lovelace_resources"
OTHER = {"id": "other", "type": "module", "url": "/hacsfiles/other.js"}


def _seed(hass_storage, items: list[dict]) -> None:
    hass_storage[STORAGE_KEY] = {
        "version": 1,
        "minor_version": 1,
        "key": STORAGE_KEY,
        "data": {"items": items},
    }


async def _boot(hass) -> ResourceStorageCollection:
    """Simulate a HA start: fresh, not-yet-loaded collection, then registration."""
    collection = ResourceStorageCollection(hass, None)
    assert not collection.loaded
    hass.data[LOVELACE_DATA] = SimpleNamespace(resources=collection)
    await _async_ensure_lovelace_resource(hass, _JS_URL)
    await _async_ensure_lovelace_resource(hass, _DIALOG_JS_URL)
    await collection.store.async_save(collection._data_to_save())
    return collection


async def test_unloaded_collection_does_not_recreate_entry(hass, hass_storage):
    items = [
        {"id": "a", "type": "js", "url": _JS_URL},
        {"id": "b", "type": "js", "url": _DIALOG_JS_URL},
    ]
    _seed(hass_storage, items)
    for _ in range(2):
        collection = await _boot(hass)
        assert collection.async_items() == items
    assert hass_storage[STORAGE_KEY]["data"]["items"] == items


async def test_duplicates_and_module_entries_are_removed(hass, hass_storage):
    _seed(
        hass_storage,
        [{"id": "old", "type": "module", "url": _JS_URL}]
        + [{"id": f"d{i}", "type": "js", "url": _JS_URL} for i in range(5)]
        + [{"id": "b", "type": "js", "url": _DIALOG_JS_URL}],
    )
    collection = await _boot(hass)
    assert list(collection.data) == ["d0", "b"]


async def test_other_resources_are_preserved(hass, hass_storage):
    _seed(hass_storage, [OTHER])
    await _boot(hass)
    saved = hass_storage[STORAGE_KEY]["data"]["items"]
    assert OTHER in saved
    assert sorted(i["url"] for i in saved) == sorted(
        [OTHER["url"], _JS_URL, _DIALOG_JS_URL]
    )


async def test_yaml_mode_is_left_untouched(hass, hass_storage, caplog):
    collection = ResourceYAMLCollection([OTHER])
    hass.data[LOVELACE_DATA] = SimpleNamespace(resources=collection)
    await _async_ensure_lovelace_resource(hass, _JS_URL)
    assert collection.data == [OTHER]
    assert STORAGE_KEY not in hass_storage
    assert "resource collection update failed" not in caplog.text
