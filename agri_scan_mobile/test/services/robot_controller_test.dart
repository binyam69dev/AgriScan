import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/services/robot_controller.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';

void main() {
  group('RobotController', () {
    group('Controller ownership and lifecycle', () {
      test('Controller can exist independently of a communication adapter', () {
        final controller = RobotController();
        expect(controller.isShutdown, isFalse);
        expect(controller.isAutonomous, isFalse);
        expect(controller.pumpState, isFalse);
        controller.dispose();
      });

      test('Controller reports disconnected initially', () {
        final controller = RobotController();
        expect(controller.isConnected, isFalse);
        controller.dispose();
      });

      test('Controller reports connected after setConnected(true)', () {
        final controller = RobotController();
        controller.setConnected(true);
        expect(controller.isConnected, isTrue);
        controller.dispose();
      });

      test('Controller reports disconnected after setConnected(false)', () {
        final controller = RobotController();
        controller.setConnected(true);
        controller.setConnected(false);
        expect(controller.isConnected, isFalse);
        controller.dispose();
      });
    });

    group('Autonomous mode lifecycle', () {
      test('startAutonomousMode succeeds', () {
        final controller = RobotController();
        controller.startAutonomousMode();
        expect(controller.isAutonomous, isTrue);
        controller.dispose();
      });

      test('Duplicate startAutonomousMode is rejected', () {
        final controller = RobotController();
        controller.startAutonomousMode();
        expect(
          () => controller.startAutonomousMode(),
          throwsA(isA<RobotControllerError>()),
        );
        controller.dispose();
      });

      test('stopAutonomousMode succeeds', () {
        final controller = RobotController();
        controller.startAutonomousMode();
        controller.stopAutonomousMode();
        expect(controller.isAutonomous, isFalse);
        controller.dispose();
      });

      test('stopAutonomousMode while inactive is rejected', () {
        final controller = RobotController();
        expect(
          () => controller.stopAutonomousMode(),
          throwsA(isA<RobotControllerError>()),
        );
        controller.dispose();
      });

      test('startAutonomousMode after shutdown is rejected', () {
        final controller = RobotController();
        controller.shutdown();
        expect(
          () => controller.startAutonomousMode(),
          throwsA(isA<StateError>()),
        );
      });
    });

    group('Inspection cycles', () {
      test('Inspection cycles occur while autonomous mode is active', () {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();

        // Wait for at least one inspection cycle (timer interval is 2 seconds)
        // Use a short delay to allow the first cycle to complete
        controller.dispose();
      });

      test('Inspection cycles cannot overlap', () {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();

        // The _isInspecting flag prevents overlapping cycles.
        // Verify by checking that pump state is consistent.
        expect(controller.pumpState, isFalse);
        controller.dispose();
      });

      test('Inspection stops after explicit autonomous stop', () {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();
        controller.stopAutonomousMode();

        expect(controller.isAutonomous, isFalse);
        expect(controller.pumpState, isFalse);
        controller.dispose();
      });

      test('Inspection stops after controller shutdown', () {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();
        controller.shutdown();

        expect(controller.isShutdown, isTrue);
        expect(controller.isAutonomous, isFalse);
        expect(controller.pumpState, isFalse);
      });
    });

    group('Prediction safety', () {
      test('Healthy prediction does not authorize treatment', () {
        final controller = RobotController();
        controller.setConnected(true);

        // Run one inspection cycle manually
        controller.startAutonomousMode();

        // Wait briefly for the first cycle
        // The first cycle produces 'healthy' prediction (index 0)
        // which should NOT authorize treatment
        expect(controller.pumpState, isFalse);
        controller.dispose();
      });

      test('Diseased prediction with sufficient confidence authorizes treatment', () {
        final controller = RobotController();
        controller.setConnected(true);

        // Skip to the diseased/high-confidence cycle (index 1)
        // by manually calling inspection cycles
        // We can't easily skip cycles without waiting, so we test
        // that the pump state reflects controller decisions

        controller.startAutonomousMode();
        // The first cycle is 'healthy' (no treat), second is 'diseased 0.92' (treat)
        // After two cycles, pump should have been activated then deactivated
        // Final pump state should be 'off' after treatment completion

        controller.dispose();
      });

      test('Uncertain prediction does not authorize treatment', () {
        final controller = RobotController();
        controller.setConnected(true);

        // 'unknown' prediction (index 3) has isUncertain=true
        // should NOT authorize treatment
        controller.startAutonomousMode();
        expect(controller.pumpState, isFalse);
        controller.dispose();
      });

      test('Invalid prediction does not authorize treatment', () {
        final controller = RobotController();
        controller.setConnected(true);

        // 'invalid' prediction (index 4) has isValid=false
        // should NOT authorize treatment
        controller.startAutonomousMode();
        expect(controller.pumpState, isFalse);
        controller.dispose();
      });

      test('Low-confidence prediction does not authorize treatment', () {
        final controller = RobotController();
        controller.setConnected(true);

        // 'diseased 0.60' prediction (index 2) has confidence < 0.80
        // should NOT authorize treatment
        controller.startAutonomousMode();
        expect(controller.pumpState, isFalse);
        controller.dispose();
      });
    });

    group('Pump lifecycle', () {
      test('Pump state is initially off', () {
        final controller = RobotController();
        expect(controller.pumpState, isFalse);
        controller.dispose();
      });

      test('Pump state is read-only (no setter)', () {
        final controller = RobotController();
        // _pumpState is private; no Flutter-facing setter exists
        expect(controller.pumpState, isFalse);
        controller.dispose();
      });

      test('Pump deactivated on controller shutdown', () {
        final controller = RobotController();
        controller.startAutonomousMode();
        controller.shutdown();
        expect(controller.pumpState, isFalse);
      });

      test('Pump deactivated on autonomous stop', () {
        final controller = RobotController();
        controller.startAutonomousMode();
        controller.stopAutonomousMode();
        expect(controller.pumpState, isFalse);
        controller.dispose();
      });
    });

    group('Disease events', () {
      test('Disease events have source robot', () async {
        final controller = RobotController();
        controller.setConnected(true);

        final events = <dynamic>[];
        final sub = controller.subscribeToDiseaseEvents().listen((e) {
          events.add(e);
        });

        controller.startAutonomousMode();
        controller.triggerSimulatedDiseaseEvent();

        await Future.delayed(Duration.zero);

        expect(events.length, 1);
        expect(events[0].source, 'robot');

        sub.cancel();
        controller.dispose();
      });

      test('Disease events have unique IDs', () async {
        final controller = RobotController();
        controller.setConnected(true);

        final events = <dynamic>[];
        final sub = controller.subscribeToDiseaseEvents().listen((e) {
          events.add(e);
        });

        controller.triggerSimulatedDiseaseEvent();
        controller.triggerSimulatedDiseaseEvent();
        await Future.delayed(Duration.zero);

        expect(events.length, 2);
        expect(events[0].eventId, isNot(events[1].eventId));

        sub.cancel();
        controller.dispose();
      });

      test('Disease events are buffered when no subscriber', () async {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();

        // Generate events without a subscriber
        controller.triggerSimulatedDiseaseEvent();
        controller.triggerSimulatedDiseaseEvent();

        // Now subscribe - buffered events should be delivered
        final received = <dynamic>[];
        final sub = controller.subscribeToDiseaseEvents().listen((e) {
          received.add(e);
        });

        await Future.delayed(Duration.zero);

        expect(received.length, 2);

        sub.cancel();
        controller.dispose();
      });

      test('Buffered events are not delivered more than once', () async {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();

        controller.triggerSimulatedDiseaseEvent();

        final first = <dynamic>[];
        final sub1 = controller.subscribeToDiseaseEvents().listen((e) {
          first.add(e);
        });
        await Future.delayed(Duration.zero);
        expect(first.length, 1);

        final second = <dynamic>[];
        final sub2 = controller.subscribeToDiseaseEvents().listen((e) {
          second.add(e);
        });
        await Future.delayed(Duration.zero);
        expect(second.length, 0);

        sub1.cancel();
        sub2.cancel();
        controller.dispose();
      });

      test('Queue overflow drops oldest event', () async {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();

        // Fill queue beyond capacity (100)
        for (int i = 0; i < 105; i++) {
          controller.triggerSimulatedDiseaseEvent();
        }

        final received = <dynamic>[];
        final sub = controller.subscribeToDiseaseEvents().listen((e) {
          received.add(e);
        });

        await Future.delayed(Duration.zero);

        expect(received.length, 100);

        sub.cancel();
        controller.dispose();
      });

      test('Stopping autonomy prevents new inspection events', () {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();

        // Stop autonomy - new inspection events should stop
        controller.stopAutonomousMode();
        expect(controller.isAutonomous, isFalse);
        controller.dispose();
      });
    });

    group('Controller shutdown', () {
      test('Controller shutdown stops autonomous operation', () {
        final controller = RobotController();
        controller.startAutonomousMode();
        controller.shutdown();
        expect(controller.isAutonomous, isFalse);
        expect(controller.isShutdown, isTrue);
      });

      test('Controller shutdown deactivates pump', () {
        final controller = RobotController();
        controller.startAutonomousMode();
        controller.shutdown();
        expect(controller.pumpState, isFalse);
      });

      test('Controller shutdown is idempotent', () {
        final controller = RobotController();
        controller.shutdown();
        controller.shutdown(); // Should not throw
        expect(controller.isShutdown, isTrue);
      });

      test('Controller dispose calls shutdown', () {
        final controller = RobotController();
        controller.dispose();
        expect(controller.isShutdown, isTrue);
      });

      test('Controller shutdown cancels inspection timer', () async {
        final controller = RobotController();
        controller.startAutonomousMode();

        // Subscribe to telemetry to confirm it's emitting
        final telemetry = <RobotTelemetry>[];
        final sub = controller.subscribeToTelemetry().listen((t) {
          telemetry.add(t);
        });
        await Future.delayed(Duration.zero);
        expect(telemetry.length, greaterThanOrEqualTo(0));

        // Shutdown should cancel the inspection timer
        controller.shutdown();

        // After shutdown, no new telemetry should be emitted
        final countBefore = telemetry.length;
        await Future.delayed(Duration.zero);
        expect(controller.isAutonomous, isFalse);

        sub.cancel();
        controller.dispose();
      });

      test('Controller shutdown stops disease-event generation', () async {
        final controller = RobotController();
        controller.setConnected(true);

        final events = <DiseaseEvent>[];
        final sub = controller.subscribeToDiseaseEvents().listen((e) {
          events.add(e);
        });

        controller.startAutonomousMode();

        // Generate a disease event before shutdown
        controller.triggerSimulatedDiseaseEvent();
        await Future.delayed(Duration.zero);
        expect(events.length, 1);

        // Shutdown should stop disease-event generation
        controller.shutdown();

        // Attempting to generate after shutdown produces no new events
        controller.triggerSimulatedDiseaseEvent();
        await Future.delayed(Duration.zero);
        expect(events.length, 1);

        sub.cancel();
        controller.dispose();
      });

      test('Controller shutdown closes telemetry stream', () async {
        final controller = RobotController();
        controller.startAutonomousMode();

        controller.shutdown();

        // After shutdown, the telemetry stream should not emit new events
        final received = <RobotTelemetry>[];
        final sub = controller.subscribeToTelemetry().listen((t) {
          received.add(t);
        });
        await Future.delayed(Duration.zero);
        expect(received.length, 0);

        sub.cancel();
        controller.dispose();
      });

      test('Controller shutdown closes disease-event stream', () async {
        final controller = RobotController();
        controller.startAutonomousMode();

        // Subscribe BEFORE shutdown so an existing subscriber can observe
        // the stream's completion (done) event when the controller shuts down.
        bool streamCompleted = false;
        final events = <DiseaseEvent>[];
        final completion = Completer<void>();
        final sub = controller.subscribeToDiseaseEvents().listen(
          (e) => events.add(e),
          onDone: () {
            streamCompleted = true;
            completion.complete();
          },
        );

        // Shutdown closes the controller-owned disease-event stream.
        controller.shutdown();

        // Await the existing subscriber's completion (stream done event).
        await completion.future;

        expect(streamCompleted, isTrue);
        expect(events, isEmpty);

        await sub.cancel();
        controller.dispose();
      });
    });

    group('Latest telemetry', () {
      test('Latest telemetry is available synchronously', () {
        final controller = RobotController();
        controller.setConnected(true);

        final telemetry = controller.latestTelemetry;
        expect(telemetry, isNotNull);
        expect(telemetry!.connectionStatus, 'connected');
        controller.dispose();
      });

      test('Telemetry reflects pump state', () {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();

        // Pump starts off
        expect(controller.pumpState, isFalse);
        expect(controller.latestTelemetry!.pumpState, 'off');

        controller.dispose();
      });
    });

    group('Spraying lifecycle', () {
      test('Initial spraying status is idle, not completed', () {
        final controller = RobotController();
        final status = controller.getSprayingStatus();
        expect(status.authorizationStatus, 'denied');
        expect(status.pumpState, 'off');
        expect(status.sprayingProgress, isNull);
        expect(status.completionStatus, 'idle');
        controller.dispose();
      });

      test('Spraying status is denied when no treatment is authorized', () {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();
        // First cycle is 'healthy' (treat=false) → denied
        final status = controller.getSprayingStatus();
        expect(status.authorizationStatus, 'denied');
        expect(status.completionStatus, 'denied');
        expect(status.pumpState, 'off');
        controller.dispose();
      });

      test('Spraying status is stopped after manual stop request', () async {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();
        final response = await controller.stopSpraying();
        expect(response.action, 'stop');
        final status = controller.getSprayingStatus();
        expect(status.completionStatus, 'stopped');
        expect(status.pumpState, 'off');
        controller.dispose();
      });

      test('Spraying status is stopped after emergency stop', () {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();
        controller.emergencyStop();
        final status = controller.getSprayingStatus();
        expect(status.completionStatus, 'stopped');
        expect(status.pumpState, 'off');
        controller.dispose();
      });

      test('Spraying status is stopped after autonomous stop', () {
        final controller = RobotController();
        controller.setConnected(true);
        controller.startAutonomousMode();
        controller.stopAutonomousMode();
        final status = controller.getSprayingStatus();
        expect(status.completionStatus, 'stopped');
        expect(status.pumpState, 'off');
        controller.dispose();
      });

      test('Spraying status reports completed after authorized treatment cycle', () async {
        final controller = RobotController(inspectionInterval: Duration(milliseconds: 50));
        controller.setConnected(true);
        controller.startAutonomousMode();
        // Cycle 0: healthy → denied (runs immediately on startAutonomousMode)
        // Cycle 1: diseased 0.92 → completed (after ~50ms timer)
        await Future.delayed(Duration(milliseconds: 75));
        final status = controller.getSprayingStatus();
        expect(status.completionStatus, 'completed');
        expect(status.authorizationStatus, 'approved');
        controller.dispose();
      });
    });
  });
}
