"""Exercise the mobile transfer ABI through a native Windows build."""
import ctypes as c
from pathlib import Path
import struct


module = c.CDLL(str(Path(__file__).resolve().parent / "out/windows-x64/lights.dll"))
render = module.sui_mobile_frame
render.argtypes = [c.c_void_p] + [c.c_uint32] * 3 + [c.c_float] * 5
render.restype = c.c_uint32
guard = b"frame-end"
frame = c.create_string_buffer(2856 + len(guard))
frame[2856:] = guard
state = 0
assert render(None, 0, 1, 0, 0, 0, 320, 200, 2) == 0xFFFFFFFF


def step(kind, key=0, x=0, y=0, width=320, height=200):
    global state
    state = render(frame, state, kind, key, x, y, width, height, 2)
    assert frame[2856:] == guard
    assert state != 0xFFFFFFFF
    assert module.blood_last_trap_code() == 0
    bg, count, identity, role, flags = struct.unpack_from("<IIQII", frame)
    assert bg == 0x151928FF and count in (3, 4) and identity == 1 and role == 4
    assert count == (4 if flags & 1 else 3)
    assert struct.unpack_from("<ffff", frame, 24) == (width / 2 - 24, height / 2 + 4, 48, 26)
    assert frame[40:47] == b"Lights\0"
    assert struct.unpack_from("<I", frame, 232)[0] == 2
    text = b"Lights on\0" if flags & 4 else b"Lights off\0"
    assert frame[136:136 + len(text)] == text
    assert frame[268:268 + len(text)] == text
    return bool(flags & 4)


RESTORE = 0x10001
TOUCH_UP = 0x10004
# Inspect the BLOOD test fixture's state bits. Native hosts keep the state opaque.
PRESSED = 4
HOVER = 16
assert not step(1)
for width, height in [(320, 200), (800, 480)]:
    center = (width / 2, height / 2 + 17, width, height)
    assert not step(3, 1, *center)
    assert state & PRESSED
    assert not step(16, width=width, height=height)
    assert not state & (PRESSED | HOVER)
    assert not step(16, width=width, height=height)
    assert not step(TOUCH_UP, 1, *center)
    assert not state & HOVER
    assert not step(3, 1, *center)
    assert not step(5, 1, *center)
    assert state & HOVER
    assert step(TOUCH_UP, 1, *center)
    assert not state & (PRESSED | HOVER)
    assert step(TOUCH_UP, 1, *center)
    assert step(10, width=width, height=height)
    assert step(3, 1, *center)
    assert struct.unpack_from("<I", frame, 20)[0] & 1
    assert step(11, width=width, height=height)
    assert not state & (PRESSED | HOVER)
    assert not struct.unpack_from("<I", frame, 20)[0] & 1
    assert step(10, width=width, height=height)
    assert struct.unpack_from("<I", frame, 20)[0] & 1
    assert step(TOUCH_UP, 1, *center)
    assert step(3, 1, *center)
    assert step(RESTORE, width=width, height=height)
    assert state == 1
    assert step(10, width=width, height=height)
    assert not struct.unpack_from("<I", frame, 20)[0] & 1
    assert step(TOUCH_UP, 1, *center)
    assert not step(14, 1, width=width, height=height)
    assert not step(3, 1, *center)
    assert not step(RESTORE, width=width, height=height)
    assert state == 0
    assert not step(TOUCH_UP, 1, *center)
    assert not step(14, 0, width=width, height=height)
    assert not step(5, 0, *center)
    assert state & HOVER
    assert not step(17, width=width, height=height)
    assert not state & HOVER
assert not step(3, 1, 160, 118)
assert step(4, 1, 160, 118)
assert state & HOVER
assert step(3, 1, 160, 118)
assert step(16)
assert step(4, 1, 160, 118)
assert not step(14, 1)
assert not step(1, width=480, height=320)
for i in range(10000):
    assert step(14, 1) == (i % 2 == 0)
print("Native mobile bridge passed 10,000 activations and touch, cancellation, semantics and resize checks.")
