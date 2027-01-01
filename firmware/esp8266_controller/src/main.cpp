/*
 * AgriScan Phase 4 movement controller for an ESP-12E / ESP8266.
 *
 * This target is intentionally separate from the existing ESP32 firmware.
 * It preserves the current Phase 4 REST movement/lifecycle contract while
 * using ESP8266-specific Wi-Fi and PWM APIs. The physical motor pin mapping
 * is unassigned until the exact breakout and driver wiring are approved.
 */
#include <Arduino.h>
#include <ArduinoJson.h>
#include <cstring>
#include <ESP8266WebServer.h>
#include <ESP8266WiFi.h>

#include "esp8266_motor_output.h"
#include "lifecycle.h"
#include "motor.h"
#include "motor_config.h"
#include "movement_authorization.h"

namespace {
constexpr uint16_t kHttpPort = 80;
constexpr unsigned long kWifiConnectTimeoutMs = 30000;

const MotorPins kMotorPins = {
    AGRI_LEFT_FORWARD_GPIO,
    AGRI_LEFT_BACKWARD_GPIO,
    AGRI_LEFT_PWM_GPIO,
    AGRI_RIGHT_FORWARD_GPIO,
    AGRI_RIGHT_BACKWARD_GPIO,
    AGRI_RIGHT_PWM_GPIO,
};

Esp8266MotorOutput motorOutput;
MotorController motorController(motorOutput, kMotorPins);
RobotLifecycle lifecycle;
ESP8266WebServer server(kHttpPort);
bool serverStarted = false;
bool previouslyConnected = false;

void sendJson(int statusCode, const JsonDocument& document) {
  String body;
  serializeJson(document, body);
  server.sendHeader("Connection", "close");
  server.send(statusCode, "application/json", body);
}

void handleStatus() {
  const RobotLifecycleState state = lifecycle.state();
  StaticJsonDocument<192> document;
  document["status"] = lifecycleStateToString(state);
  document["autonomousMode"] = state == RobotLifecycleState::running;
  document["timestamp"] = millis();
  sendJson(200, document);
}

void handleStartAutonomy() {
  const bool accepted = lifecycle.requestStart();
  StaticJsonDocument<192> document;
  document["accepted"] = accepted;
  document["state"] = lifecycleStateToString(lifecycle.state());
  document["message"] = accepted
      ? "Autonomous start requested"
      : "Start rejected: controller not in idle state";
  sendJson(accepted ? 200 : 409, document);
}

void handleStopAutonomy() {
  const bool accepted = lifecycle.requestStop();
  StaticJsonDocument<192> document;
  document["accepted"] = accepted;
  document["state"] = lifecycleStateToString(lifecycle.state());
  document["message"] = accepted
      ? "Autonomous stop requested"
      : "Stop rejected: controller not in running state";
  sendJson(accepted ? 200 : 409, document);
}

void handleMovement(MotorDirection direction, const char* command) {
  const bool wifiConnected = WiFi.status() == WL_CONNECTED;
  if (direction != MotorDirection::stop &&
      !isManualMovementAuthorized(lifecycle.state(), wifiConnected,
                                  motorController)) {
    StaticJsonDocument<192> document;
    document["accepted"] = false;
    document["state"] = lifecycleStateToString(lifecycle.state());
    document["message"] = "Movement rejected: robot not in authorized state";
    sendJson(409, document);
    return;
  }

  // Stop deliberately bypasses normal authorization and remains reachable as
  // a safety request. If GPIO mapping is unapproved, report the failed attempt
  // rather than claiming physical outputs were stopped.
  MotorStopResult stopResult = MotorStopResult::outputs_not_initialized;
  bool accepted = false;
  if (direction == MotorDirection::stop) {
    stopResult = motorController.stopAll();
    accepted = stopResult == MotorStopResult::output_low_write_attempted;
  } else {
    accepted = applyAuthorizedMovement(
        lifecycle.state(), wifiConnected, motorController, direction);
  }

  StaticJsonDocument<224> document;
  document["accepted"] = accepted;
  document["command"] = command;
  document["state"] = lifecycleStateToString(lifecycle.state());
  document["timestamp"] = millis();
  if (!accepted) {
    if (direction != MotorDirection::stop) {
      document["message"] = "Movement rejected: motor controller is not initialized";
    } else if (stopResult == MotorStopResult::invalid_configuration) {
      document["message"] = "Stop attempted, but motor GPIO configuration is invalid";
    } else {
      document["message"] = "Stop unavailable: motor outputs have not been initialized";
    }
  }
  sendJson(accepted ? 200 : 503, document);
}

void registerRoutes() {
  server.on("/api/v1/robot/status", HTTP_GET, handleStatus);
  server.on("/api/v1/robot/autonomy/start", HTTP_POST, handleStartAutonomy);
  server.on("/api/v1/robot/autonomy/stop", HTTP_POST, handleStopAutonomy);
  server.on("/api/v1/robot/movement/forward", HTTP_POST,
            []() { handleMovement(MotorDirection::forward, "forward"); });
  server.on("/api/v1/robot/movement/backward", HTTP_POST,
            []() { handleMovement(MotorDirection::backward, "backward"); });
  server.on("/api/v1/robot/movement/left", HTTP_POST,
            []() { handleMovement(MotorDirection::left, "left"); });
  server.on("/api/v1/robot/movement/right", HTTP_POST,
            []() { handleMovement(MotorDirection::right, "right"); });
  server.on("/api/v1/robot/movement/stop", HTTP_POST,
            []() { handleMovement(MotorDirection::stop, "stop"); });
  server.onNotFound([]() {
    StaticJsonDocument<96> document;
    document["error"] = "Not found";
    sendJson(404, document);
  });
}

void beginServerWhenConnected() {
  if (!serverStarted && WiFi.status() == WL_CONNECTED) {
    server.begin();
    serverStarted = true;
    previouslyConnected = true;
    Serial.print(F("HTTP server started at "));
    Serial.println(WiFi.localIP());
  }
}
} // namespace

void setup() {
  Serial.begin(115200);
  delay(50);
  Serial.println();
  Serial.println(F("AgriScan Phase 4 ESP8266 movement controller"));

  // Preserve the motor policy's 0..255 normalized duty semantics on ESP8266.
  analogWriteRange(255);

  // Establish safe outputs before any blocking Wi-Fi wait. The actual board
  // must also provide external motor-driver disable biasing during reset.
  const MotorInitResult initResult = motorController.begin();
  if (initResult != MotorInitResult::ok) {
    lifecycle.enterError();
    Serial.print(F("Motor initialization failed, code="));
    Serial.println(static_cast<int>(initResult));
  }

  registerRoutes();
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);

  if (strlen(AGRISCAN_WIFI_SSID) == 0) {
    lifecycle.enterError();
    Serial.println(F("Wi-Fi credentials are not configured"));
    return;
  }

  WiFi.begin(AGRISCAN_WIFI_SSID, AGRISCAN_WIFI_PASSWORD);
  const unsigned long connectStarted = millis();
  while (WiFi.status() != WL_CONNECTED &&
         millis() - connectStarted < kWifiConnectTimeoutMs) {
    delay(100);
    yield();
  }

  if (WiFi.status() != WL_CONNECTED) {
    motorController.stopAll();
    lifecycle.enterError();
    Serial.println(F("Wi-Fi connection failed; movement remains locked"));
    return;
  }
  beginServerWhenConnected();
}

void loop() {
  lifecycle.update();

  if (WiFi.status() != WL_CONNECTED) {
    // Fail safe on loss of supervisory link: stop active outputs and latch
    // error so movement cannot resume automatically on reconnect.
    motorController.stopAll();
    if (previouslyConnected) lifecycle.enterError();
    delay(10);
    yield();
    return;
  }

  beginServerWhenConnected();
  server.handleClient();
  delay(1);
  yield();
}
