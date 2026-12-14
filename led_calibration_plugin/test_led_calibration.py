# -*- coding: utf-8 -*-
from __future__ import annotations

import pytest
from pioreactor.calibrations import utils
from pioreactor.exc import CalibrationError
from pioreactor.structs import PolyFitCoefficients
from pioreactor.utils import local_intermittent_storage
from pioreactor.utils import local_persistent_storage
from pioreactor.whoami import get_unit_name

from .calibrated_light_dark_cycle import CalibratedLightDarkCycle
from .led_calibration import LEDCalibrationProtocol
from .led_calibration import to_struct


def test_calibration_fit(monkeypatch: pytest.MonkeyPatch) -> None:
    answers = iter(["linear", 1, 21, 41, 61, 81, 101, "y"])
    monkeypatch.setattr("click.confirm", lambda *args, **kwargs: True)
    monkeypatch.setattr(utils, "plot_data", lambda *args, **kwargs: None)
    monkeypatch.setattr("click.prompt", lambda *args, **kwargs: next(answers))
    fitted = LEDCalibrationProtocol().run("led_C", max_intensity=50)
    assert fitted.y_to_x(31) == pytest.approx(15)


def test_led_fails_if_calibration_not_present() -> None:
    experiment = "test_led_fails_if_calibration_not_present"
    unit = get_unit_name()

    with local_persistent_storage("active_calibrations") as cache:
        if "led_C" in cache:
            cache.pop("led_C")
        if "led_D" in cache:
            cache.pop("led_D")

    with pytest.raises(CalibrationError):

        with CalibratedLightDarkCycle(
            duration=1,
            light_intensity=-1,
            light_duration_minutes=16,
            dark_duration_minutes=8,
            unit=unit,
            experiment=experiment,
        ):

            pass


def test_set_intensity_au_above_max() -> None:
    experiment = "test_set_intensity_au_above_max"
    unit = get_unit_name()

    cal = to_struct([0, 100], [0, 100], experiment, unit)
    cal.curve_data_ = PolyFitCoefficients(coefficients=[1, 0])
    cal.set_as_active_calibration_for_device("led_C")
    cal.set_as_active_calibration_for_device("led_D")

    with CalibratedLightDarkCycle(
        duration=1,
        light_intensity=1500,
        light_duration_minutes=16,
        dark_duration_minutes=8,
        unit=unit,
        experiment=experiment,
    ) as lc:
        lc.trigger_leds(0)
        assert lc.light_intensity == 1500  # test returns light_intensity (au)

        lc.set_light_intensity(2000)

        assert lc.light_intensity == 2000
        with local_intermittent_storage("leds") as cache:
            assert cache.getfloat("C") == cache.getfloat("D") == 100.0


def test_set_intensity_au_negative() -> None:
    experiment = "test_set_intensity_au_negative"
    unit = get_unit_name()

    cal = to_struct([0, 100], [0, 100], experiment, unit)
    cal.curve_data_ = PolyFitCoefficients(coefficients=[1, 0])
    cal.set_as_active_calibration_for_device("led_C")
    cal.set_as_active_calibration_for_device("led_D")

    with CalibratedLightDarkCycle(
        duration=1,
        light_intensity=-1,
        light_duration_minutes=16,
        dark_duration_minutes=8,
        unit=unit,
        experiment=experiment,
    ) as lc:

        assert lc.light_intensity == -1
        lc.trigger_leds(0)

        with local_intermittent_storage("leds") as led_cache:
            assert led_cache.getfloat("C") == 0.0
            assert led_cache.getfloat("D") == 0.0
