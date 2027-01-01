#ifndef AGRI_SCAN_ESP8266_MOVEMENT_AUTHORIZATION_H
#define AGRI_SCAN_ESP8266_MOVEMENT_AUTHORIZATION_H

#include "lifecycle.h"
#include "motor.h"

/// Normal movement is allowed only with connected Wi-Fi, an initialized motor
/// controller, and an idle lifecycle. The stop route deliberately does not use
/// this gate.
inline bool isManualMovementAuthorized(RobotLifecycleState state,
                                       bool wifiConnected,
                                       const MotorController& motor) {
  return wifiConnected && motor.isInitialized() &&
         state == RobotLifecycleState::idle;
}

inline bool applyAuthorizedMovement(RobotLifecycleState state,
                                    bool wifiConnected,
                                    MotorController& motor,
                                    MotorDirection direction) {
  if (direction == MotorDirection::stop) {
    return motor.stopAll() == MotorStopResult::output_low_write_attempted;
  }
  if (!isManualMovementAuthorized(state, wifiConnected, motor)) return false;
  return motor.applyMovement(direction);
}

#endif // AGRI_SCAN_ESP8266_MOVEMENT_AUTHORIZATION_H