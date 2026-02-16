// lib/app/app.dart

import 'package:flutter/material.dart';
import '../features/auth/auth_wrapper.dart';
import 'theme.dart';

class App extends StatelessWidget {
  const App({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Workout App Prototype',
      theme: buildAppTheme(),
      home: const AuthWrapper(),
    );
  }
}
