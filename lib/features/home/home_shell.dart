// lib/features/home/home_shell.dart

import 'package:flutter/material.dart';
import 'package:firebase_auth/firebase_auth.dart';
import '../workout/workout_page.dart';
import '../survey/survey_page.dart';
import 'welcome_page.dart';
import '../analytics/workout_analytics_page.dart';

// Global key to access HomeShell state from anywhere
final homeShellKey = GlobalKey<_HomeShellState>();

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int selectedIndex = 0;
  bool _clearSurveyOnOpen = false;

  // New flag: when true, show the SurveyPage regardless of NavigationRail destinations
  bool _showSurvey = false;

  void switchToWorkoutTab() {
    setState(() {
      selectedIndex = 1;
    });
  }

  @override
  Widget build(BuildContext context) {
    // Show SurveyPage when explicitly requested by Retake; otherwise show the selected page.
    final page = _showSurvey
        ? SurveyPage(
            clearExisting: _clearSurveyOnOpen,
            onFinished: () {
              setState(() {
                // return to dashboard (welcome) and reset flags
                _showSurvey = false;
                selectedIndex = 0;
                _clearSurveyOnOpen = false;
              });
            },
          )
        : switch (selectedIndex) {
            0 => const WelcomePage(),
            1 => WorkoutPage(),
            /// workout analytics page
            2 => WorkoutAnalyticsPage(
                onGoHome: () {
                  setState(() {
                    _showSurvey = false;
                    selectedIndex = 0;
                  });
                },
            ),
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
                    // Survey is intentionally not a regular destination — only opened via Retake button.
                    NavigationRailDestination(
                      icon: Icon(Icons.analytics),
                      label: Text('Analytics'),
                    ),
                  ],
                  selectedIndex: selectedIndex,
                  onDestinationSelected: (value) => setState(() {
                    // When user navigates using the rail, hide any Survey overlay/page
                    _showSurvey = false;
                    selectedIndex = value;
                  }),
                  trailing: Expanded(
                    child: Align(
                      alignment: Alignment.bottomCenter,
                      child: Padding(
                        padding: const EdgeInsets.only(bottom: 16.0),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Divider(),
                            // Retake Survey button — opens the Survey page and clears it for a fresh retake.
                            TextButton.icon(
                              icon: const Icon(Icons.refresh),
                              label: const Text('Retake Survey'),
                              onPressed: () {
                                setState(() {
                                  _clearSurveyOnOpen = true;
                                  _showSurvey = true; // show survey without changing rail indices
                                });
                              },
                            ),
                            TextButton.icon(
                              icon: const Icon(Icons.logout),
                              label: const Text('Logout'),
                              onPressed: () => FirebaseAuth.instance.signOut(),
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