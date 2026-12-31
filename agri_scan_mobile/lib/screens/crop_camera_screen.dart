import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:agri_scan_mobile/theme.dart';
import 'package:agri_scan_mobile/widgets/agri_scan_header.dart';
import 'package:agri_scan_mobile/services/api_service.dart';
import 'package:agri_scan_mobile/models/prediction_response.dart';
import 'package:agri_scan_mobile/services/history_service.dart';
import 'package:agri_scan_mobile/services/notification_service.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';
import 'package:agri_scan_mobile/screens/prediction_results_screen.dart';

/// Crop Camera screen — Phase 5.
///
/// Provides camera capture and gallery selection for crop images.
/// The selected image is displayed in a preview and can be submitted
/// to the AgriScan AI prediction API via ApiService.
///
/// Successful predictions are saved to local history (Phase 6) and a
/// local notification is shown.
class CropCameraScreen extends StatefulWidget {
  final RobotCommunicationInterface robotCommunication;

  const CropCameraScreen({
    super.key,
    required this.robotCommunication,
  });

  @override
  State<CropCameraScreen> createState() => _CropCameraScreenState();
}

class _CropCameraScreenState extends State<CropCameraScreen> {
  File? _selectedImage;
  bool _isSubmitting = false;
  String? _errorMessage;

  final ImagePicker _picker = ImagePicker();
  final NotificationService _notificationService = NotificationService.instance;

  HistoryService? _historyService;

  bool _isCapturing = false;
  StreamSubscription<RobotTelemetry>? _telemetrySubscription;
  RobotTelemetry? _telemetry;

  @override
  void initState() {
    super.initState();
    _initHistoryService();
    widget.robotCommunication.connect();
    _telemetrySubscription = widget.robotCommunication.subscribeToTelemetry().listen(
      (telemetry) {
        if (!mounted) return;
        setState(() {
          _telemetry = telemetry;
        });
      },
    );
  }

  @override
  void dispose() {
    _telemetrySubscription?.cancel();
    super.dispose();
  }

  Future<void> _initHistoryService() async {
    final prefs = await SharedPreferences.getInstance();
    if (!mounted) return;
    setState(() {
      _historyService = HistoryService(prefs);
    });
  }

  Future<void> _pickImage(ImageSource source) async {
    setState(() {
      _errorMessage = null;
      _selectedImage = null;
    });

    try {
      final pickedFile = await _picker.pickImage(
        source: source,
        imageQuality: 80,
        maxWidth: 1024,
      );

      if (pickedFile == null) {
        // User cancelled selection — not an error
        return;
      }

      setState(() {
        _selectedImage = File(pickedFile.path);
      });
    } on Exception catch (e) {
      setState(() {
        _errorMessage =
            'Failed to access ${source == ImageSource.camera ? 'camera' : 'gallery'}: $e';
      });
    }
  }

  Future<void> _submitPrediction() async {
    if (_selectedImage == null) return;

    setState(() {
      _isSubmitting = true;
      _errorMessage = null;
    });

    final service = ApiService();
    final result = await service.predictImage(_selectedImage!);
    service.dispose();

    if (!mounted) return;
    setState(() {
      _isSubmitting = false;
    });

    if (result is ApiSuccess<PredictionResponse>) {
      final prediction = result.data;

      // Save to local history (Phase 6) — non-fatal if it fails
      if (_historyService != null) {
        await _historyService!.savePrediction(
          label: prediction.label ?? 'Unknown',
          confidence: prediction.confidence,
          provider: prediction.provider,
          isUncertain: prediction.isUncertain,
          imageFile: _selectedImage,
          source: 'manual',
        );
      }

      // Show local notification (Phase 6) — non-fatal if it fails
      await _notificationService.showPredictionNotification(
        label: prediction.label ?? 'Unknown',
        confidence: prediction.confidence,
        provider: prediction.provider,
        isUncertain: prediction.isUncertain,
        imagePath: _selectedImage?.path,
        timestamp: DateTime.now(),
      );

      if (!mounted) return;
      Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) => PredictionResultsScreen(
            prediction: prediction,
          ),
        ),
      );
    } else {
      final failure = result as ApiFailure;
      if (!mounted) return;
      setState(() {
        _errorMessage = failure.message;
      });
    }
  }

  /// Capture a simulated image and submit it to the prediction API.
  ///
  /// Uses the simulator's fixed test fixture image, submits it to the
  /// prediction API, and handles the result identically to manual capture.
  /// The simulator connection is established once and reused across
  /// captures; it is torn down only when the screen is disposed.
  Future<void> _submitSimulatedPrediction() async {
    if (_isCapturing) return;

    _isCapturing = true;
    setState(() {
      _isSubmitting = true;
      _errorMessage = null;
    });

    final simulator = widget.robotCommunication;
    final wasConnected = await simulator.isConnected();
    if (!wasConnected) {
      await simulator.connect();
    }

    ImageCaptureResult? captureResult;
    try {
      captureResult = await simulator.requestCameraCapture();
    } catch (e) {
      if (!mounted) return;
      _isCapturing = false;
      setState(() {
        _isSubmitting = false;
        _errorMessage = e.toString();
      });
      return;
    }

    final bytes = base64Decode(captureResult.imageData);
    final tempFile = File(
      '${Directory.systemTemp.path}/agri_scan_simulated_${DateTime.now().millisecondsSinceEpoch}.png',
    );
    await tempFile.writeAsBytes(bytes);

    final service = ApiService();
    try {
      final result = await service.predictImage(tempFile);

      if (!mounted) return;
      setState(() {
        _isSubmitting = false;
        _isCapturing = false;
      });

      if (result is ApiSuccess<PredictionResponse>) {
        final prediction = result.data;

        // Save to local history (Phase 6) — non-fatal if it fails
        if (_historyService != null) {
          await _historyService!.savePrediction(
            label: prediction.label ?? 'Unknown',
            confidence: prediction.confidence,
            provider: prediction.provider,
            isUncertain: prediction.isUncertain,
            imageFile: tempFile,
            source: 'robot',
          );
        }

        // Show local notification (Phase 6) — non-fatal if it fails
        await _notificationService.showPredictionNotification(
          label: prediction.label ?? 'Unknown',
          confidence: prediction.confidence,
          provider: prediction.provider,
          isUncertain: prediction.isUncertain,
          imagePath: tempFile.path,
          timestamp: DateTime.now(),
        );

        if (!mounted) return;
        Navigator.of(context).push(
          MaterialPageRoute(
            builder: (_) => PredictionResultsScreen(
              prediction: prediction,
            ),
          ),
        );
      } else {
        if (!mounted) return;
        _isCapturing = false;
        final failure = result as ApiFailure;
        setState(() {
          _errorMessage = failure.message;
        });
      }
    } finally {
      try {
        await tempFile.delete();
      } catch (_) {
        // Cleanup failure must not mask the original result or exception.
      }
      service.dispose();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: const AgriScanHeader(),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Crop Camera',
              style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
                color: agriScanPrimaryGreen,
              ),
            ),
            const SizedBox(height: 16),
            const Text(
              'Capture or select a crop image for AI prediction.',
              style: TextStyle(
                fontSize: 14,
                color: agriScanDarkGreen,
              ),
            ),
            const SizedBox(height: 24),
            if (_errorMessage != null) ...[
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.red.withOpacity(0.1),
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: Colors.red.withOpacity(0.5)),
                ),
                child: Text(
                  _errorMessage!,
                  style: const TextStyle(
                    fontSize: 12,
                    color: Colors.red,
                  ),
                ),
              ),
              const SizedBox(height: 16),
            ],
            if (_selectedImage != null) ...[
              Container(
                height: 240,
                width: double.infinity,
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: agriScanAccentGreen.withOpacity(0.3)),
                ),
                child: Stack(
                  children: [
                    ClipRRect(
                      borderRadius: BorderRadius.circular(12),
                      child: Image.file(
                        _selectedImage!,
                        fit: BoxFit.cover,
                        width: double.infinity,
                        height: 240,
                      ),
                    ),
                    Positioned(
                      top: 12,
                      right: 12,
                      child: IconButton(
                        icon: const Icon(Icons.delete, color: Colors.red),
                        onPressed: () {
                          setState(() {
                            _selectedImage = null;
                            _errorMessage = null;
                          });
                        },
                        tooltip: 'Remove image',
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 16),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: _isSubmitting ? null : () => _pickImage(ImageSource.camera),
                      icon: const Icon(Icons.camera_alt),
                      label: const Text('Retake'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: agriScanPrimaryGreen,
                        side: const BorderSide(color: agriScanPrimaryGreen),
                        padding: const EdgeInsets.symmetric(vertical: 16),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed:
                          _isSubmitting ? null : () => _pickImage(ImageSource.gallery),
                      icon: const Icon(Icons.photo_library),
                      label: const Text('Choose from Gallery'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: agriScanPrimaryGreen,
                        side: const BorderSide(color: agriScanPrimaryGreen),
                        padding: const EdgeInsets.symmetric(vertical: 16),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton.icon(
                  onPressed: _isSubmitting ? null : _submitSimulatedPrediction,
                  icon: _isSubmitting
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.send),
                  label: Text(
                    _isSubmitting ? 'Submitting...' : 'Get Prediction',
                  ),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: agriScanPrimaryGreen,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 16),
                  ),
                ),
              ),
            ] else ...[
              Column(
                children: [
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton.icon(
                      onPressed:
                          _isSubmitting ? null : () => _pickImage(ImageSource.camera),
                      icon: const Icon(Icons.camera_alt),
                      label: const Text('Take Photo'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: agriScanPrimaryGreen,
                        side: const BorderSide(color: agriScanPrimaryGreen),
                        padding: const EdgeInsets.symmetric(vertical: 16),
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton.icon(
                      onPressed:
                          _isSubmitting ? null : () => _pickImage(ImageSource.gallery),
                      icon: const Icon(Icons.photo_library),
                      label: const Text('Choose from Gallery'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: agriScanPrimaryGreen,
                        side: const BorderSide(color: agriScanPrimaryGreen),
                        padding: const EdgeInsets.symmetric(vertical: 16),
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton.icon(
                      onPressed: _isSubmitting ? null : _submitSimulatedPrediction,
                      icon: const Icon(Icons.sim_card),
                      label: const Text('Simulated Capture'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: agriScanPrimaryGreen,
                        side: const BorderSide(color: agriScanPrimaryGreen),
                        padding: const EdgeInsets.symmetric(vertical: 16),
                      ),
                    ),
                  ),
                ],
              ),
            ],
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }
}