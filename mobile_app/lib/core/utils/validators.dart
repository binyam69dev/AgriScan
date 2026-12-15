/// Removes a scheme, path, whitespace and trailing slashes from a host input so
/// that users can paste `http://192.168.1.5:5000/` and still get a valid host.
///
/// Scheme and port are handled separately by [AppSettings], which is why they
/// are stripped here.
String normalizeHost(String raw) {
  String value = raw.trim();
  if (value.isEmpty) {
    return '';
  }

  final int schemeIndex = value.indexOf('://');
  if (schemeIndex >= 0) {
    value = value.substring(schemeIndex + 3);
  }

  final int slashIndex = value.indexOf('/');
  if (slashIndex >= 0) {
    value = value.substring(0, slashIndex);
  }

  // Drop an inline port if the user pasted "host:5000".
  if (value.contains(':')) {
    value = value.split(':').first;
  }

  return value.trim();
}

/// Validates a server host (IPv4 address or hostname).
String? validateHost(String? value) {
  final String host = normalizeHost(value ?? '');
  if (host.isEmpty) {
    return 'Enter your laptop\'s IP address, e.g. 192.168.1.10';
  }
  if (host.contains(' ')) {
    return 'Host cannot contain spaces.';
  }
  final RegExp pattern = RegExp(r'^[a-zA-Z0-9]([a-zA-Z0-9\-.]*[a-zA-Z0-9])?$');
  if (!pattern.hasMatch(host)) {
    return 'Use an IP address or hostname, without http:// or a path.';
  }
  return null;
}

/// Validates a TCP port in the 1-65535 range.
String? validatePort(String? value) {
  final String text = (value ?? '').trim();
  if (text.isEmpty) {
    return 'Enter the port your Flask server uses.';
  }
  final int? port = int.tryParse(text);
  if (port == null) {
    return 'Port must be a number.';
  }
  if (port < 1 || port > 65535) {
    return 'Port must be between 1 and 65535.';
  }
  return null;
}
