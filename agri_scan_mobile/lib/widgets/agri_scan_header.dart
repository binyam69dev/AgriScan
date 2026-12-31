import 'package:flutter/material.dart';
import 'package:agri_scan_mobile/screens/prediction_history_screen.dart';

/// AgriScan branded AppBar header used across all screens.
class AgriScanHeader extends StatelessWidget implements PreferredSizeWidget {
  const AgriScanHeader({super.key});

  @override
  Size get preferredSize => const Size.fromHeight(72);

  @override
  Widget build(BuildContext context) {
    return AppBar(
      title: const Row(
        children: [
          SizedBox(width: 8),
          Text('AgriScan', style: TextStyle(fontWeight: FontWeight.bold)),
        ],
      ),
      actions: [
        IconButton(
          icon: const Icon(Icons.notifications_outlined),
          onPressed: () {
            Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => const PredictionHistoryScreen(),
              ),
            );
          },
          tooltip: 'Notifications',
        ),
        const SizedBox(width: 8),
      ],
    );
  }
}
