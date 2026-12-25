import pytest

from custom_components.jbl_horizon.controls import read_lamp, write_lamp


def test_lamp():
    data = bytes.fromhex("71010072012873013c")
    assert read_lamp(data) == dict(lamp=False, lamp_level=40, lamp_temperature=60)
    assert write_lamp("lamp", True, data).hex() == "aa8003710101"
    assert write_lamp("lamp_level", 9, data).hex() == "aa8003720109"
    assert write_lamp("lamp_temperature", 100, data).hex() == "aa8003730164"
    with pytest.raises(ValueError):
        read_lamp(data[:-1])
    with pytest.raises(ValueError):
        write_lamp("lamp_level", 101, data)
