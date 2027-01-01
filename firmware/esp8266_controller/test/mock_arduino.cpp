#include "mock_arduino.h"

namespace esp8266_test {

unsigned long clockMillis = 0;

void MockMotorOutput::configureDigitalOutputLow(int gpio) {
  events.push_back({OutputEvent::Type::configureDigitalLow, gpio, 0});
}

void MockMotorOutput::configurePwmOutputZero(int gpio) {
  events.push_back({OutputEvent::Type::configurePwmZero, gpio, 0});
}

void MockMotorOutput::writeDigital(int gpio, bool high) {
  events.push_back({OutputEvent::Type::digital, gpio, high ? 1 : 0});
}

void MockMotorOutput::writePwm(int gpio, uint8_t duty) {
  events.push_back({OutputEvent::Type::pwm, gpio, duty});
}

unsigned long MockMotorOutput::millisNow() const { return clockMillis; }

bool MockMotorOutput::pinHigh(int gpio) const {
  bool high = false;
  for (const auto& event : events) {
    if (event.type == OutputEvent::Type::digital && event.pin == gpio) {
      high = event.value != 0;
    }
  }
  return high;
}

int MockMotorOutput::pwmValue(int gpio) const {
  int value = 0;
  for (const auto& event : events) {
    if (event.type == OutputEvent::Type::pwm && event.pin == gpio) {
      value = event.value;
    }
  }
  return value;
}

} // namespace esp8266_test