// lib/features/shared/services/workout_api.dart
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:personal_trainer_app/features/shared/config/api_config.dart'; 

/// Service class for communicating with the Python FastAPI backend.
/// Handles all HTTP requests related to workout generation.
class WorkoutApiService {
  /// Generate a workout based on user data.
  /// 
  /// [userData] should contain:
  /// - user_id, name, experience_level, goals, workout_location,
  /// - duration, cardio_preference, days_per_week, program_id
  /// 
  /// Returns the generated workout data as a Map, or null on failure.
  static Future<Map<String, dynamic>?> generateWorkout(Map<String, dynamic> userData) async {
    final url = Uri.parse('$kBaseUrl/workout/generate');
    
    try {
      final response = await http.post(
        url,
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode(userData),
      );
      
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        print('[API] Workout generated successfully');
        return data;
      } else {
        print('[API ERROR] Status ${response.statusCode}: ${response.body}');
        return null;
      }
    } catch (e) {
      print('[API ERROR] Failed to connect: $e');
      return null;
    }
  }
  
  /// Check if the backend is reachable.
  static Future<bool> healthCheck() async {
    final url = Uri.parse('$kBaseUrl/health');
    
    try {
      final response = await http.get(url);
      return response.statusCode == 200;
    } catch (e) {
      print('[API] Health check failed: $e');
      return false;
    }
  }

  static Future<Map<String, dynamic>?> skipWorkout(String userId, int currentDay) async {
    try {
      final response = await http.post(
        Uri.parse('$kBaseUrl/workout/skip'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'user_id': userId,
          'current_day': currentDay,
        }),
      );

      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      }
      return null;
    } catch (e) {
      print('[API ERROR] Skip workout failed: $e');
      return null;
    }
  }

  static Future<Map<String, dynamic>?> completeWorkout({
    required String userId,
    required Map<String, dynamic> workoutPayload,
  }) async {
    try {
      final response = await http.post(
        Uri.parse('$kBaseUrl/workout/complete'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'user_id': userId,
          'workout': workoutPayload,
        }),
      );

      if (response.statusCode == 200) {
        return jsonDecode(response.body) as Map<String, dynamic>;
      }

      print('[API ERROR] Complete workout failed ${response.statusCode}: ${response.body}');
      return null;
    } catch (e) {
      print('[API ERROR] Complete workout failed: $e');
      return null;
    }
  }

}

