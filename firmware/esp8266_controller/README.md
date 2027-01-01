# AgriScan Phase 4 — ESP-12E / ESP8266 Movement Controller Port

## Scope and status

This is a separate ESP8266-targeted port of the Phase 4 movement controller.
The existing `firmware/esp32_controller/` project is retained unchanged.

- ESP-12E / ESP8266: primary movement and motor-safety authority.
- ESP32-CAM: separate camera/inspection controller; not implemented here.
- Flask, Flutter, servo, relay, pump, and camera software: unchanged/out of scope.

The generic PlatformIO board target is `esp12e`. The exact development-board
breakout is not confirmed. Motor pin macros default to unassigned (`-1`), so
this firmware deliberately cannot initialize or actuate motors until a
board- and driver-specific mapping has been reviewed and explicitly supplied.
No physical GPIO mapping is approved by this project.

## PlatformIO target

`platformio.ini` defines:

- Environment: `esp12e`
- Platform: `espressif8266`
- Framework: Arduino
- ArduinoJson 6.x

The target selects a generic ESP-12E module profile; it does not confirm the
actual carrier board, flash configuration, exposed headers, or physical pin
connections. The required ESP8266 platform/toolchain must be installed before
this firmware can be compiled.

## Phase 4 API compatibility

The port retains the existing movement routes:

| Method | Route | Normal success |
|---|---|---|
| POST | `/api/v1/robot/movement/forward` | 200 with `accepted`, `command`, `state`, `timestamp` |
| POST | `/api/v1/robot/movement/backward` | 200 with `accepted`, `command`, `state`, `timestamp` |
| POST | `/api/v1/robot/movement/left` | 200 with `accepted`, `command`, `state`, `timestamp` |
| POST | `/api/v1/robot/movement/right` | 200 with `accepted`, `command`, `state`, `timestamp` |
| POST | `/api/v1/robot/movement/stop` | 200 if a valid mapping permits outputs to be driven low |

Normal movement requires connected Wi-Fi, initialized motor configuration, and
lifecycle state `idle`. Rejection preserves HTTP 409 and the existing
`accepted: false`, `state`, and `message` fields. Stop bypasses normal movement
authorization. If no safe pin configuration exists, the stop route responds
with an unsuccessful stop attempt rather than asserting that unknown pins
were deactivated.

Status and autonomous start/stop routes retain the Phase 4 paths and response
fields. This port does not add camera or inspection routes.

## Motor abstraction

`src/motor.h` / `src/motor.cpp` keep direction policy separate from physical
GPIO assignment via `MotorPins` and a `MotorOutput` interface. The policy
supports:

- Forward and backward on both wheels.
- Left/right differential steering.
- Stop.
- Initialization/configuration validation before motor activation.
- Rejection of movement until initialization succeeds.
- Break-before-make transitions: both PWM outputs disabled, direction inputs
  cleared, both new wheel directions set, then PWM re-enabled.
- Stop independent of normal lifecycle/Wi-Fi movement authorization, when a
  valid mapping is available to drive low.

PWM duty remains normalized to 0–255; the ESP8266 Arduino adapter configures
`analogWriteRange(255)`. GPIO16 is accepted for digital direction use only,
not PWM. No dead-time value is assumed: any additional driver-specific delay
must be set after the actual driver's datasheet is checked.

## GPIO validation and unapproved mapping

Logical pin macros are defined in `src/motor_config.h`:

- `AGRI_LEFT_FORWARD_GPIO`
- `AGRI_LEFT_BACKWARD_GPIO`
- `AGRI_LEFT_PWM_GPIO`
- `AGRI_RIGHT_FORWARD_GPIO`
- `AGRI_RIGHT_BACKWARD_GPIO`
- `AGRI_RIGHT_PWM_GPIO`

They all default to `-1`. The conservative chip-GPIO allow-list for digital
outputs is GPIO4, GPIO5, GPIO12, GPIO13, GPIO14, and GPIO16. PWM is allowed
only on GPIO4, GPIO5, GPIO12, GPIO13, and GPIO14. The validator rejects
unassigned required direction pins, unsupported pins, PWM on GPIO16, and any
duplicate configured GPIO.

This allow-list is not a board pinout approval. Confirm the actual ESP-12E
breakout and driver wiring before assigning values. GPIO0, GPIO2, and GPIO15
are excluded because of boot-strapping requirements; GPIO1/GPIO3 are reserved
for UART/flashing/debug; GPIO6–GPIO11 are excluded as flash-connected pins.
Board-level LEDs or other onboard circuitry may impose further restrictions.

## Safety requirements and limits

- Never connect motors directly to ESP8266 GPIO.
- A suitable dual-channel motor driver is required and must be rated for the
  actual motor voltage and continuous/stall current. Its model and ratings
  are currently unverified.
- The software initializes configured outputs low, but cannot control GPIO
  state before firmware starts. The actual driver must have a hardware-safe
  disabled state during reset/boot, such as appropriate external enable bias
  or a separate hardware disable circuit.
- On Wi-Fi loss, the firmware attempts to stop configured outputs and latches
  lifecycle error; movement does not automatically resume on reconnection.
- A software stop is not a physical emergency stop. A suitable physical
  power-disable method remains necessary for real motor testing.
- No servo, relay, or pump output is implemented in this port. Relay/pump
  switching requires separate authorization and a distinct safety review.
- Wi-Fi credentials default to empty build macros. Do not commit credentials.
- HTTP remains unauthenticated/plaintext like the existing prototype; restrict
  it to a trusted local network.

## Host tests

Host tests use `MotorOutput` mocks, so their evidence covers logic only, not
GPIO electrical behavior, the selected driver, ESP8266 board compilation, or
physical movement.

From this directory, with Zig's C++ frontend installed in the isolated tools
environment:

```powershell
$zig = 'C:\Users\BinDG\AppData\Local\AgriScanTools\platformio-venv\Lib\site-packages\ziglang\zig.exe'
$out = 'C:\Users\BinDG\AppData\Local\Temp\opencode\AgriScanPhase4ESP8266Tests'
& $zig c++ -std=c++17 -Itest -Isrc test/mock_arduino.cpp test/motor_test.cpp src/motor.cpp -o "$out\motor_test.exe"
& "$out\motor_test.exe"
& $zig c++ -std=c++17 -Itest -Isrc test/mock_arduino.cpp test/lifecycle_test.cpp src/lifecycle.cpp src/motor.cpp -o "$out\lifecycle_test.exe"
& "$out\lifecycle_test.exe"
```

Latest host results: **motor tests 11 passed, 0 failed; lifecycle/authorization
tests 10 passed, 0 failed.** They were compiled and executed on the host with
mocks. These results do not mean ESP8266 firmware compilation succeeded.

## Firmware compilation and physical validation

Expected firmware build command, after the ESP8266 PlatformIO platform and
compiler are available in an approved isolated PlatformIO Core:

```powershell
pio run -e esp12e
```

The `espressif8266` platform and `xtensa-lx106-elf` compiler were not present
in the inspected PlatformIO package locations. No download was started for
this port.

**Firmware compilation: NOT VERIFIED.**

**Physical hardware validation: NOT VERIFIED — the ESP-12E board, motor
 driver, wiring, power system, and real motor operation have not been tested.**
