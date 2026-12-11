# pocket-pad

Makes the **AceGamer T50 wireless pocket controller** work as a gamepad on SteamOS
(tested on the Steam Frame), and on other Linux systems with systemd.

## The problem

Paired over Bluetooth, the T50 shows up as `Pocket Controller` (USB IDs `3537:1023`). It
connects, and its sticks and buttons do send input. But its HID descriptor also declares
around 160 keyboard keys. Because of that, udev tags it `ID_INPUT_KEYBOARD` instead of
`ID_INPUT_JOYSTICK`, and Steam and SDL never treat it as a controller. Games ignore it.
Moving the mode switch on top of the controller doesn't change this.

## The fix

`pocket-pad.py` is a small bridge that uses only the Python standard library and doesn't
need root. It:

1. grabs the controller's input device, so nothing else reads it as a keyboard;
2. creates a virtual Xbox 360 pad through `/dev/uinput`, with the same layout the kernel's
   `xpad` driver uses;
3. forwards the buttons, sticks, triggers and D-pad to it.

Steam then picks the controller up with its standard Xbox 360 mapping. The bridge waits for
the controller and reconnects by itself after it sleeps or disconnects.

## Install

On the SteamOS device (for example from Konsole, or over SSH):

```
git clone <this repo>
cd pocket-pad
./install.sh
```

Check that it's running: `journalctl --user -u pocket-pad -f` should log
`bridging /dev/input/eventN -> virtual X360 pad` once the controller is connected.

Uninstall: `./uninstall.sh`

### Requirements

- Python 3 and systemd user services (SteamOS has both).
- Your user can read `/dev/input/event*` (membership of the `input` group) and write
  `/dev/uinput`. SteamOS's default user can do both.

## Mapping

| T50 (as Linux reports it) | Virtual pad |
|---|---|
| BTN_A/B/X/Y, TL/TR, SELECT/START/MODE, THUMBL/THUMBR | same buttons |
| ABS_X / ABS_Y (left stick) | ABS_X / ABS_Y |
| ABS_Z / ABS_RZ (right stick) | ABS_RX / ABS_RY |
| ABS_BRAKE / ABS_GAS (triggers) | ABS_Z / ABS_RZ |
| HAT0 (D-pad) | HAT0 |

If your unit reports a different layout, edit `KEYMAP` / `ABSMAP` in `pocket-pad.py`.
`evtest` shows what your controller sends.

## Alternative: udev rule (needs root)

`udev-alternative/61-pocket-controller.rules` makes udev tag the controller as a joystick
directly, without a bridge. Steam then sees it as a generic gamepad rather than an Xbox
layout. Install it with:

```
sudo install -m 644 udev-alternative/61-pocket-controller.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=input --action=change
```

Use either the rule or the bridge, not both: with both, Steam would see two controllers.

## License

MIT
