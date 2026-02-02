import 'package:firebase_ui_auth/firebase_ui_auth.dart';
import 'package:flutter/material.dart';
import 'package:firebase_auth/firebase_auth.dart' hide EmailAuthProvider;
import 'package:firebase_ui_auth/firebase_ui_auth.dart' as fbsignup;
import 'package:firebase_ui_oauth_google/firebase_ui_oauth_google.dart' as fbgoogle;
import 'main.dart';


/// This widget is responsible for displaying the correct UI (Login/Main App)
/// based on the user's authentication state, including a loading state.
class AuthWrapper extends StatelessWidget {
  const AuthWrapper({super.key});

  @override
  Widget build(BuildContext context) {
    // 1. Listen to the authentication state stream.
    return StreamBuilder<User?>(
      stream: FirebaseAuth.instance.authStateChanges(),
      builder: (context, snapshot) {

        // Check the connection state first to handle the session check
        // 
        if (snapshot.connectionState == ConnectionState.waiting) {
          // 1. WAITING: Show a loading indicator while Firebase checks for a cached token.
          // This ensures the user stays logged in across app restarts.
          return const Scaffold(
            body: Center(
              child: CircularProgressIndicator(),
            ),
          );
        }

        // 2. HAS DATA: If the user is logged in (snapshot.hasData is true).
        if (snapshot.hasData) {
          return const MyHomePage();
        } 
        
        // 3. NO DATA: If the user is NOT logged in.
        return fbsignup.SignInScreen(
          // Define the list of supported authentication providers
          providers: [
            fbsignup.EmailAuthProvider(),
            fbgoogle.GoogleProvider(clientId: '1057684466800-9el5g5oq6vtv6ns08sqv4pr9ljsavsie.apps.googleusercontent.com'),
          ],
          actions: [
            // Action to automatically dismiss the sign-in screen on successful sign-in
            fbsignup.AuthStateChangeAction<fbsignup.SignedIn>((context, state) {
              // This action is triggered on successful login/signup
              // The StreamBuilder handles the navigation to MyHomePage.
            }),
          ],
          // Optional: Customize the header, footer, or theme of the screen here.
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