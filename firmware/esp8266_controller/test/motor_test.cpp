#include "mock_arduino.h"

#include <iostream>
#include "../src/movement_authorization.h"

using esp8266_test::MockMotorOutput;
using esp8266_test::OutputEvent;

namespace {
int passed = 0;
int failed = 0;

#define CHECK(condition, message) do { \
  if (!(condition)) { std::cerr << "FAIL: " << message << " (line " << __LINE__ << ")\n"; ++failed; return; } \
} while (0)

// Test-only logical GPIO set drawn from the conservative ESP8266 capability
// allow-lists. This is not an approved physical wiring map.
MotorPins validLogicalPins() { return {16, 12, 4, 13, 14, 5}; }

void testValidConfigurationStartsDisabled() {
  MockMotorOutput output;
  MotorController motor(output, validLogicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "valid logical configuration accepted");
  CHECK(motor.isInitialized(), "motor initialized");
  CHECK(!output.pinHigh(16) && !output.pinHigh(12), "left directions low at startup");
  CHECK(!output.pinHigh(13) && !output.pinHigh(14), "right directions low at startup");
  CHECK(output.pwmValue(4) == 0 && output.pwmValue(5) == 0, "PWM zero at startup");
  ++passed;
}

void testUnassignedDefaultConfigurationRejectedWithoutWrites() {
  MockMotorOutput output;
  MotorController motor(output, {-1, -1, -1, -1, -1, -1});
  CHECK(motor.begin() == MotorInitResult::unassigned_pin, "unassigned pins rejected");
  CHECK(output.events.empty(), "invalid configuration touches no GPIO");
  CHECK(!motor.applyMovement(MotorDirection::forward), "uninitialized motor rejects movement");
  ++passed;
}

void testDuplicatePinRejectedWithoutWrites() {
  MockMotorOutput output;
  MotorController motor(output, {4, 12, 4, 13, 14, 5});
  CHECK(motor.begin() == MotorInitResult::duplicate_pin, "duplicate assignment rejected");
  CHECK(output.events.empty(), "duplicate configuration touches no GPIO");
  ++passed;
}

void testBootStrapUartFlashAndOutOfRangePinsRejected() {
  const MotorPins unsafe[] = {
      {0, 12, 4, 13, 14, 5},    // boot strap
      {1, 12, 4, 13, 14, 5},    // UART
      {6, 12, 4, 13, 14, 5},    // flash
      {17, 12, 4, 13, 14, 5},   // out of range
  };
  for (const auto& pins : unsafe) {
    MockMotorOutput output;
    MotorController motor(output, pins);
    CHECK(motor.begin() == MotorInitResult::unsafe_or_unavailable_pin,
          "unsafe/unavailable GPIO rejected");
    CHECK(output.events.empty(), "unsafe configuration touches no GPIO");
  }
  ++passed;
}

void testGpio16CannotBePwm() {
  MockMotorOutput output;
  MotorController motor(output, {16, 12, 4, 13, 14, 16});
  CHECK(motor.begin() == MotorInitResult::unsafe_or_unavailable_pin,
        "GPIO16 rejected as PWM");
  CHECK(output.events.empty(), "invalid PWM mapping touches no GPIO");
  ++passed;
}

void testStopInvalidConfigurationReportsFailureWithoutWrites() {
  MockMotorOutput output;
  MotorController motor(output, {4, 12, 4, 13, 14, 5}); // duplicate GPIO
  CHECK(motor.begin() == MotorInitResult::duplicate_pin,
        "duplicate configuration rejected at initialization");
  CHECK(motor.stopAll() == MotorStopResult::invalid_configuration,
        "stop distinguishes invalid configuration");
  CHECK(output.events.empty(), "invalid configuration stop touches no outputs");
  ++passed;
}

void testStopValidConfigurationBeforeBeginReportsNotInitialized() {
  MockMotorOutput output;
  MotorController motor(output, validLogicalPins());
  CHECK(motor.stopAll() == MotorStopResult::outputs_not_initialized,
        "valid configuration before begin reports outputs not initialized");
  CHECK(output.events.empty(), "pre-initialization stop performs no output writes");
  CHECK(!motor.isInitialized(), "stop does not pretend initialization succeeded");
  ++passed;
}

void testForwardBackwardLeftRightMapping() {
  MockMotorOutput output;
  MotorController motor(output, validLogicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "initialization succeeds");

  CHECK(motor.applyMovement(MotorDirection::forward), "forward accepted");
  CHECK(output.pinHigh(16) && !output.pinHigh(12), "forward left mapping");
  CHECK(output.pinHigh(13) && !output.pinHigh(14), "forward right mapping");
  CHECK(output.pwmValue(4) == 255 && output.pwmValue(5) == 255, "forward full duty");

  CHECK(motor.applyMovement(MotorDirection::backward), "backward accepted");
  CHECK(!output.pinHigh(16) && output.pinHigh(12), "backward left mapping");
  CHECK(!output.pinHigh(13) && output.pinHigh(14), "backward right mapping");

  CHECK(motor.applyMovement(MotorDirection::left), "left accepted");
  CHECK(!output.pinHigh(16) && output.pinHigh(12), "left turn reverses left wheel");
  CHECK(output.pinHigh(13) && !output.pinHigh(14), "left turn advances right wheel");

  CHECK(motor.applyMovement(MotorDirection::right), "right accepted");
  CHECK(output.pinHigh(16) && !output.pinHigh(12), "right turn advances left wheel");
  CHECK(!output.pinHigh(13) && output.pinHigh(14), "right turn reverses right wheel");
  ++passed;
}

void testDirectionTransitionDisablesPwmBeforeDirectionChanges() {
  MockMotorOutput output;
  MotorController motor(output, validLogicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "initialization succeeds");
  CHECK(motor.applyMovement(MotorDirection::forward), "forward accepted");
  output.clear();
  CHECK(motor.applyMovement(MotorDirection::backward), "backward accepted");

  size_t firstDirectionWrite = output.events.size();
  size_t lastDirectionWrite = 0;
  size_t firstPwmEnable = output.events.size();
  size_t leftPwmZero = output.events.size();
  size_t rightPwmZero = output.events.size();
  for (size_t i = 0; i < output.events.size(); ++i) {
    const auto& event = output.events[i];
    if (event.type == OutputEvent::Type::digital) {
      if (firstDirectionWrite == output.events.size()) firstDirectionWrite = i;
      lastDirectionWrite = i;
    }
    if (event.type == OutputEvent::Type::pwm && event.pin == 4 && event.value == 0 &&
        leftPwmZero == output.events.size()) leftPwmZero = i;
    if (event.type == OutputEvent::Type::pwm && event.pin == 5 && event.value == 0 &&
        rightPwmZero == output.events.size()) rightPwmZero = i;
    if (event.type == OutputEvent::Type::pwm && event.value > 0 &&
        firstPwmEnable == output.events.size()) firstPwmEnable = i;
  }
  CHECK(leftPwmZero < firstDirectionWrite && rightPwmZero < firstDirectionWrite,
        "both PWM channels disabled before direction writes");
  CHECK(lastDirectionWrite < firstPwmEnable,
        "both wheel directions set before either PWM channel is re-enabled");
  CHECK(!(output.pinHigh(16) && output.pinHigh(12)), "left opposing directions not both high");
  CHECK(!(output.pinHigh(13) && output.pinHigh(14)), "right opposing directions not both high");
  ++passed;
}

void testStopClearsDirectionsAndPwm() {
  MockMotorOutput output;
  MotorController motor(output, validLogicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "initialization succeeds");
  CHECK(motor.applyMovement(MotorDirection::forward), "forward accepted");
  CHECK(motor.stopAll() == MotorStopResult::output_low_write_attempted,
        "stop writes safe-low values after initialization");
  CHECK(!output.pinHigh(16) && !output.pinHigh(12), "left directions low after stop");
  CHECK(!output.pinHigh(13) && !output.pinHigh(14), "right directions low after stop");
  CHECK(output.pwmValue(4) == 0 && output.pwmValue(5) == 0, "PWM zero after stop");
  ++passed;
}

void testAuthorizationRejectsWithoutChangingOutputs() {
  MockMotorOutput output;
  MotorController motor(output, validLogicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "initialization succeeds");
  CHECK(motor.applyMovement(MotorDirection::forward), "initial command accepted");
  output.clear();
  CHECK(!applyAuthorizedMovement(RobotLifecycleState::running, true, motor,
                                 MotorDirection::backward), "running-state movement rejected");
  CHECK(output.events.empty(), "rejected request writes no outputs");
  ++passed;
}

void testAuthorizationRejectsDisconnectedOrUninitialized() {
  MockMotorOutput output;
  MotorController motor(output, validLogicalPins());
  CHECK(!applyAuthorizedMovement(RobotLifecycleState::idle, false, motor,
                                MotorDirection::forward), "disconnected movement rejected");
  CHECK(output.events.empty(), "disconnected request writes no outputs");
  CHECK(!applyAuthorizedMovement(RobotLifecycleState::idle, true, motor,
                                MotorDirection::forward), "uninitialized motor rejected");
  CHECK(output.events.empty(), "uninitialized request writes no outputs");
  ++passed;
}

void testStopBypassesLifecycleAuthorization() {
  MockMotorOutput output;
  MotorController motor(output, validLogicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "initialization succeeds");
  CHECK(motor.applyMovement(MotorDirection::forward), "forward accepted");
  CHECK(applyAuthorizedMovement(RobotLifecycleState::error, false, motor,
                                MotorDirection::stop), "stop bypasses normal authorization");
  CHECK(!output.pinHigh(16) && !output.pinHigh(12) &&
        !output.pinHigh(13) && !output.pinHigh(14), "stop clears all directions");
  ++passed;
}

void run(const char* name, void (*test)()) {
  const int before = passed + failed;
  std::cout << "TEST " << name << std::endl;
  test();
  if (passed + failed == before) {
    // A failed CHECK increments failed before returning.
  }
}
} // namespace

int main() {
  run("valid configuration and safe startup", testValidConfigurationStartsDisabled);
  run("unassigned configuration rejected", testUnassignedDefaultConfigurationRejectedWithoutWrites);
  run("duplicate GPIO rejected", testDuplicatePinRejectedWithoutWrites);
  run("unsafe GPIO classes rejected", testBootStrapUartFlashAndOutOfRangePinsRejected);
  run("GPIO16 not PWM capable", testGpio16CannotBePwm);
  run("stop rejects invalid configuration", testStopInvalidConfigurationReportsFailureWithoutWrites);
  run("stop rejects valid but uninitialized outputs", testStopValidConfigurationBeforeBeginReportsNotInitialized);
  run("forward/backward/left/right semantics", testForwardBackwardLeftRightMapping);
  run("break-before-make transition", testDirectionTransitionDisablesPwmBeforeDirectionChanges);
  run("stop clears direction and PWM", testStopClearsDirectionsAndPwm);
  run("unauthorized request changes no outputs", testAuthorizationRejectsWithoutChangingOutputs);
  run("offline/uninitialized authorization rejected", testAuthorizationRejectsDisconnectedOrUninitialized);
  run("stop has priority over lifecycle authorization", testStopBypassesLifecycleAuthorization);

  std::cout << "Motor tests passed=" << passed << " failed=" << failed
            << " total=" << (passed + failed) << std::endl;
  return failed == 0 ? 0 : 1;
}
