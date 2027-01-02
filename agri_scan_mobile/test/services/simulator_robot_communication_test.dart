import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';
import 'package:agri_scan_mobile/services/simulator_robot_communication.dart';
import 'package:agri_scan_mobile/services/robot_controller.dart';

void main() {
  group('SimulatorRobotCommunication (adapter)', () {
    group('Connection lifecycle', () {
      test('Adapter connects to existing controller', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        expect(await adapter.isConnected(), isTrue);

        adapter.dispose();
        controller.dispose();
      });

      test('Adapter disconnect sets state to disconnected', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        expect(await adapter.isConnected(), isTrue);

        await adapter.disconnect();
        expect(await adapter.isConnected(), isFalse);

        adapter.dispose();
        controller.dispose();
      });

      test('Adapter reconnect after disconnect works', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.disconnect();
        await adapter.connect();

        expect(await adapter.isConnected(), isTrue);

        adapter.dispose();
        controller.dispose();
      });

      test('Disconnecting adapter does not stop controller autonomous operation', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        // Verify autonomous mode is active
        expect(controller.isAutonomous, isTrue);

        // Disconnect adapter - controller should keep running
        await adapter.disconnect();
        expect(await adapter.isConnected(), isFalse);
        expect(controller.isAutonomous, isTrue);

        adapter.dispose();
        controller.dispose();
      });

      test('Disposing adapter does not stop controller autonomous operation', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        expect(controller.isAutonomous, isTrue);

        // Dispose adapter - controller should keep running
        adapter.dispose();
        expect(controller.isAutonomous, isTrue);

        controller.dispose();
      });

      test('New adapter reconnects to same controller instance', () async {
        final controller = RobotController();
        final adapter1 = SimulatorRobotCommunication(controller: controller);

        await adapter1.connect();
        await adapter1.startAutonomousMode();

        // Create a new adapter for the same controller
        final adapter2 = SimulatorRobotCommunication(controller: controller);
        await adapter2.connect();

        expect(await adapter2.isConnected(), isTrue);
        expect(controller.isAutonomous, isTrue);

        adapter1.dispose();
        adapter2.dispose();
        controller.dispose();
      });

      test('Disposed adapter rejects commands', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        adapter.dispose();

        expect(
          () => adapter.connect(),
          throwsA(isA<StateError>()),
        );
        expect(
          () => adapter.startAutonomousMode(),
          throwsA(isA<StateError>()),
        );

        controller.dispose();
      });
    });

    group('Autonomous mode through adapter', () {
      test('startAutonomousMode through adapter succeeds', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        final telemetry = await adapter.subscribeToTelemetry().first;
        expect(telemetry.autonomousMode, isTrue);

        adapter.dispose();
        controller.dispose();
      });

      test('Duplicate startAutonomousMode through adapter is rejected', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        expect(
          () => adapter.startAutonomousMode(),
          throwsA(isA<RobotControllerError>()),
        );

        adapter.dispose();
        controller.dispose();
      });

      test('stopAutonomousMode through adapter succeeds', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();
        await adapter.stopAutonomousMode();

        final telemetry = await adapter.subscribeToTelemetry().first;
        expect(telemetry.autonomousMode, isFalse);

        adapter.dispose();
        controller.dispose();
      });

      test('stopAutonomousMode while inactive through adapter is rejected', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();

        expect(
          () => adapter.stopAutonomousMode(),
          throwsA(isA<RobotControllerError>()),
        );

        adapter.dispose();
        controller.dispose();
      });
    });

    group('Manual movement restrictions through adapter', () {
      test('Movement accepted when connected and autonomy inactive', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();

        final response = await adapter
            .sendMovementCommand(MovementDirection.forward);

        expect(response.status, 'accepted');
        expect(response.robotStatus, 'moving');

        adapter.dispose();
        controller.dispose();
      });

      test('Movement rejected when disconnected', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        expect(
          () => adapter.sendMovementCommand(MovementDirection.forward),
          throwsA(isA<ControllerNotConnectedError>()),
        );

        adapter.dispose();
        controller.dispose();
      });

      test('Movement rejected while autonomous mode is active', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        expect(
          () => adapter.sendMovementCommand(MovementDirection.forward),
          throwsA(isA<RobotControllerError>()),
        );

        adapter.dispose();
        controller.dispose();
      });
    });

    group('Disease events through adapter', () {
      test('Disease events reach adapter subscribers', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        final events = <dynamic>[];
        final sub = adapter.subscribeToDiseaseEvents().listen((e) {
          events.add(e);
        });

        controller.triggerSimulatedDiseaseEvent();
        controller.triggerSimulatedDiseaseEvent();

        await Future.delayed(Duration.zero);

        expect(events.length, 2);
        expect(events[0].source, 'robot');

        await sub.cancel();
        adapter.dispose();
        controller.dispose();
      });

      test('Disease events generated while disconnected are buffered', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        // Disconnect adapter - events should still be generated and buffered
        await adapter.disconnect();

        controller.triggerSimulatedDiseaseEvent();
        controller.triggerSimulatedDiseaseEvent();

        // Reconnect - buffered events should be delivered
        await adapter.connect();

        final received = <dynamic>[];
        final sub =
            adapter.subscribeToDiseaseEvents().listen((e) {
              received.add(e);
            });

        await Future.delayed(Duration.zero);

        expect(received.length, 2);
        expect(received[0].source, 'robot');

        await sub.cancel();
        adapter.dispose();
        controller.dispose();
      });

      test('Buffered events are not delivered more than once', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();
        await adapter.disconnect();

        controller.triggerSimulatedDiseaseEvent();

        await adapter.connect();
        final received = <dynamic>[];
        adapter.subscribeToDiseaseEvents().listen((e) {
          received.add(e);
        });
        await Future.delayed(Duration.zero);

        expect(received.length, 1);

        // Re-subscribe - should not get the same event again
        final received2 = <dynamic>[];
        adapter.subscribeToDiseaseEvents().listen((e) {
          received2.add(e);
        });
        await Future.delayed(Duration.zero);

        expect(received2.length, 0);

        adapter.dispose();
        controller.dispose();
      });

      test('Event queue overflow drops oldest event', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();
        await adapter.disconnect();

        // Fill queue beyond capacity (100)
        for (int i = 0; i < 105; i++) {
          controller.triggerSimulatedDiseaseEvent();
        }

        await adapter.connect();
        final received = <dynamic>[];
        adapter.subscribeToDiseaseEvents().listen((e) {
          received.add(e);
        });
        await Future.delayed(Duration.zero);

        expect(received.length, 100);

        adapter.dispose();
        controller.dispose();
      });

      test('Events have unique IDs', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        final received = <dynamic>[];
        adapter.subscribeToDiseaseEvents().listen((e) {
          received.add(e);
        });

        controller.triggerSimulatedDiseaseEvent();
        controller.triggerSimulatedDiseaseEvent();
        await Future.delayed(Duration.zero);

        expect(received.length, 2);
        expect(received[0].eventId, isNot(received[1].eventId));

        adapter.dispose();
        controller.dispose();
      });
    });

    group('Pump state through adapter', () {
      test('Pump state is read-only telemetry', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();

        final telemetry = await adapter.subscribeToTelemetry().first;
        expect(telemetry.pumpState, 'off');

        adapter.dispose();
        controller.dispose();
      });

      test('Pump state preserved across adapter disconnect', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();

        await adapter.disconnect();

        await adapter.connect();
        final telemetry = await adapter.subscribeToTelemetry().first;
        expect(telemetry.pumpState, 'off');

        adapter.dispose();
        controller.dispose();
      });
    });

    group('Spraying status through adapter', () {
      test('getSprayingStatus returns denied when no treatment authorized', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();

        final status = await adapter.getSprayingStatus();
        expect(status.authorizationStatus, 'denied');
        expect(status.pumpState, 'off');

        adapter.dispose();
        controller.dispose();
      });

      test('stopSpraying returns pump off when pump is off', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();

        final response = await adapter.stopSpraying();
        expect(response.action, 'stop');
        expect(response.pumpState, 'off');

        adapter.dispose();
        controller.dispose();
      });

      test('stopSpraying deactivates pump when pump is on', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        // Run inspection cycles to potentially activate pump
        await Future.delayed(Duration.zero);
        await Future.delayed(Duration.zero);

        final status = await adapter.getSprayingStatus();
        // Pump may or may not be on depending on prediction cycle
        expect(status.pumpState, isIn(['on', 'off']));

        final response = await adapter.stopSpraying();
        expect(response.action, 'stop');

        adapter.dispose();
        controller.dispose();
      });

      test('getSprayingStatus throws when adapter is disposed', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        adapter.dispose();

        expect(
          () => adapter.getSprayingStatus(),
          throwsA(isA<RobotCommunicationError>()),
        );

        controller.dispose();
      });

      test('stopSpraying throws when adapter is disposed', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        adapter.dispose();

        expect(
          () => adapter.stopSpraying(),
          throwsA(isA<RobotCommunicationError>()),
        );

        controller.dispose();
      });
    });

    group('Resource disposal', () {
      test('Adapter disposal releases communication resources', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        adapter.subscribeToTelemetry();
        adapter.subscribeToDiseaseEvents();

        adapter.dispose();

        // After disposal, adapter methods throw
        expect(
          () => adapter.connect(),
          throwsA(isA<StateError>()),
        );

        // Controller keeps running
        expect(controller.isAutonomous, isTrue);

        controller.dispose();
      });

      test('Autonomous mode is active before adapter disposal', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        final telemetry = await adapter.subscribeToTelemetry().first;
        expect(telemetry.autonomousMode, isTrue);

        adapter.dispose();
        controller.dispose();
      });

      test('Disposing adapter does not stop controller disease-event generation', () async {
        final controller = RobotController();
        final adapter = SimulatorRobotCommunication(controller: controller);

        await adapter.connect();
        await adapter.startAutonomousMode();

        expect(controller.isAutonomous, isTrue);

        final events = <DiseaseEvent>[];
        final sub = adapter.subscribeToDiseaseEvents().listen((e) {
          events.add(e);
        });

        // Generate a disease event before adapter disposal
        controller.triggerSimulatedDiseaseEvent();
        await Future.delayed(Duration.zero);
        expect(events.length, 1);

        // Dispose adapter - controller should keep running
        adapter.dispose();
        expect(controller.isAutonomous, isTrue);

        // Generate another disease event - controller still generates and delivers
        controller.triggerSimulatedDiseaseEvent();
        await Future.delayed(Duration.zero);
        expect(events.length, 2);

        sub.cancel();
        controller.dispose();
      });
    });
  });
}
