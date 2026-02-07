import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:firebase_auth/firebase_auth.dart';
import 'package:cloud_firestore/cloud_firestore.dart';

import 'package:personal_trainer_app/features/shared/config/api_config.dart';
import '../home/home_shell.dart'; // <-- existing import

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

  void _nextStep() => setState(() => _currentStep++);
  void _previousStep() => setState(() => _currentStep--);

  Future<void> _submitSurvey() async {
    setState(() {
      _submitting = true;
      _error = null;
    });

    var apiAccepted = false;
    // Try to send to backend, but do not fail the whole flow if it is unreachable.
    try {
      debugPrint('Submitting survey to: $kBaseUrl/survey');

      final response = await http
          .post(
            Uri.parse('$kBaseUrl/survey'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'days_per_week': _daysPerWeek,
              'include_cardio': _includeCardio,
            }),
          )
          .timeout(const Duration(seconds: 10));

      if (response.statusCode >= 200 && response.statusCode < 300) {
        apiAccepted = true;
        debugPrint('Survey API accepted: ${response.body}');
      } else {
        debugPrint('Survey API returned ${response.statusCode}: ${response.body}');
      }
    } catch (e) {
      // API/network failure — log for debugging but continue to persist locally.
      debugPrint('Survey API request failed: $e');
    }

    // Always persist the survey completion in Firestore so gating works across restarts.
    try {
      final user = FirebaseAuth.instance.currentUser;
      if (user != null) {
        await FirebaseFirestore.instance.collection('users').doc(user.uid).set(
          {
            'surveyCompleted': true,
            'daysPerWeek': _daysPerWeek,
            'includeCardio': _includeCardio,
            'surveyCompletedAt': FieldValue.serverTimestamp(),
          },
          SetOptions(merge: true),
        );
      }

      // Prepare confirmation message
      final confirmMsg = apiAccepted
          ? 'Survey received. Days: $_daysPerWeek • Cardio: ${_includeCardio == true ? 'Yes' : 'No'}'
          : 'Survey saved locally (API unreachable). Days: $_daysPerWeek • Cardio: ${_includeCardio == true ? 'Yes' : 'No'}';

      // Update state to show confirmation. (Removed automatic navigation so user can press the button.)
      if (mounted) {
        setState(() {
          _confirmMsg = confirmMsg;
          _currentStep++; // move to confirmation step
        });
      }
    } catch (e) {
      // If local persistence fails, show an actionable error so the user can retry.
      setState(() {
        _error = 'Failed to save survey state. Please try again.';
      });
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_submitting) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }

    Widget content;

    if (_currentStep == 0) {
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            '$_daysPerWeek days per week',
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 12),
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
            onChanged: (v) => setState(() => _daysPerWeek = v.round()),
          ),
          const SizedBox(height: 24),
          ElevatedButton(
            onPressed: _nextStep,
            child: const Text('Next'),
          ),
        ],
      );
    } else if (_currentStep == 1) {
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (_error != null)
            Container(
              margin: const EdgeInsets.only(bottom: 12),
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.red.withOpacity(0.1),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: Colors.red),
              ),
              child: Text(
                _error!,
                style: const TextStyle(color: Colors.red),
              ),
            ),
          const Text(
            'Do you want cardio included?',
            style: TextStyle(fontSize: 20),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 20),
          Wrap(
            spacing: 12,
            children: [
              ChoiceChip(
                label: const Text('Yes'),
                selected: _includeCardio == true,
                onSelected: (_) => setState(() => _includeCardio = true),
              ),
              ChoiceChip(
                label: const Text('No'),
                selected: _includeCardio == false,
                onSelected: (_) => setState(() => _includeCardio = false),
              ),
            ],
          ),
          const SizedBox(height: 24),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              ElevatedButton(
                onPressed: _previousStep,
                child: const Text('Back'),
              ),
              const SizedBox(width: 12),
              ElevatedButton(
                onPressed:
                    _includeCardio == null ? null : _submitSurvey,
                child: const Text('Submit'),
              ),
            ],
          ),
        ],
      );
    } else {
      // --- Confirmation page: add a button that navigates to the dashboard ---
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.check_circle, color: Colors.green, size: 64),
          const SizedBox(height: 16),
          const Text(
            'Survey completed!',
            style: TextStyle(fontSize: 20),
          ),
          if (_confirmMsg != null) ...[
            const SizedBox(height: 12),
            Text(_confirmMsg!, textAlign: TextAlign.center),
          ],
          const SizedBox(height: 20),
          SizedBox(
            width: 220,
            child: ElevatedButton(
              onPressed: () {
                // Navigate to main dashboard and replace the current route
                Navigator.of(context).pushReplacement(
                  MaterialPageRoute(builder: (_) => const HomeShell()),
                );
              },
              child: const Text('Go to Dashboard'),
            ),
          ),
        ],
      );
    }

    return Scaffold(
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: AnimatedSwitcher(
            duration: const Duration(milliseconds: 300),
            child: content,
          ),
        ),
      ),
    );
  }
}
