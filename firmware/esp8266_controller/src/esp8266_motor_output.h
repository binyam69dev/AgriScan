#ifndef AGRI_SCAN_ESP8266_MOTOR_OUTPUT_H
#define AGRI_SCAN_ESP8266_MOTOR_OUTPUT_H

#include <Arduino.h>

#include "motor.h"

/// Arduino-core adapter for the platform-independent motor policy.
class Esp8266MotorOutput : public MotorOutput {
public:
  void configureDigitalOutputLow(int gpio) override {
    // Preload the output latch low before switching the pin to OUTPUT.
    digitalWrite(static_cast<uint8_t>(gpio), LOW);
    pinMode(static_cast<uint8_t>(gpio), OUTPUT);
    digitalWrite(static_cast<uint8_t>(gpio), LOW);
  }

  void configurePwmOutputZero(int gpio) override {
    pinMode(static_cast<uint8_t>(gpio), OUTPUT);
    analogWrite(static_cast<uint8_t>(gpio), 0);
  }

  void writeDigital(int gpio, bool high) override {
    digitalWrite(static_cast<uint8_t>(gpio), high ? HIGH : LOW);
  }

  void writePwm(int gpio, uint8_t duty) override {
    if (gpio >= 0) analogWrite(static_cast<uint8_t>(gpio), duty);
  }

  unsigned long millisNow() const override { return millis(); }
};

#endif // AGRI_SCAN_ESP8266_MOTOR_OUTPUT_H