// lib/features/workout/services/workout_api.dart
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
  /// [workoutCountOverride] forces the generator to a specific position in the
  /// program — pass the current program_day - 1 to regenerate the same workout.
  ///
  /// Returns the generated workout data as a Map, or null on failure.
  static Future<Map<String, dynamic>?> generateWorkout(
    Map<String, dynamic> userData, {
    int? workoutCountOverride,
  }) async {
    final url = Uri.parse('$kBaseUrl/workout/generate');

    final body = {
      ...userData,
      if (workoutCountOverride != null)
        'workout_count_override': workoutCountOverride,
    };

    try {
      final response = await http.post(
        url,
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode(body),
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

  /// Skip the current workout and generate the next one.
  ///
  /// [userData] must contain at minimum { "user_id": "..." } — passing the
  /// full map ensures the backend picks up duration and other preferences.
  /// [currentDay] is the 1-indexed program_day of the workout being skipped.
  static Future<Map<String, dynamic>?> skipWorkout(
    Map<String, dynamic> userData,
    int currentDay,
  ) async {
    try {
      final response = await http.post(
        Uri.parse('$kBaseUrl/workout/skip'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          ...userData,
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
  /// Fetches all exercises from the database.
  /// Optionally pass [muscleGroup] to filter results.
  static Future<List<Map<String, dynamic>>?> getExercises({
    String? muscleGroup,
  }) async {
    try {
      final uri = Uri.parse(
        muscleGroup != null
            ? '$kBaseUrl/exercises?muscle_group=$muscleGroup'
            : '$kBaseUrl/exercises',
      );

      final response = await http.get(uri);

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        if (data['status'] == 'success') {
          return List<Map<String, dynamic>>.from(data['exercises']);
        }
      }
      return null;
    } catch (e) {
      print('[API ERROR] getExercises failed: $e');
      return null;
    }
  }

/// Fetches workout analytics for a user

  static Future<Map<String, dynamic>?> getWorkoutAnalytics({
    required String userId,
  }) async {
    try {
      final response = await http.get(
        Uri.parse('$kBaseUrl/workout/analytics/$userId'),
        headers: {'Content-Type': 'application/json'},
      );
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body) as Map<String, dynamic>;
        if (data['status'] == 'success') {
          return data['analytics'] as Map<String, dynamic>;
        }
      }
      print('[API ERROR] Analytics failed ${response.statusCode}: ${response.body}');
      return null;
    } catch (e) {
      print('[API ERROR] Analytics request failed: $e');
      return null;
    }
  }

  static Future<Map<String, dynamic>?> getDashboardStats({
    required String userId,
  }) async {
    try {
      final response = await http.get(
        Uri.parse('$kBaseUrl/workout/dashboard-stats/$userId'),
        headers: {'Content-Type': 'application/json'},
      );
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body) as Map<String, dynamic>;
        if (data['status'] == 'success') {
          return data['dashboard_stats'] as Map<String, dynamic>;
        }
      }
    print('[API ERROR] Dashboard stats failed ${response.statusCode}: ${response.body}',);
    return null;
    } catch (e) {
      print('[API ERROR] Dashboard stats request failed: $e');
      return null;
    }
  }

  /// Fetch a single exercise enriched with user-specific recommended
  /// weight and rep prescription. Falls back to the raw [exerciseMap]
  /// if the call fails so the picker never blocks.
  static Future<Map<String, dynamic>> prescribeExercise(
    String userId,
    Map<String, dynamic> exerciseMap,
  ) async {
    final exerciseId =
        (exerciseMap['exercise_id'] ?? exerciseMap['_id'] ?? exerciseMap['id'])
            ?.toString();
    if (exerciseId == null || userId.isEmpty) return exerciseMap;

    try {
      final uri = Uri.parse(
        '$kBaseUrl/exercises/$exerciseId/prescribe?user_id=$userId',
      );
      final response = await http.get(uri);

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        if (data['status'] == 'success' && data['exercise'] != null) {
          return Map<String, dynamic>.from(data['exercise']);
        }
      }
      return exerciseMap;
    } catch (e) {
      print('[API ERROR] prescribeExercise failed: $e');
      return exerciseMap;
    }
  }
}