import 'package:cloud_firestore/cloud_firestore.dart'; // Import Firestore
import 'package:firebase_ui_auth/firebase_ui_auth.dart';
import 'package:flutter/material.dart';
import 'package:firebase_auth/firebase_auth.dart' hide EmailAuthProvider;
import 'package:firebase_ui_auth/firebase_ui_auth.dart' as fbsignup;
import 'package:firebase_ui_oauth_google/firebase_ui_oauth_google.dart' as fbgoogle;
import 'main.dart';

class AuthWrapper extends StatelessWidget {
  const AuthWrapper({super.key});

  // This function sends data to Firestore, which triggers the MongoDB Sync
  Future<void> _recordNewUser(User user) async {
    try {
      await FirebaseFirestore.instance.collection('users').doc(user.uid).set({
        'uid': user.uid,
        'email': user.email,
        'displayName': user.displayName ?? '',
        'photoURL': user.photoURL ?? '',
        'createdAt': FieldValue.serverTimestamp(), // Firestore timestamp
        'lastLogin': FieldValue.serverTimestamp(),
      }, SetOptions(merge: true));
      print("User successfully synced to Firestore!");
    } catch (e) {
      print("Error syncing user: $e");
    }
  }

  @override
  Widget build(BuildContext context) {
    return StreamBuilder<User?>(
      stream: FirebaseAuth.instance.authStateChanges(),
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Scaffold(
            body: Center(child: CircularProgressIndicator()),
          );
        }

        if (snapshot.hasData) {
          return const MyHomePage();
        } 

        return fbsignup.SignInScreen(
          providers: [
            fbsignup.EmailAuthProvider(),
            fbgoogle.GoogleProvider(clientId: '1057684466800-9el5g5oq6vtv6ns08sqv4pr9ljsavsie.apps.googleusercontent.com'),
          ],
          actions: [
            // Triggered when a NEW account is registered
            fbsignup.AuthStateChangeAction<fbsignup.UserCreated>((context, state) {
              final user = state.credential.user;
              if (user != null) {
                _recordNewUser(user);
              }
            }),
            // Triggered on every successful login
            fbsignup.AuthStateChangeAction<fbsignup.SignedIn>((context, state) {
              if (state.user != null) {
                // Optional: Update 'lastLogin' timestamp here
                _recordNewUser(state.user!);
              }
            }),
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
      },
    );
  }
}