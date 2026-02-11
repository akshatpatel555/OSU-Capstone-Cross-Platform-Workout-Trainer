import 'package:flutter/material.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:cloud_firestore/cloud_firestore.dart';

import 'login_screen.dart';
import '../home/home_shell.dart';
import '../survey/survey_page.dart';

class AuthWrapper extends StatelessWidget {
  const AuthWrapper({super.key});

  @override
  Widget build(BuildContext context) {
    return StreamBuilder<User?>(
      stream: FirebaseAuth.instance.authStateChanges(),
      builder: (context, authSnapshot) {
        // 🔄 Waiting for auth state
        if (authSnapshot.connectionState == ConnectionState.waiting) {
          return const Scaffold(
            body: Center(child: CircularProgressIndicator()),
          );
        }

        final user = authSnapshot.data;

        // 🔐 Not logged in
        if (user == null) {
          return const LoginScreen();
        }

        // ✅ Logged in → check survey completion from Firestore
        return FutureBuilder<DocumentSnapshot<Map<String, dynamic>>>(
          future: FirebaseFirestore.instance
              .collection('users')
              .doc(user.uid)
              .get(),
          builder: (context, surveySnapshot) {
            if (surveySnapshot.connectionState == ConnectionState.waiting) {
              return const Scaffold(
                body: Center(child: CircularProgressIndicator()),
              );
            }

            // ❌ No user document yet → survey not completed
            if (!surveySnapshot.hasData || !surveySnapshot.data!.exists) {
              // When the survey is presented as part of first-run, have it auto-navigate to dashboard on completion
              return SurveyPage(autoNavigateOnComplete: true);
            }

            final data = surveySnapshot.data!.data();
            final surveyCompleted = data?['surveyCompleted'] == true;

            // 🧭 Route based on completion
            return surveyCompleted
                ? HomeShell(key: homeShellKey)
                : SurveyPage(autoNavigateOnComplete: true);
          },
        );
      },
    );
  }
}