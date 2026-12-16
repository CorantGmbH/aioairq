"""Regression tests for the normalized SPS30 particle count conversion."""

from unittest.mock import AsyncMock

import pytest

from aioairq import AirQ


@pytest.mark.asyncio
@pytest.mark.parametrize("return_average", [False, True])
async def test_sps30_normalized_vs_original_counts(monkeypatch, return_average):
    payload = {
        "Status": "OK",
        "cnt0_5_SPS30": 12,
        "cnt1_SPS30": 15,
        "cnt2_5_SPS30": 19,
        "cnt4_SPS30": 20,
        "cnt10_SPS30": 21,
        "pm2_5_SPS30": 3.2,
        "TypPS_SPS30": 0.8,
    }
    airq = AirQ("192.0.2.1", "test", None)
    fetch = AsyncMock(return_value=payload)
    monkeypatch.setattr(airq, "get", fetch)
    actual = await airq.get_latest_data(return_average=return_average)
    fetch.assert_awaited_once_with("average" if return_average else "data")
    assert actual == {
        "Status": "OK",
        "cnt0_3": 2100,
        "cnt0_5": 900,
        "cnt1": 600,
        "cnt2_5": 200,
        "pm2_5": 3.2,
        "TypPS": 0.8,
    }
    assert await airq.get_latest_data(return_original_keys=True) == payload


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (
            {"cnt0_5": 1200, "cnt5": 20, "cnt10": 1},
            {"cnt0_5": 1200, "cnt5": 20, "cnt10": 1},
        ),
        ({"cnt0_5_SPS30": 12}, {}),
        ({"cnt10_SPS30": 0, "cnt0_5_SPS30": 0}, {"cnt0_3": 0, "cnt0_5": 0}),
        ({"cnt10_SPS30": 12, "cnt0_5_SPS30": 14}, {"cnt0_3": 1200, "cnt0_5": 0}),
        (
            {"cnt10_SPS30": 12, "cnt0_5_SPS30": 8, "cnt0_5": 1500},
            {"cnt0_3": 1200, "cnt0_5": 1500},
        ),
        (
            {"cnt10_SPS30": [21, 2], "cnt0_5_SPS30": [12, 1]},
            {"cnt0_3": [2100, 200], "cnt0_5": 900},
        ),
        ({"cnt10_SPS30": float("nan")}, {}),
    ],
)
async def test_sps30_missing_invalid_and_legacy_counts(monkeypatch, payload, expected):
    airq = AirQ("192.0.2.1", "test", None)
    monkeypatch.setattr(airq, "get", AsyncMock(return_value=payload))
    assert await airq.get_latest_data(return_uncertainties=True) == expected


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("payload", "clipped", "unclipped"),
    [
        (
            {"cnt10_SPS30": 12.25, "cnt2_5_SPS30": 12.5},
            {"cnt0_3": 1225, "cnt2_5": 0},
            {"cnt0_3": 1225, "cnt2_5": -25},
        ),
        (
            {"cnt10_SPS30": [-0.25, 0.5], "cnt1_SPS30": 0.25},
            {"cnt0_3": [0, 50], "cnt1": 0},
            {"cnt0_3": [-25, 50], "cnt1": -50},
        ),
        (
            {"cnt10_SPS30": 0.25, "cnt0_5_SPS30": -0.25},
            {"cnt0_3": 25, "cnt0_5": 25},
            {"cnt0_3": 25, "cnt0_5": 50},
        ),
    ],
)
async def test_sps30_negative_clipping(monkeypatch, payload, clipped, unclipped):
    airq = AirQ("192.0.2.1", "test", None)
    monkeypatch.setattr(airq, "get", AsyncMock(return_value=payload))

    assert await airq.get_latest_data(return_uncertainties=True) == clipped
    assert await airq.get_latest_data(
        clip_negative_values=False, return_uncertainties=True
    ) == unclipped
    assert await airq.get_latest_data(
        clip_negative_values=False, return_uncertainties=True, return_original_keys=True
    ) == payload
