// lib/features/auth/login_screen.dart

import 'package:flutter/material.dart';
import 'package:firebase_ui_auth/firebase_ui_auth.dart' as fbsignup;
import 'package:firebase_ui_oauth_google/firebase_ui_oauth_google.dart' as fbgoogle;

class LoginScreen extends StatelessWidget {
  const LoginScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return fbsignup.SignInScreen(
      providers: [
        fbsignup.EmailAuthProvider(),
        fbgoogle.GoogleProvider(
          clientId: '1057684466800-9el5g5oq6vtv6ns08sqv4pr9ljsavsie.apps.googleusercontent.com',
        ),
      ],
      headerBuilder: (context, constraints, shrinkOffset) {
        return const Padding(
          padding: EdgeInsets.symmetric(vertical: 32.0),
          child: Text(
            'Welcome to Workout App!',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
          ),
        );
      },
    );
  }
}