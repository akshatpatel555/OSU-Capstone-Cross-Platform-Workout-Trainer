// lib/features/shared/services/workout_provider.dart
import 'package:flutter/foundation.dart';

class WorkoutProvider extends ChangeNotifier {
  Map<String, dynamic>? _currentWorkout;
  
  Map<String, dynamic>? get currentWorkout => _currentWorkout;
  
  List<dynamic> get exercises => 
      _currentWorkout?['workout']?['exercises'] ?? [];
  
  void setWorkout(Map<String, dynamic> workout) {
    _currentWorkout = workout;
    notifyListeners();
  }
  
  void clearWorkout() {
    _currentWorkout = null;
    notifyListeners();
  }
}