#!/usr/bin/env python3
"""Bridge the AceGamer T50 "Pocket Controller" (BT 3537:1023) to a virtual Xbox 360
pad through /dev/uinput, standard library only, no root.

Why: the controller's HID descriptor also declares ~160 keyboard keys, so udev tags it
ID_INPUT_KEYBOARD instead of ID_INPUT_JOYSTICK, and Steam/SDL never sees a gamepad.
This grabs the real device and re-emits it with an xpad-identical layout, which udev
calls a joystick and SDL maps with its stock X360 entry.

Source layout (Android HID gamepad): buttons BTN_A..BTN_THUMBR, ABS_X/Y left stick,
ABS_Z/RZ right stick, ABS_BRAKE/GAS left/right trigger, HAT0 d-pad, all 0..255.
Uninstall: systemctl --user disable --now pocket-pad; rm -r ~/.local/share/pocket-pad
"""
import fcntl, os, struct, time

EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
EVENT = struct.Struct("llHHi")
def IOC(d, nr, size, t): return (d << 30) | (size << 16) | (ord(t) << 8) | nr
EVIOCGRAB = IOC(1, 0x90, 4, "E")
UI_DEV_CREATE, UI_DEV_DESTROY = IOC(0, 1, 0, "U"), IOC(0, 2, 0, "U")
UI_DEV_SETUP = IOC(1, 3, 92, "U")
UI_ABS_SETUP = IOC(1, 4, 28, "U")
UI_SET_EVBIT, UI_SET_KEYBIT, UI_SET_ABSBIT = IOC(1, 100, 4, "U"), IOC(1, 101, 4, "U"), IOC(1, 103, 4, "U")

A, B, X, Y, TL, TR, SELECT, START, MODE, THUMBL, THUMBR = 0x130, 0x131, 0x133, 0x134, 0x136, 0x137, 0x13a, 0x13b, 0x13c, 0x13d, 0x13e
OUT_KEYS = [A, B, X, Y, TL, TR, SELECT, START, MODE, THUMBL, THUMBR]
KEYMAP = {k: k for k in OUT_KEYS}  # digital BTN_TL2/TR2 dropped: the analog axes carry the triggers
AX, AY, AZ, ARX, ARY, ARZ, GAS, BRAKE, HX, HY = 0, 1, 2, 3, 4, 5, 9, 10, 0x10, 0x11
def STICK(v): return max(-32768, min(32767, (v - 128) * 257))
ABSMAP = {AX: (AX, STICK), AY: (AY, STICK), AZ: (ARX, STICK), ARZ: (ARY, STICK),
          BRAKE: (AZ, int), GAS: (ARZ, int), HX: (HX, int), HY: (HY, int)}
OUT_ABS = {AX: (-32768, 32767, 16, 128), AY: (-32768, 32767, 16, 128),
           ARX: (-32768, 32767, 16, 128), ARY: (-32768, 32767, 16, 128),
           AZ: (0, 255, 0, 0), ARZ: (0, 255, 0, 0), HX: (-1, 1, 0, 0), HY: (-1, 1, 0, 0)}
NAME = b"Pocket Controller (virtual X360 pad)"

def log(*a): print(*a, flush=True)

def find():
    for blk in open("/proc/bus/input/devices").read().split("\n\n"):
        if "Vendor=3537 Product=1023" in blk and 'N: Name="Pocket Controller"' in blk:
            for tok in blk.split():
                if tok.startswith("event"): return "/dev/input/" + tok
    return None

def make_pad():
    fd = os.open("/dev/uinput", os.O_WRONLY)
    fcntl.ioctl(fd, UI_SET_EVBIT, EV_KEY); fcntl.ioctl(fd, UI_SET_EVBIT, EV_ABS)
    for k in OUT_KEYS: fcntl.ioctl(fd, UI_SET_KEYBIT, k)
    for a, (lo, hi, fuzz, flat) in OUT_ABS.items():
        fcntl.ioctl(fd, UI_SET_ABSBIT, a)
        fcntl.ioctl(fd, UI_ABS_SETUP, struct.pack("H2xiiiiii", a, 0, lo, hi, fuzz, flat, 0))
    # Same bus/vendor/product/version the kernel xpad driver reports for a wired X360 pad.
    fcntl.ioctl(fd, UI_DEV_SETUP, struct.pack("HHHH80sI", 0x03, 0x045e, 0x028e, 0x0114, NAME, 0))
    fcntl.ioctl(fd, UI_DEV_CREATE)
    return fd

def run(path):
    src = os.open(path, os.O_RDONLY)
    fcntl.ioctl(src, EVIOCGRAB, 1)
    pad = make_pad()
    log(f"bridging {path} -> virtual X360 pad")
    out = []
    try:
        while True:
            data = os.read(src, EVENT.size * 64)
            if not data: break
            for i in range(0, len(data) - EVENT.size + 1, EVENT.size):
                _, _, t, c, v = EVENT.unpack_from(data, i)
                if t == EV_KEY and c in KEYMAP: out.append((EV_KEY, KEYMAP[c], v))
                elif t == EV_ABS and c in ABSMAP:
                    oc, f = ABSMAP[c]; out.append((EV_ABS, oc, f(v)))
                elif t == EV_SYN and out:
                    now = time.time(); sec, usec = int(now), int(now % 1 * 1e6)
                    os.write(pad, b"".join(EVENT.pack(sec, usec, *e) for e in out) + EVENT.pack(sec, usec, 0, 0, 0))
                    out = []
    except OSError as e:
        log(f"controller gone ({e})")
    finally:
        try: fcntl.ioctl(pad, UI_DEV_DESTROY)
        except OSError: pass
        os.close(pad)
        try: os.close(src)
        except OSError: pass

def main():
    log("pocket-pad waiting for the controller")
    while True:
        p = find()
        if p:
            try: run(p)
            except OSError as e: log(f"error on {p}: {e}")
        time.sleep(2)

if __name__ == "__main__":
    main()
