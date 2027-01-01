#ifndef AGRI_SCAN_ESP8266_LIFECYCLE_H
#define AGRI_SCAN_ESP8266_LIFECYCLE_H

/// Existing Phase 4 autonomous lifecycle states and transition policy.
enum class RobotLifecycleState {
  idle,
  starting,
  running,
  stopping,
  error,
};

const char* lifecycleStateToString(RobotLifecycleState state);
RobotLifecycleState lifecycleStateFromString(const char* str);

class RobotLifecycle {
public:
  RobotLifecycle();
  RobotLifecycleState state() const { return _state; }
  bool requestStart();
  bool requestStop();
  void enterError();
  void reset();
  void update();

private:
  RobotLifecycleState _state;
  unsigned long _stateEnteredAt = 0;
  bool canTransitionTo(RobotLifecycleState newState) const;
  void setState(RobotLifecycleState newState);
};

#endif // AGRI_SCAN_ESP8266_LIFECYCLE_H