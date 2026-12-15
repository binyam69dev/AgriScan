/// Small, dependency-free formatting helpers used across the UI.
library;

const List<String> _months = <String>[
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
];

/// `2.4 s` / `840 ms` style latency label.
String formatLatency(Duration? latency) {
  if (latency == null) {
    return '—';
  }
  final int ms = latency.inMilliseconds;
  if (ms < 1000) {
    return '$ms ms';
  }
  return '${(ms / 1000).toStringAsFixed(1)} s';
}

/// `14 Dec 2026 · 09:41` style timestamp.
String formatTimestamp(DateTime? time) {
  if (time == null) {
    return '—';
  }
  final DateTime local = time.toLocal();
  final String hour = local.hour.toString().padLeft(2, '0');
  final String minute = local.minute.toString().padLeft(2, '0');
  return '${local.day} ${_months[local.month - 1]} ${local.year} · $hour:$minute';
}

/// `just now`, `5 min ago`, `3 h ago`, `2 d ago`.
String formatRelativeTime(DateTime? time) {
  if (time == null) {
    return 'never';
  }
  final Duration diff = DateTime.now().difference(time);
  if (diff.inSeconds < 45) {
    return 'just now';
  }
  if (diff.inMinutes < 60) {
    return '${diff.inMinutes} min ago';
  }
  if (diff.inHours < 24) {
    return '${diff.inHours} h ago';
  }
  return '${diff.inDays} d ago';
}
