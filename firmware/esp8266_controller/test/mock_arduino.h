#ifndef AGRI_SCAN_ESP8266_MOCK_ARDUINO_H
#define AGRI_SCAN_ESP8266_MOCK_ARDUINO_H

#include <stdint.h>
#include <vector>

#include "../src/motor.h"

namespace esp8266_test {

extern unsigned long clockMillis;

struct OutputEvent {
  enum class Type { configureDigitalLow, configurePwmZero, digital, pwm };
  Type type;
  int pin;
  int value;
};

class MockMotorOutput : public MotorOutput {
public:
  std::vector<OutputEvent> events;

  void configureDigitalOutputLow(int gpio) override;
  void configurePwmOutputZero(int gpio) override;
  void writeDigital(int gpio, bool high) override;
  void writePwm(int gpio, uint8_t duty) override;
  unsigned long millisNow() const override;

  void clear() { events.clear(); }
  bool pinHigh(int gpio) const;
  int pwmValue(int gpio) const;
};

} // namespace esp8266_test

#endif // AGRI_SCAN_ESP8266_MOCK_ARDUINO_H