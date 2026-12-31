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
class NotificationService {
  static const int _predictionNotificationId = 1001;

  final FlutterLocalNotificationsPlugin _flutterLocalNotificationsPlugin =
      FlutterLocalNotificationsPlugin();

  bool _initialized = false;
  bool _notificationsEnabled = true;

  /// Initializes the notification service.
  ///
  /// Must be called before [showPredictionNotification].
  /// On Android, this creates the notification channel but does not
  /// request the POST_NOTIFICATIONS permission - that must be done
  /// separately via [requestNotificationPermission].
  Future<void> initialize() async {
    if (_initialized) return;

    const androidSettings = AndroidInitializationSettings(
      '@mipmap/ic_launcher',
    );

    const initializationSettings = InitializationSettings(
      android: androidSettings,
    );

    try {
      await _flutterLocalNotificationsPlugin.initialize(initializationSettings);
      _initialized = true;
    } on Object {
      // Initialization failure is non-fatal - notifications will be skipped
      _initialized = false;
      _notificationsEnabled = false;
    }
  }

  /// Checks whether notifications are likely available.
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

  /// Shows a local notification with the actual prediction label and confidence.
  ///
  /// Notification failure is non-fatal - this method never throws.
  /// If notifications are not available (permission denied, platform
  /// limitations, etc.), the method silently succeeds.
  Future<void> showPredictionNotification({
    required String label,
    required double? confidence,
  }) async {
    try {
      if (!_initialized) {
        await initialize();
      }

      if (!_notificationsEnabled) return;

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

      await _flutterLocalNotificationsPlugin.show(
        _predictionNotificationId,
        'Prediction Complete',
        '$label$confidenceText',
        details,
      );
    } on Object {
      // Notification failure is non-fatal - prediction success is unaffected
      // This includes permission denied errors on Android 13+
      _notificationsEnabled = false;
    }
  }

  /// Returns whether the notification service is initialized and enabled.
  bool get isEnabled => _initialized && _notificationsEnabled;
}
