"""Exercise the mobile transfer ABI through a native Windows build."""
import ctypes as c
from pathlib import Path
import struct


module = c.CDLL(str(Path(__file__).resolve().parent / "out/windows-x64/lights.dll"))
render = module.sui_mobile_frame
render.argtypes = [c.c_void_p] + [c.c_uint32] * 3 + [c.c_float] * 5
render.restype = c.c_uint32
frame = c.create_string_buffer(2856)
state = 0


def step(kind, key=0, x=0, y=0, width=320, height=200):
    global state
    state = render(frame, state, kind, key, x, y, width, height, 2)
    assert state != 0xFFFFFFFF
    assert module.blood_last_trap_code() == 0
    bg, count, identity, role, flags = struct.unpack_from("<IIQII", frame)
    assert bg == 0x151928FF and count in (3, 4) and identity == 1 and role == 4
    assert struct.unpack_from("<ffff", frame, 24) == (width / 2 - 24, height / 2 + 4, 48, 26)
    assert frame[40:47] == b"Lights\0"
    assert struct.unpack_from("<I", frame, 232)[0] == 2
    text = b"Lights on\0" if flags & 4 else b"Lights off\0"
    assert frame[136:136 + len(text)] == text
    assert frame[268:268 + len(text)] == text
    return bool(flags & 4)


assert not step(1)
assert not step(3, 1, 160, 118)
assert step(4, 1, 160, 118)
assert step(3, 1, 160, 118)
assert step(16)
assert step(4, 1, 160, 118)
assert not step(14, 1)
assert not step(1, width=480, height=320)
for i in range(10000):
    assert step(14, 1) == (i % 2 == 0)
print("Native mobile bridge passed 10,000 activations and touch, cancellation, semantics and resize checks.")
