// lib/features/shared/services/user_api.dart
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../../shared/config/api_config.dart';


class UserApi {
  static Future<Map<String, dynamic>?> ensureUser({
    required String email,
    required String provider,
    String? providerUserId,
    String? displayName,
  }) async {
    final uri = Uri.parse('$kBaseUrl/users/ensure');

    final body = {
      "email": email,
      "provider": provider,
      "provider_user_id": providerUserId,
      "display_name": displayName,
      "timezone": "America/Los_Angeles",
      "units": "imperial",
    };

    final res = await http.post(
      uri,
      headers: {"Content-Type": "application/json"},
      body: jsonEncode(body),
    );

    if (res.statusCode < 200 || res.statusCode >= 300) {
      return null;
    }

    return jsonDecode(res.body) as Map<String, dynamic>;
  }
}