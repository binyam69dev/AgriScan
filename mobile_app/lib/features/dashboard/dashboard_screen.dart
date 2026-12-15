import "package:material_ui/material_ui.dart";

/// Dashboard — overview of the farm, robot and recent detections.
///
/// A polished, professional agricultural monitoring dashboard for AgriScan.
/// Uses mock data only; no backend requests or real robot communication.
class DashboardScreen extends StatelessWidget {
  const DashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    // Mock data for the dashboard
    final int totalDetections = 47;
    final int healthyCount = 38;
    final int diseasedCount = 8;
    final int uncertainCount = 1;

    // Mathematical consistency check: 38 + 8 + 1 = 47
    assert(healthyCount + diseasedCount + uncertainCount == totalDetections);

    // Recent detections mock data
    final recentDetections = [
      {
        "disease": "Healthy",
        "confidence": "92%",
        "date": "14 Dec 2026 · 09:41",
        "status": "healthy",
      },
      {
        "disease": "Diseased (Leaf Spot)",
        "confidence": "87%",
        "date": "13 Dec 2026 · 14:20",
        "status": "diseased",
      },
      {
        "disease": "Uncertain",
        "confidence": "65%",
        "date": "12 Dec 2026 · 08:10",
        "status": "uncertain",
      },
      {
        "disease": "Healthy",
        "confidence": "95%",
        "date": "11 Dec 2026 · 16:35",
        "status": "healthy",
      },
    ];

    // Robot status mock data
    final robotStatus = {
      "connected": true,
      "battery": 85,
      "lastCommunication": "14 Dec 2026 · 10:15",
    };

    return Scaffold(
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        title: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            Text(
              "AGRISCAN",
              style: const TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w700,
                letterSpacing: 2.0,
                color: Colors.green,
              ),
            ),
            const SizedBox(height: 2),
            Text(
              "Welcome back, farmer!",
              style: const TextStyle(
                fontSize: 12,
                color: Colors.grey,
              ),
            ),
            const SizedBox(height: 1),
            Text(
              "${DateTime.now().day} ${_months[DateTime.now().month - 1]} ${DateTime.now().year}",
              style: const TextStyle(
                fontSize: 10,
                color: Colors.grey,
              ),
            ),
          ],
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            // --- Overview statistics ---
            _buildOverviewStats(context, totalDetections, healthyCount, diseasedCount, uncertainCount),

            const SizedBox(height: 12),

            // --- Recent detection activity ---
            _buildRecentDetections(context, recentDetections),

            const SizedBox(height: 12),

            // --- Robot status ---
            _buildRobotStatus(context, robotStatus),

            const SizedBox(height: 12),

            // --- Detection summary chart ---
            _buildDetectionSummary(healthyCount, diseasedCount),
          ],
        ),
      ),
    );
  }

  Widget _buildOverviewStats(
    BuildContext context,
    int totalDetections,
    int healthyCount,
    int diseasedCount,
    int uncertainCount,
  ) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            Text(
              "Overview",
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            // Use Row with Expanded children instead of Wrap + Expanded
            // flex: 1 each gives equal width, fits within 288px constraint
            Row(
              children: <Widget>[
                // Total Detections Card
                Expanded(
                  child: Card(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: <Widget>[
                        Text(
                          totalDetections.toString(),
                          style: const TextStyle(
                            fontSize: 24,
                            fontWeight: FontWeight.w700,
                            color: Colors.green,
                          ),
                        ),
                        const Text("Total Detections"),
                      ],
                    ),
                  ),
                ),
                const SizedBox(width: 4),
                // Healthy Leaves Card
                Expanded(
                  child: Card(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: <Widget>[
                        Text(
                          healthyCount.toString(),
                          style: TextStyle(
                            fontSize: 24,
                            fontWeight: FontWeight.w700,
                            color: Colors.green,
                          ),
                        ),
                        const Text("Healthy Leaves"),
                      ],
                    ),
                  ),
                ),
                const SizedBox(width: 4),
                // Diseased Leaves Card
                Expanded(
                  child: Card(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: <Widget>[
                        Text(
                          diseasedCount.toString(),
                          style: TextStyle(
                            fontSize: 24,
                            fontWeight: FontWeight.w700,
                            color: Colors.red,
                          ),
                        ),
                        const Text("Diseased Leaves"),
                      ],
                    ),
                  ),
                ),
              ],
            ),
            // Uncertain Detections Card (full width, below the row)
            Card(
              margin: const EdgeInsets.only(top: 8),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: <Widget>[
                  Text(
                    uncertainCount.toString(),
                    style: TextStyle(
                      fontSize: 24,
                      fontWeight: FontWeight.w700,
                      color: Colors.orange,
                    ),
                  ),
                  const Text("Uncertain Detections"),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildRecentDetections(
    BuildContext context,
    List<dynamic> recentDetections,
  ) {
    return Card(
      margin: const EdgeInsets.only(bottom: 20),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            Text(
              "Recent Detection Activity",
              style: Theme.of(context).textTheme.titleMedium,
            ),
            ListView.builder(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: recentDetections.length,
              itemBuilder: (context, index) {
                final detection = recentDetections[index];
                return Card(
                  margin: const EdgeInsets.only(bottom: 8),
                  child: Padding(
                    padding: const EdgeInsets.all(10),
                    child: Row(
                      children: <Widget>[
                        // Status indicator dot - fixed size
                        Container(
                          width: 6,
                          height: 6,
                          decoration: BoxDecoration(
                            color: _statusColor(detection["status"] as String),
                            borderRadius: BorderRadius.circular(3),
                          ),
                        ),
                        const SizedBox(width: 8),
                        // Detection info - use Flexible for text that wraps
                        Flexible(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: <Widget>[
                              Text(
                                detection["disease"] as String,
                                style: const TextStyle(
                                  fontSize: 14,
                                  fontWeight: FontWeight.w500,
                                  overflow: TextOverflow.ellipsis,
                                ),
                                maxLines: 1,
                              ),
                              const SizedBox(height: 1),
                              Text(
                                "Confidence: ${detection["confidence"]}",
                                style: const TextStyle(
                                  fontSize: 12,
                                  color: Colors.grey,
                                  overflow: TextOverflow.ellipsis,
                                ),
                                maxLines: 1,
                              ),
                              const SizedBox(height: 1),
                              Text(
                                "Date: ${detection["date"]}",
                                style: const TextStyle(
                                  fontSize: 10,
                                  color: Colors.grey,
                                  overflow: TextOverflow.ellipsis,
                                ),
                                maxLines: 1,
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildRobotStatus(
    BuildContext context,
    Map<String, dynamic> robotStatus,
  ) {
    bool connected = robotStatus["connected"] as bool;
    Color statusColor = connected ? Colors.green : Colors.red;
    String statusText = connected ? "Connected" : "Disconnected";

    return Card(
      margin: const EdgeInsets.only(bottom: 20),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Row(
          children: <Widget>[
            // Robot icon + connected status - fixed size
            Container(
              width: 30,
              height: 30,
              decoration: BoxDecoration(
                color: statusColor,
                borderRadius: BorderRadius.circular(6),
              ),
              child: const Icon(
                Icons.devices,
                size: 18,
                color: Colors.white,
              ),
            ),
            const SizedBox(width: 8),
            // Status + battery + last communication in a constrained column
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  Row(
                    children: <Widget>[
                      Text(
                        statusText,
                        style: const TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                      const SizedBox(width: 4),
                    ],
                  ),
                  const SizedBox(height: 6),
                  // Battery level - use Row with Flexible
                  Row(
                    children: <Widget>[
                      const Icon(Icons.battery_full, size: 14, color: Colors.grey),
                      const SizedBox(width: 3),
                      const Text(
                        "Battery: ",
                        style: TextStyle(
                          fontSize: 12,
                          color: Colors.grey,
                        ),
                      ),
                      Flexible(
                        child: Text(
                          "${robotStatus["battery"]}%",
                          style: const TextStyle(
                            fontSize: 12,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  // Last communication
                  Row(
                    children: <Widget>[
                      const Icon(Icons.access_time, size: 14, color: Colors.grey),
                      const SizedBox(width: 3),
                      const Text(
                        "Last: ",
                        style: TextStyle(
                          fontSize: 12,
                          color: Colors.grey,
                        ),
                      ),
                      Flexible(
                        child: Text(
                          "${robotStatus["lastCommunication"]}",
                          style: const TextStyle(
                            fontSize: 12,
                            color: Colors.grey,
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDetectionSummary(int healthyCount, int diseasedCount) {
    return Card(
      margin: const EdgeInsets.only(bottom: 20),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Row(
          children: <Widget>[
            // Healthy bar - use Expanded with flex proportional to count
            // Use flex: healthyCount but cap the visual impact by using smaller effective flex
            Expanded(
              flex: healthyCount > 0 ? healthyCount : 1,
              child: Container(
                height: 20,
                decoration: const BoxDecoration(
                  color: Colors.green,
                  borderRadius: BorderRadius.only(
                    topLeft: Radius.circular(6),
                    bottomLeft: Radius.circular(6),
                  ),
                ),
              ),
            ),
            // Diseased bar
            Expanded(
              flex: diseasedCount > 0 ? diseasedCount : 1,
              child: Container(
                height: 20,
                decoration: const BoxDecoration(
                  color: Colors.red,
                  borderRadius: BorderRadius.only(
                    topRight: Radius.circular(6),
                    bottomRight: Radius.circular(6),
                  ),
                ),
              ),
            ),
            // Labels - use Flexible with small flex so it doesn't steal too much width
            Flexible(
              flex: 1,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  Text(
                    "Healthy: $healthyCount",
                    style: const TextStyle(
                      fontSize: 12,
                      color: Colors.green,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    "Diseased: $diseasedCount",
                    style: TextStyle(
                      fontSize: 12,
                      color: Colors.red,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Color _statusColor(String status) {
    if (status == "healthy") {
      return Colors.green;
    }
    if (status == "diseased") {
      return Colors.red;
    }
    if (status == "uncertain") {
      return Colors.orange;
    }
    return Colors.grey;
  }

  static final List<String> _months = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
  ];
}