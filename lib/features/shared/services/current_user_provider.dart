// lib/features/shared/services/current_user_provider.dart
import 'package:flutter/foundation.dart';

class CurrentUserProvider extends ChangeNotifier {
  String? _mongoUserId;

  String? get mongoUserId => _mongoUserId;

  bool get hasMongoUser => _mongoUserId != null && _mongoUserId!.isNotEmpty;

  void setMongoUserId(String? id) {
    _mongoUserId = (id != null && id.trim().isNotEmpty) ? id.trim() : null;
    notifyListeners();
  }

  void clear() {
    _mongoUserId = null;
    notifyListeners();
  }
}