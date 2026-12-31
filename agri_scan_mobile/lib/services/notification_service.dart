import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';

/// Service for showing local notifications after successful predictions.
///
/// Notifications are best-effort - if permission is denied or the platform
/// does not support them, the prediction result is still considered valid.
///
/// On Android 13+ (API level 33+), the `POST_NOTIFICATIONS` permission is
/// required at runtime. The permission is declared in AndroidManifest.xml,
/// but must be granted by the user. This service checks permission status
/// and degrades gracefully when notifications are not available.
///
/// Uses a singleton instance so that notification state (channel, permission,
/// initialization) is shared across the application. Each notification is
/// assigned a unique ID so that multiple predictions do not overwrite each
/// other. Notifications carry a JSON payload that can be used to navigate
/// to the relevant prediction result when tapped.
class NotificationService {
  static final NotificationService instance = NotificationService._internal();

  NotificationService._internal();

  /// Navigator key exposed so that notification taps can navigate from
  /// any app state, including cold-start from a notification.
  static final GlobalKey<NavigatorState> navigatorKey = GlobalKey<NavigatorState>();

  static const int _baseNotificationId = 1000;
  int _nextNotificationId = _baseNotificationId;

  final FlutterLocalNotificationsPlugin _flutterLocalNotificationsPlugin =
      FlutterLocalNotificationsPlugin();

  bool _initialized = false;
  bool _notificationsEnabled = true;

  void Function(String? payload)? _onNotificationTap;

  String? _initialNotificationPayload;

  /// Initializes the notification service.
  ///
  /// Must be called before [showPredictionNotification].
  /// On Android, this creates the notification channel but does not
  /// request the POST_NOTIFICATIONS permission - that must be done
  /// separately via [requestNotificationPermission].
  ///
  /// Never throws - catches [Object].
  Future<void> initialize() async {
    if (_initialized) return;

    const androidSettings = AndroidInitializationSettings(
      '@mipmap/ic_launcher',
    );

    const initializationSettings = InitializationSettings(
      android: androidSettings,
    );

    try {
      await _flutterLocalNotificationsPlugin.initialize(
        initializationSettings,
        onDidReceiveNotificationResponse: _handleNotificationTap,
      );
      _initialized = true;
    } on Object {
      // Initialization failure is non-fatal - notifications will be skipped
      _initialized = false;
      _notificationsEnabled = false;
    }

    // If the app was launched from a notification, capture the payload
    // so it can be delivered once a tap handler is registered.
    try {
      final details =
          await _flutterLocalNotificationsPlugin.getNotificationAppLaunchDetails();
      if (details?.didNotificationLaunchApp ?? false) {
        _initialNotificationPayload = details?.notificationResponse?.payload;
      }
    } on Object {
      // Ignore errors reading launch details
    }
  }

  /// Registers a callback invoked when a notification is tapped.
  ///
  /// If the app was launched from a notification before this handler was
  /// set, the captured payload is delivered immediately.
  void setOnNotificationTap(void Function(String? payload)? handler) {
    _onNotificationTap = handler;
    if (_initialNotificationPayload != null) {
      final payload = _initialNotificationPayload;
      _initialNotificationPayload = null;
      handler?.call(payload);
    }
  }

  /// Returns whether notifications are likely available.
  ///
  /// Returns true if the notification service has been initialized
  /// successfully. On Android 13+, even if initialized, the user may
  /// still need to grant the POST_NOTIFICATIONS permission in app
  /// settings for notifications to actually appear.
  Future<bool> checkNotificationPermissions() async {
    if (!_initialized) {
      await initialize();
    }
    return _initialized && _notificationsEnabled;
  }

  /// Returns whether the notification service is initialized and enabled.
  bool get isEnabled => _initialized && _notificationsEnabled;

  /// Shows a local notification with the actual prediction label and confidence.
  ///
  /// Each call receives a unique notification ID so that multiple predictions
  /// do not overwrite each other. A JSON payload containing the prediction
  /// data is attached so that tapping the notification can navigate to the
  /// relevant result.
  ///
  /// Notification failure is non-fatal - this method never throws.
  /// If notifications are not available (permission denied, platform
  /// limitations, etc.), the method silently succeeds.
  Future<void> showPredictionNotification({
    required String label,
    required double? confidence,
    String? provider,
    bool? isUncertain,
    String? imagePath,
    DateTime? timestamp,
  }) async {
    try {
      if (!_initialized) {
        await initialize();
      }

      if (!_notificationsEnabled) return;

      final id = _nextNotificationId++;

      const androidDetails = AndroidNotificationDetails(
        'agri_scan_prediction_channel',
        'AgriScan Predictions',
        channelDescription: 'Notifications for completed crop predictions',
        importance: Importance.high,
        priority: Priority.high,
        showWhen: true,
      );

      const details = NotificationDetails(
        android: androidDetails,
      );

      final confidenceText = confidence != null
          ? ' (${(confidence * 100).toStringAsFixed(1)}% confidence)'
          : '';

      final payload = jsonEncode({
        'label': label,
        'confidence': confidence,
        'provider': provider,
        'is_uncertain': isUncertain,
        'image_path': imagePath,
        'timestamp': timestamp?.toIso8601String(),
      });

      await _flutterLocalNotificationsPlugin.show(
        id,
        'Prediction Complete',
        '$label$confidenceText',
        details,
        payload: payload,
      );
    } on Object {
      // Notification failure is non-fatal - prediction success is unaffected
      // This includes permission denied errors on Android 13+
      _notificationsEnabled = false;
    }
  }

  /// Internal handler for notification tap events.
  ///
  /// Delivers the notification payload to the registered tap handler.
  void _handleNotificationTap(NotificationResponse? response) {
    if (response == null) return;
    _onNotificationTap?.call(response.payload);
  }
}
