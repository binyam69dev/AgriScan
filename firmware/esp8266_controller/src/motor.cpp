#include "motor.h"

MotorController::MotorController(MotorOutput& output, const MotorPins& pins)
    : _output(output), _pins(pins) {}

bool isEsp8266MotorOutputGpio(int gpio) {
  // GPIO0/2/15 are boot straps; GPIO1/3 are UART; GPIO6-11 are flash pins.
  // GPIO16 is digital-output capable but has no analogWrite PWM support.
  switch (gpio) {
    case 4:
    case 5:
    case 12:
    case 13:
    case 14:
    case 16:
      return true;
    default:
      return false;
  }
}

bool isEsp8266MotorPwmGpio(int gpio) {
  switch (gpio) {
    case 4:
    case 5:
    case 12:
    case 13:
    case 14:
      return true;
    default:
      return false;
  }
}

MotorInitResult MotorController::validateConfiguration() const {
  const int directions[] = {
      _pins.leftForward, _pins.leftBackward,
      _pins.rightForward, _pins.rightBackward,
  };
  for (int gpio : directions) {
    if (gpio < 0) return MotorInitResult::unassigned_pin;
    if (!isEsp8266MotorOutputGpio(gpio)) {
      return MotorInitResult::unsafe_or_unavailable_pin;
    }
  }

  const int pwmPins[] = {_pins.leftPwm, _pins.rightPwm};
  for (int gpio : pwmPins) {
    if (gpio == -1) continue;
    if (gpio < 0 || !isEsp8266MotorPwmGpio(gpio)) {
      return MotorInitResult::unsafe_or_unavailable_pin;
    }
  }

  const int configured[] = {
      _pins.leftForward, _pins.leftBackward, _pins.leftPwm,
      _pins.rightForward, _pins.rightBackward, _pins.rightPwm,
  };
  for (unsigned int i = 0; i < sizeof(configured) / sizeof(configured[0]); ++i) {
    if (configured[i] == -1) continue;
    for (unsigned int j = i + 1; j < sizeof(configured) / sizeof(configured[0]); ++j) {
      if (configured[i] == configured[j]) return MotorInitResult::duplicate_pin;
    }
  }
  return MotorInitResult::ok;
}

void MotorController::configureSafeOutputs() {
  // The Arduino adapter preloads LOW before changing each direction pin to
  // OUTPUT. External driver-enable biasing is still required during reset,
  // before firmware can configure GPIOs.
  _output.configureDigitalOutputLow(_pins.leftForward);
  _output.configureDigitalOutputLow(_pins.leftBackward);
  _output.configureDigitalOutputLow(_pins.rightForward);
  _output.configureDigitalOutputLow(_pins.rightBackward);
  if (_pins.leftPwm >= 0) _output.configurePwmOutputZero(_pins.leftPwm);
  if (_pins.rightPwm >= 0) _output.configurePwmOutputZero(_pins.rightPwm);
  _left = MotorState{};
  _right = MotorState{};
  _direction = MotorDirection::stop;
}

MotorInitResult MotorController::begin() {
  _initialized = false;
  _configurationValid = false;
  const MotorInitResult result = validateConfiguration();
  if (result != MotorInitResult::ok) return result;

  _configurationValid = true;
  configureSafeOutputs();
  _initialized = true;
  return MotorInitResult::ok;
}

void MotorController::setMotor(
    MotorState& state,
    int forwardPin,
    int backwardPin,
    int pwmPin,
    bool forward,
    bool active,
    uint8_t duty) {
  // Break-before-make: disable PWM, clear both direction inputs, apply the
  // new direction, then re-enable PWM. Any additional dead time is driver-
  // specific and must be set only after the actual driver's datasheet is known.
  if (pwmPin >= 0) _output.writePwm(pwmPin, 0);
  _output.writeDigital(forwardPin, false);
  _output.writeDigital(backwardPin, false);

  if (active) {
    _output.writeDigital(forward ? forwardPin : backwardPin, true);
    if (pwmPin >= 0) _output.writePwm(pwmPin, duty);
  }

  state.active = active;
  state.forward = forward;
  state.duty = active ? duty : 0;
  state.lastUpdate = _output.millisNow();
}

bool MotorController::applyMovement(MotorDirection direction) {
  if (!_initialized || !_configurationValid) return false;

  bool leftForward = true;
  bool rightForward = true;
  switch (direction) {
    case MotorDirection::forward:
      break;
    case MotorDirection::backward:
      leftForward = false;
      rightForward = false;
      break;
    case MotorDirection::left:
      leftForward = false;
      break;
    case MotorDirection::right:
      rightForward = false;
      break;
    case MotorDirection::stop:
      return stopAll() == MotorStopResult::output_low_write_attempted;
  }

  // Break-before-make across both wheels: disable both PWM channels, clear
  // every direction input, set both new directions, and only then enable PWM.
  if (_pins.leftPwm >= 0) _output.writePwm(_pins.leftPwm, 0);
  if (_pins.rightPwm >= 0) _output.writePwm(_pins.rightPwm, 0);
  _output.writeDigital(_pins.leftForward, false);
  _output.writeDigital(_pins.leftBackward, false);
  _output.writeDigital(_pins.rightForward, false);
  _output.writeDigital(_pins.rightBackward, false);

  _output.writeDigital(leftForward ? _pins.leftForward : _pins.leftBackward, true);
  _output.writeDigital(rightForward ? _pins.rightForward : _pins.rightBackward, true);
  if (_pins.leftPwm >= 0) _output.writePwm(_pins.leftPwm, 255);
  if (_pins.rightPwm >= 0) _output.writePwm(_pins.rightPwm, 255);

  _left.active = true;
  _left.forward = leftForward;
  _left.duty = 255;
  _left.lastUpdate = _output.millisNow();
  _right.active = true;
  _right.forward = rightForward;
  _right.duty = 255;
  _right.lastUpdate = _output.millisNow();
  _direction = direction;
  return true;
}

MotorStopResult MotorController::stopAll() {
  // Never claim that output deactivation was attempted against invalid pins,
  // or before begin() configured the outputs as GPIO/PWM outputs.
  if (validateConfiguration() != MotorInitResult::ok) {
    return MotorStopResult::invalid_configuration;
  }
  if (!_configurationValid || !_initialized) {
    return MotorStopResult::outputs_not_initialized;
  }

  setMotor(_left, _pins.leftForward, _pins.leftBackward,
           _pins.leftPwm, false, false, 0);
  setMotor(_right, _pins.rightForward, _pins.rightBackward,
           _pins.rightPwm, false, false, 0);
  _direction = MotorDirection::stop;
  return MotorStopResult::output_low_write_attempted;
}
