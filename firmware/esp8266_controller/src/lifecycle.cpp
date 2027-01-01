#include <Arduino.h>
#include <cstring>

#include "lifecycle.h"

const char* lifecycleStateToString(RobotLifecycleState state) {
  switch (state) {
    case RobotLifecycleState::idle:      return "idle";
    case RobotLifecycleState::starting:  return "starting";
    case RobotLifecycleState::running:   return "running";
    case RobotLifecycleState::stopping:  return "stopping";
    case RobotLifecycleState::error:     return "error";
    default:                             return "unknown";
  }
}

RobotLifecycleState lifecycleStateFromString(const char* str) {
  if (str == nullptr) return RobotLifecycleState::idle;
  if (strcmp(str, "idle") == 0)      return RobotLifecycleState::idle;
  if (strcmp(str, "starting") == 0)  return RobotLifecycleState::starting;
  if (strcmp(str, "running") == 0)   return RobotLifecycleState::running;
  if (strcmp(str, "stopping") == 0)  return RobotLifecycleState::stopping;
  if (strcmp(str, "error") == 0)     return RobotLifecycleState::error;
  return RobotLifecycleState::idle;
}

RobotLifecycle::RobotLifecycle() : _state(RobotLifecycleState::idle) {
  _stateEnteredAt = millis();
}

bool RobotLifecycle::requestStart() {
  // Start is accepted only from idle, the sole state with an allowed
  // idle->starting transition. Never acknowledge a request that setState
  // cannot apply.
  if (_state != RobotLifecycleState::idle ||
      !canTransitionTo(RobotLifecycleState::starting)) {
    return false;
  }
  setState(RobotLifecycleState::starting);
  return _state == RobotLifecycleState::starting;
}

bool RobotLifecycle::requestStop() {
  // Stop-autonomy is accepted only from running, the sole state with an
  // allowed running->stopping transition. A start-up cancellation is not an
  // existing lifecycle transition, so reject it rather than falsely accept it.
  if (_state != RobotLifecycleState::running ||
      !canTransitionTo(RobotLifecycleState::stopping)) {
    return false;
  }
  setState(RobotLifecycleState::stopping);
  return _state == RobotLifecycleState::stopping;
}

void RobotLifecycle::enterError() {
  setState(RobotLifecycleState::error);
}

void RobotLifecycle::reset() {
  if (_state == RobotLifecycleState::error) {
    setState(RobotLifecycleState::idle);
  }
}

bool RobotLifecycle::canTransitionTo(RobotLifecycleState newState) const {
  switch (_state) {
    case RobotLifecycleState::idle:
      return newState == RobotLifecycleState::starting ||
             newState == RobotLifecycleState::error;
    case RobotLifecycleState::starting:
      return newState == RobotLifecycleState::running ||
             newState == RobotLifecycleState::error;
    case RobotLifecycleState::running:
      return newState == RobotLifecycleState::stopping ||
             newState == RobotLifecycleState::error;
    case RobotLifecycleState::stopping:
      return newState == RobotLifecycleState::idle ||
             newState == RobotLifecycleState::error;
    case RobotLifecycleState::error:
      return newState == RobotLifecycleState::idle;
    default:
      return false;
  }
}

void RobotLifecycle::setState(RobotLifecycleState newState) {
  if (_state == newState) return;
  if (!canTransitionTo(newState)) return;
  _state = newState;
  _stateEnteredAt = millis();
}

void RobotLifecycle::update() {
  const unsigned long now = millis();
  const unsigned long elapsed = now - _stateEnteredAt;
  switch (_state) {
    case RobotLifecycleState::starting:
      if (elapsed >= 2000) setState(RobotLifecycleState::running);
      break;
    case RobotLifecycleState::stopping:
      if (elapsed >= 1000) setState(RobotLifecycleState::idle);
      break;
    default:
      break;
  }
}
