// lib/features/auth/auth_wrapper.dart

import 'package:flutter/material.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:provider/provider.dart';

import 'login_screen.dart';
import '../home/home_shell.dart';
import '../survey/survey_page.dart';

import '../shared/services/current_user_provider.dart';
import '../shared/services/user_api.dart';

class AuthWrapper extends StatelessWidget {
  const AuthWrapper({super.key});

  Future<void> _ensureMongoUser(BuildContext context, User user) async {
    final email = user.email;
    if (email == null || email.trim().isEmpty) return;

    // Firebase provider ids look like: "google.com", "password", etc.
    final providerId =
        user.providerData.isNotEmpty ? user.providerData.first.providerId : 'password';
    final provider = (providerId == 'google.com') ? 'google' : 'email';
    final providerUserId = user.providerData.isNotEmpty ? user.providerData.first.uid : null;

    final res = await UserApi.ensureUser(
      email: email,
      provider: provider,
      providerUserId: providerUserId,
      displayName: user.displayName,
    );

    if (res == null) return;

    final userObj = res['user'];
    if (userObj is! Map<String, dynamic>) return;

    final mongoId = (userObj['_id'] ?? userObj['id'])?.toString();
    if (mongoId == null || mongoId.isEmpty) return;

    // Store in Provider for this session
    context.read<CurrentUserProvider>().setMongoUserId(mongoId);

    // Persist in Firestore (handy for debugging + rehydration later)
    await FirebaseFirestore.instance.collection('users').doc(user.uid).set(
      {'mongoUserId': mongoId},
      SetOptions(merge: true),
    );
  }

  @override
  Widget build(BuildContext context) {
    return StreamBuilder<User?>(
      stream: FirebaseAuth.instance.authStateChanges(),
      builder: (context, authSnapshot) {
        if (authSnapshot.connectionState == ConnectionState.waiting) {
          return const Scaffold(
            body: Center(child: CircularProgressIndicator()),
          );
        }

        final user = authSnapshot.data;

        // Not logged in
        if (user == null) {
          return const LoginScreen();
        }

        // Logged in → ensure Mongo user exists → then do existing Firestore survey gating
        return FutureBuilder<void>(
          future: _ensureMongoUser(context, user),
          builder: (context, ensureSnapshot) {
            if (ensureSnapshot.connectionState == ConnectionState.waiting) {
              return const Scaffold(
                body: Center(child: CircularProgressIndicator()),
              );
            }

            return FutureBuilder<DocumentSnapshot<Map<String, dynamic>>>(
              future: FirebaseFirestore.instance.collection('users').doc(user.uid).get(),
              builder: (context, surveySnapshot) {
                if (surveySnapshot.connectionState == ConnectionState.waiting) {
                  return const Scaffold(
                    body: Center(child: CircularProgressIndicator()),
                  );
                }

                // No Firestore doc yet → treat as survey not completed
                if (!surveySnapshot.hasData || !surveySnapshot.data!.exists) {
                  return SurveyPage(autoNavigateOnComplete: true);
                }

                final data = surveySnapshot.data!.data();
                final surveyCompleted = data?['surveyCompleted'] == true;

                return surveyCompleted
                    ? HomeShell(key: homeShellKey)
                    : SurveyPage(autoNavigateOnComplete: true);
              },
            );
          },
        );
      },
    );
  }
}

// class AuthWrapper extends StatelessWidget {
//   const AuthWrapper({super.key});

//   @override
//   Widget build(BuildContext context) {
//     return StreamBuilder<User?>(
//       stream: FirebaseAuth.instance.authStateChanges(),
//       builder: (context, authSnapshot) {
//         // 🔄 Waiting for auth state
//         if (authSnapshot.connectionState == ConnectionState.waiting) {
//           return const Scaffold(
//             body: Center(child: CircularProgressIndicator()),
//           );
//         }

//         final user = authSnapshot.data;

//         // 🔐 Not logged in
//         if (user == null) {
//           return const LoginScreen();
//         }

//         // ✅ Logged in → check survey completion from Firestore
//         return FutureBuilder<DocumentSnapshot<Map<String, dynamic>>>(
//           future: FirebaseFirestore.instance
//               .collection('users')
//               .doc(user.uid)
//               .get(),
//           builder: (context, surveySnapshot) {
//             if (surveySnapshot.connectionState == ConnectionState.waiting) {
//               return const Scaffold(
//                 body: Center(child: CircularProgressIndicator()),
//               );
//             }

//             // ❌ No user document yet → survey not completed
//             if (!surveySnapshot.hasData || !surveySnapshot.data!.exists) {
//               // When the survey is presented as part of first-run, have it auto-navigate to dashboard on completion
//               return SurveyPage(autoNavigateOnComplete: true);
//             }

//             final data = surveySnapshot.data!.data();
//             final surveyCompleted = data?['surveyCompleted'] == true;

//             // 🧭 Route based on completion
//             return surveyCompleted
//                 ? HomeShell(key: homeShellKey)
//                 : SurveyPage(autoNavigateOnComplete: true);
//           },
//         );
//       },
//     );
//   }
// }