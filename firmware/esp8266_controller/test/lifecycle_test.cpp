#include "Arduino.h"
#include "mock_arduino.h"
#include "../src/movement_authorization.h"

#include <iostream>

using esp8266_test::MockMotorOutput;
using esp8266_test::clockMillis;

namespace {
int passed = 0;
int failed = 0;

#define CHECK(condition, message) do { \
  if (!(condition)) { std::cerr << "FAIL: " << message << " (line " << __LINE__ << ")\n"; ++failed; return; } \
} while (0)

MotorPins logicalPins() { return {16, 12, 4, 13, 14, 5}; }

void testIdleAuthorizedWhenConnectedAndInitialized() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  MockMotorOutput output;
  MotorController motor(output, logicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "motor initialized");
  CHECK(isManualMovementAuthorized(lifecycle.state(), true, motor),
        "idle connected initialized state permits movement");
}

void testDisconnectedRejected() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  MockMotorOutput output;
  MotorController motor(output, logicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "motor initialized");
  CHECK(!isManualMovementAuthorized(lifecycle.state(), false, motor),
        "disconnected controller rejects movement");
}

void testUninitializedMotorRejected() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  MockMotorOutput output;
  MotorController motor(output, logicalPins());
  CHECK(!isManualMovementAuthorized(lifecycle.state(), true, motor),
        "uninitialized motor rejects movement");
}

void testStartingRejected() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  MockMotorOutput output;
  MotorController motor(output, logicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "motor initialized");
  CHECK(lifecycle.requestStart(), "start request accepted");
  CHECK(lifecycle.state() == RobotLifecycleState::starting, "state is starting");
  CHECK(!isManualMovementAuthorized(lifecycle.state(), true, motor),
        "starting state rejects movement");
}

void testRunningRejected() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  MockMotorOutput output;
  MotorController motor(output, logicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "motor initialized");
  CHECK(lifecycle.requestStart(), "start request accepted");
  clockMillis = 2000;
  lifecycle.update();
  CHECK(lifecycle.state() == RobotLifecycleState::running, "state is running");
  CHECK(!isManualMovementAuthorized(lifecycle.state(), true, motor),
        "running state rejects movement");
}

void testStoppingRejected() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  MockMotorOutput output;
  MotorController motor(output, logicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "motor initialized");
  CHECK(lifecycle.requestStart(), "start request accepted");
  clockMillis = 2000;
  lifecycle.update();
  CHECK(lifecycle.requestStop(), "stop request accepted");
  CHECK(lifecycle.state() == RobotLifecycleState::stopping, "state is stopping");
  CHECK(!isManualMovementAuthorized(lifecycle.state(), true, motor),
        "stopping state rejects movement");
}

void testErrorRejected() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  MockMotorOutput output;
  MotorController motor(output, logicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "motor initialized");
  lifecycle.enterError();
  CHECK(lifecycle.state() == RobotLifecycleState::error, "state is error");
  CHECK(!isManualMovementAuthorized(lifecycle.state(), true, motor),
        "error state rejects movement");
}

void testRejectedMovementDoesNotChangeOutputs() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  MockMotorOutput output;
  MotorController motor(output, logicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "motor initialized");
  CHECK(motor.applyMovement(MotorDirection::forward), "forward accepted");
  output.clear();
  lifecycle.enterError();
  CHECK(!applyAuthorizedMovement(lifecycle.state(), true, motor,
                                 MotorDirection::backward), "error movement rejected");
  CHECK(output.events.empty(), "rejected request leaves output unchanged");
}

void testStopAvailableInUnsafeStateAndDisconnected() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  MockMotorOutput output;
  MotorController motor(output, logicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "motor initialized");
  CHECK(motor.applyMovement(MotorDirection::forward), "forward accepted");
  CHECK(!isManualMovementAuthorized(lifecycle.state(), false, motor),
        "ordinary movement gate is false");
  CHECK(applyAuthorizedMovement(RobotLifecycleState::error, false, motor,
                                MotorDirection::stop), "stop bypasses gate");
  CHECK(!output.pinHigh(16) && !output.pinHigh(12) &&
        !output.pinHigh(13) && !output.pinHigh(14), "stop clears directions");
  CHECK(output.pwmValue(4) == 0 && output.pwmValue(5) == 0,
        "stop clears PWM");
}

void testStopDuringStartingRejectedWithoutMotorOutputChanges() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  MockMotorOutput output;
  MotorController motor(output, logicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "motor initialized");
  CHECK(motor.applyMovement(MotorDirection::forward), "seed motor state");
  CHECK(lifecycle.requestStart(), "normal start accepted");
  CHECK(lifecycle.state() == RobotLifecycleState::starting, "state is starting");

  output.clear();
  CHECK(!lifecycle.requestStop(), "stop during starting rejected");
  CHECK(lifecycle.state() == RobotLifecycleState::starting,
        "rejected stop leaves lifecycle state unchanged");
  CHECK(output.events.empty(), "rejected lifecycle request writes no motor outputs");
  CHECK(motor.currentDirection() == MotorDirection::forward &&
        motor.leftMotor().active && motor.rightMotor().active,
        "rejected lifecycle request leaves motor state unchanged");
}

void testStartDuringStoppingRejectedWithoutMotorOutputChanges() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  MockMotorOutput output;
  MotorController motor(output, logicalPins());
  CHECK(motor.begin() == MotorInitResult::ok, "motor initialized");
  CHECK(motor.applyMovement(MotorDirection::forward), "seed motor state");
  CHECK(lifecycle.requestStart(), "normal start accepted");
  clockMillis = 2000;
  lifecycle.update();
  CHECK(lifecycle.state() == RobotLifecycleState::running, "state is running");
  CHECK(lifecycle.requestStop(), "normal stop accepted");
  CHECK(lifecycle.state() == RobotLifecycleState::stopping, "state is stopping");

  output.clear();
  CHECK(!lifecycle.requestStart(), "start during stopping rejected");
  CHECK(lifecycle.state() == RobotLifecycleState::stopping,
        "rejected start leaves lifecycle state unchanged");
  CHECK(output.events.empty(), "rejected lifecycle request writes no motor outputs");
  CHECK(motor.currentDirection() == MotorDirection::forward &&
        motor.leftMotor().active && motor.rightMotor().active,
        "rejected lifecycle request leaves motor state unchanged");
}

void testLifecycleTimedTransitionsPreserved() {
  clockMillis = 0;
  RobotLifecycle lifecycle;
  CHECK(lifecycle.requestStart(), "start accepted");
  clockMillis = 1999;
  lifecycle.update();
  CHECK(lifecycle.state() == RobotLifecycleState::starting,
        "still starting before timeout");
  clockMillis = 2000;
  lifecycle.update();
  CHECK(lifecycle.state() == RobotLifecycleState::running,
        "transitions to running after 2 seconds");
  CHECK(lifecycle.requestStop(), "stop accepted");
  clockMillis = 3000;
  lifecycle.update();
  CHECK(lifecycle.state() == RobotLifecycleState::idle,
        "transitions to idle after 1 second stopping");
}

void run(const char* name, void (*test)()) {
  std::cout << "TEST " << name << std::endl;
  const int beforeFailed = failed;
  test();
  if (failed == beforeFailed) ++passed;
}
} // namespace

int main() {
  run("idle movement authorization", testIdleAuthorizedWhenConnectedAndInitialized);
  run("disconnected movement rejection", testDisconnectedRejected);
  run("uninitialized motor rejection", testUninitializedMotorRejected);
  run("starting movement rejection", testStartingRejected);
  run("running movement rejection", testRunningRejected);
  run("stopping movement rejection", testStoppingRejected);
  run("error movement rejection", testErrorRejected);
  run("rejected movement output invariant", testRejectedMovementDoesNotChangeOutputs);
  run("stop priority in unsafe/disconnected state", testStopAvailableInUnsafeStateAndDisconnected);
  run("stop during starting rejected without output changes", testStopDuringStartingRejectedWithoutMotorOutputChanges);
  run("start during stopping rejected without output changes", testStartDuringStoppingRejectedWithoutMotorOutputChanges);
  run("existing lifecycle timed transitions", testLifecycleTimedTransitionsPreserved);

  std::cout << "Lifecycle tests passed=" << passed << " failed=" << failed
            << " total=" << (passed + failed) << std::endl;
  return failed == 0 ? 0 : 1;
}
