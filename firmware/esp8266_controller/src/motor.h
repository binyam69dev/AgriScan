#ifndef AGRI_SCAN_ESP8266_MOTOR_H
#define AGRI_SCAN_ESP8266_MOTOR_H

#include <stdint.h>

/// Logical motor direction. This policy is independent of board pin mapping.
enum class MotorDirection {
  forward,
  backward,
  left,
  right,
  stop,
};

enum class MotorInitResult {
  ok,
  unassigned_pin,
  unsafe_or_unavailable_pin,
  duplicate_pin,
};

enum class MotorStopResult {
  output_low_write_attempted,
  invalid_configuration,
  outputs_not_initialized,
};

/// Logical H-bridge connections. PWM pins may be -1 only when the selected
/// motor-driver wiring provides a separately safe, fixed enable arrangement.
struct MotorPins {
  int leftForward;
  int leftBackward;
  int leftPwm;
  int rightForward;
  int rightBackward;
  int rightPwm;
};

struct MotorState {
  bool active = false;
  bool forward = true;
  uint8_t duty = 0; // Normalized software duty 0..255.
  unsigned long lastUpdate = 0;
};

/// Hardware output seam used by host tests and the ESP8266 Arduino adapter.
class MotorOutput {
public:
  virtual ~MotorOutput() = default;
  virtual void configureDigitalOutputLow(int gpio) = 0;
  virtual void configurePwmOutputZero(int gpio) = 0;
  virtual void writeDigital(int gpio, bool high) = 0;
  virtual void writePwm(int gpio, uint8_t duty) = 0;
  virtual unsigned long millisNow() const = 0;
};

/// ESP8266 GPIO capability check using chip GPIO numbers (not D-labels).
/// Conservative allow-list excludes boot straps, UART, flash-connected pins,
/// and other GPIOs not approved as general motor outputs in this port.
bool isEsp8266MotorOutputGpio(int gpio);
bool isEsp8266MotorPwmGpio(int gpio);

class MotorController {
public:
  MotorController(MotorOutput& output, const MotorPins& pins);

  /// Validate mapping and initialize outputs disabled. The default unassigned
  /// mapping intentionally fails and cannot enable motors.
  MotorInitResult begin();

  bool isInitialized() const { return _initialized; }
  bool configurationValid() const { return _configurationValid; }

  /// Apply a direction only after successful initialization.
  bool applyMovement(MotorDirection direction);

  /// Highest-priority software stop. A successful result means the controller
  /// issued low/zero writes to initialized outputs; it does not confirm
  /// electrical or physical motor state.
  MotorStopResult stopAll();

  const MotorState& leftMotor() const { return _left; }
  const MotorState& rightMotor() const { return _right; }
  MotorDirection currentDirection() const { return _direction; }

private:
  MotorOutput& _output;
  MotorPins _pins;
  MotorState _left;
  MotorState _right;
  MotorDirection _direction = MotorDirection::stop;
  bool _configurationValid = false;
  bool _initialized = false;

  MotorInitResult validateConfiguration() const;
  void configureSafeOutputs();
  void setMotor(MotorState& state, int forwardPin, int backwardPin,
                int pwmPin, bool forward, bool active, uint8_t duty);
};

#endif // AGRI_SCAN_ESP8266_MOTOR_H