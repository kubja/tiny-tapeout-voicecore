"""Packet format 4. data is the exact 16 bytes received over SPI mode 0."""
import struct
from typing import NamedTuple

class Frame(NamedTuple):
    frame_id: int
    status: int
    sample_count: int
    peak_raw: int
    clipping_count: int
    zero_crossings: int
    low_magnitude: int
    high_magnitude: int

def decode(data):
    frame = Frame(*struct.unpack('<8H', data))
    if frame.status >> 12 != 4 or frame.sample_count != 320:
        raise ValueError('Unsupported Monitor frame')
    return frame

def read_frame(spi, chip_select, frame_ready, delay_us):
    """Mode-0 dedicated SPI at <=1 MHz. GPIO callables use active pin levels."""
    if not frame_ready():
        return None
    chip_select(0)
    try:
        delay_us(1)
        data = spi.read(16, 0)
    finally:
        chip_select(1)
        delay_us(1)
    return decode(data)
