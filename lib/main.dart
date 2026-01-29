import 'package:flutter/material.dart';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'dart:async';
import 'dart:io';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_auth/firebase_auth.dart' hide EmailAuthProvider;
import 'package:firebase_ui_auth/firebase_ui_auth.dart' as fbsignup;
import 'package:firebase_ui_oauth_google/firebase_ui_oauth_google.dart' as fbgoogle;
import 'firebase_options.dart';
import 'login_screen.dart';
import 'workout_overviewUI.dart';

const String kBaseUrl = String.fromEnvironment('API_BASE_URL', defaultValue: 'http://127.0.0.1:8000');

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await Firebase.initializeApp(
    options: DefaultFirebaseOptions.currentPlatform,
  );

  fbsignup.FirebaseUIAuth.configureProviders([
    fbsignup.EmailAuthProvider(), 
    fbgoogle.GoogleProvider(clientId: '1057684466800-9el5g5oq6vtv6ns08sqv4pr9ljsavsie.apps.googleusercontent.com'),
  ]);

  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Workout App Prototype',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.green),
        useMaterial3: true,
      ),
      home: const AuthWrapper(),
      
    );
  }
}

class MyHomePage extends StatefulWidget {
  const MyHomePage({super.key});

  @override
  State<MyHomePage> createState() => _MyHomePageState();
}

class _MyHomePageState extends State<MyHomePage> {
  var selectedIndex = 0;

  @override
  Widget build(BuildContext context) {
    Widget page = switch (selectedIndex) {
      0 => const WelcomePage(),
      1 => const StartWorkoutScreen(),
      2 => const SurveyPage(),
      _ => const SizedBox.shrink(),
    };

    return LayoutBuilder(
      builder: (context, constraints) {
        return Scaffold(
          body: Row(
            children: [
              SafeArea(
                child: NavigationRail(
                  extended: constraints.maxWidth >= 600,
                  destinations: const [
                    NavigationRailDestination(
                      icon: Icon(Icons.home),
                      label: Text('Welcome'),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.fitness_center),
                      label: Text('Workout'),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.assignment),
                      label: Text('Survey'),
                    ),
                  ],
                  selectedIndex: selectedIndex,
                  onDestinationSelected: (value) {
                    setState(() => selectedIndex = value);
                  },

                  // LOGOUT BUTTON AT BOTTOM OF RAIL
                  trailing: Expanded(
                    child: Align(
                      alignment: Alignment.bottomCenter,
                      child: Padding(
                        padding: const EdgeInsets.only(bottom: 16.0),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Divider(),
                            TextButton.icon(
                              icon: const Icon(Icons.logout),
                              label: const Text('Logout'),
                              onPressed: () async {
                                // Call the Firebase sign-out method
                                await FirebaseAuth.instance.signOut();
                                // AuthWrapper will automatically detect the change 
                                // and navigate to the login screen.
                              },
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),

                ),
              ),
              Expanded(
                child: Container(
                  color: Theme.of(context).colorScheme.primaryContainer,
                  child: page,
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}

/// ******************************************************
/// WELCOME PAGE
///******************************************************

class WelcomePage extends StatelessWidget {
  const WelcomePage({super.key});

  @override
  Widget build(BuildContext context) {
    // Get the currently logged-in user's email
    final userEmail = FirebaseAuth.instance.currentUser?.email ?? 'User';

    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Display the logged-in user's email
          Text(
            'Welcome, $userEmail!',
            style: Theme.of(context).textTheme.headlineMedium,
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 20),
          // Use a more descriptive text than just 'Welcome' now that the user is in
          const ColorCard(text: 'Dashboard'), 
          const SizedBox(height: 12),
          
          // Optional: Keep a dedicated Log Out Button here, or rely solely on the NavigationRail button.
          // If you rely on the NavigationRail button (which is cleaner), you can remove this.
          ElevatedButton(
            onPressed: () {
              // Signing out redirects to the AuthWrapper/SignInScreen
              FirebaseAuth.instance.signOut();
            },
            child: const Text('Log Out'),
          ),
        ],
      ),
    );
  }
}

/// ******************************************************
/// WORKOUT PAGE
///******************************************************

class WorkoutPage extends StatelessWidget {
  const WorkoutPage({super.key});

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: ColorCard(text: 'Workout'),
    );
  }
}

/// Reusable colored card that displays a single line of text.
class ColorCard extends StatelessWidget {
  const ColorCard({super.key, required this.text});
  final String text;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final style = theme.textTheme.displayMedium!
        .copyWith(color: theme.colorScheme.onPrimary);

    return Card(
      color: theme.colorScheme.primary,
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Text(text, style: style),
      ),
    );
  }
}

/// ******************************************************
/// SURVEY PAGE
///******************************************************

class SurveyPage extends StatefulWidget {
  const SurveyPage({super.key});

  @override
  State<SurveyPage> createState() => _SurveyPageState();
}

class _SurveyPageState extends State<SurveyPage> {
  int _daysPerWeek = 3;
  bool? _includeCardio;
  int _currentStep = 0;
  bool _submitting = false;
  String? _error;
  String? _confirmMsg;

  void _nextStep() {
    setState(() {
      _currentStep++;
    });
  }

  void _previousStep() {
    setState(() {
      _currentStep--;
    });
  }

Future<void> _submitSurvey() async {
  setState(() {
    _submitting = true;   // show full-screen spinner
    _error = null;        // clear any old error
  });

  try {
    // Fire the request
    final resFuture = http.post(
      Uri.parse('$kBaseUrl/survey'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'days_per_week': _daysPerWeek,
        'include_cardio': _includeCardio,
      }),
    ).timeout(const Duration(seconds: 10));

    // Add a spinner
    const minSpinner = Duration(milliseconds: 800);

    final res = await resFuture;
    await Future.delayed(minSpinner);

    // Successfully posted to API
    if (res.statusCode >= 200 && res.statusCode < 300) {
      final data = jsonDecode(res.body) as Map<String, dynamic>;
      final ok = (data['ok'] == true) || (data['Survey successfully received'] == true);
      final days = data['days'];
      final cardio = data['include_cardio'];
      final msg = ok
          ? 'Survey received. Days: $days • Cardio: ${cardio == true ? 'Yes' : 'No'}.'
          : res.body;

      setState(() {
        _confirmMsg = msg;
        _currentStep++; // show confirmation screen
      });
    } else {
      setState(() => _error = 'Request failed (${res.statusCode}). Please try again.');
    }
  } catch (_) {
    setState(() => _error = 'Network error. Check that the API is running at $kBaseUrl.');
  } finally {
    if (mounted) setState(() => _submitting = false); // hide spinner
  }
}

  @override
  Widget build(BuildContext context) {
    if (_submitting) {
      return const SizedBox.expand(
        child: Center(child: CircularProgressIndicator()),
      );
    }

    Widget content;

    if (_currentStep == 0) {
      // --- PAGE 1: How many days per week ---
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            '$_daysPerWeek days per week',
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
          ),
          const Text(
            'How many days a week do you want to work out?',
            style: TextStyle(fontSize: 20),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 20),
          Slider(
            value: _daysPerWeek.toDouble(),
            min: 2,
            max: 6,
            divisions: 4,
            onChanged: (value) {
              setState(() {
                _daysPerWeek = value.round();
              });
            },
          ),
          const SizedBox(height: 30),
          ElevatedButton(
            onPressed: _nextStep,
            child: const Text('Next'),
          ),
        ],
      );
    } else if (_currentStep == 1) {
      // --- PAGE 2: Cardio question with ChoiceChips ---
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Returns error message to user if submission fails
          if (_error != null) ...[
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(12),
              margin: const EdgeInsets.only(bottom: 12),
              decoration: BoxDecoration(
                color: Colors.red.withOpacity(0.10),
                border: Border.all(color: Colors.red),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Text(
                _error!,
                style: const TextStyle(color: Colors.red, fontWeight: FontWeight.w600),
              ),
            ),
          ],
          const Text(
            'Do you want cardio included in your plan?',
            style: TextStyle(fontSize: 20),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 20),

          // ChoiceChip options
          Wrap(
            spacing: 12,
            children: [
              ChoiceChip(
                label: const Text('Yes'),
                selected: _includeCardio == true,
                onSelected: (selected) {
                  setState(() {
                    _includeCardio = true;
                  });
                },
              ),
              ChoiceChip(
                label: const Text('No'),
                selected: _includeCardio == false,
                onSelected: (selected) {
                  setState(() {
                    _includeCardio = false;
                  });
                },
              ),
            ],
          ),

          const SizedBox(height: 30),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              ElevatedButton(
                onPressed: _previousStep,
                child: const Text('Back'),
              ),
              const SizedBox(width: 10),
              ElevatedButton(
                onPressed: (_includeCardio == null || _submitting) ? null : _submitSurvey,
                child: _submitting
                    ? const SizedBox(
                        height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Text('Submit'),
              ),
            ],
          ),
        ],
      );
    } else {
      // --- PAGE 3: Confirmation ---
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.check_circle, color: Colors.green, size: 60),
          const SizedBox(height: 20),
          const Text(
            'Thank you for completing the survey!',
            style: TextStyle(fontSize: 20),
            textAlign: TextAlign.center,
          ),
          if (_confirmMsg != null) ...[
            const SizedBox(height: 12),
            Text(
              _confirmMsg!,
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 16),
            ),
          ],
        ],
      );
    }

    return Center(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: AnimatedSwitcher(
          duration: const Duration(milliseconds: 400),
          transitionBuilder: (child, animation) =>
              FadeTransition(opacity: animation, child: child),
          child: content,
        ),
      ),
    );
  }
}
