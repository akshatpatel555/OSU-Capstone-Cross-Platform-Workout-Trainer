import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:firebase_auth/firebase_auth.dart';
import 'package:cloud_firestore/cloud_firestore.dart';

import 'package:personal_trainer_app/features/shared/config/api_config.dart';
import '../home/home_shell.dart';

/// Data model for survey answers — organized structure for storage and submission
class SurveyData {
  int? daysPerWeek;
  bool? includeCardio;
  String? fitnessGoal;
  String? experienceLevel;
  List<String> injuries = [];
  String? availability;
  bool? hasEquipment;

  Map<String, dynamic> toMap() {
    return {
      'days_per_week': daysPerWeek,
      'include_cardio': includeCardio,
      'fitness_goal': fitnessGoal,
      'experience_level': experienceLevel,
      'injuries': injuries,
      'availability': availability,
      'has_equipment': hasEquipment,
    };
  }
}

class SurveyPage extends StatefulWidget {
  // Allow caller to request a cleared survey; default = false (prefill from Firestore)
  // autoNavigateOnComplete: when true, automatically replace the route with HomeShell after submit
  // onFinished: optional callback used when SurveyPage is embedded (e.g. inside HomeShell)
  const SurveyPage({
    super.key,
    this.clearExisting = false,
    this.autoNavigateOnComplete = false,
    this.onFinished,
  });
  final bool clearExisting;
  final bool autoNavigateOnComplete;
  final VoidCallback? onFinished;

  @override
  State<SurveyPage> createState() => _SurveyPageState();
}

class _SurveyPageState extends State<SurveyPage> {
  late SurveyData _survey;
  int _currentStep = 0;
  bool _submitting = false;
  String? _error;
  String? _confirmMsg;

  // Common injury options for multi-select
  static const List<String> injuryOptions = [
    'Lower Back',
    'Knee',
    'Shoulder',
    'Elbow',
    'Wrist',
    'Hip',
    'Neck',
    'None',
  ];

  @override
  void initState() {
    super.initState();
    _survey = SurveyData();
    // Initialize daysPerWeek to 1 (start of slider)
    _survey.daysPerWeek = 1;
    // If caller requested a cleared form, do not prefill. Otherwise attempt to load previous answers.
    if (!widget.clearExisting) {
      _loadExistingAnswers();
    }
  }

  Future<void> _loadExistingAnswers() async {
    try {
      final user = FirebaseAuth.instance.currentUser;
      if (user == null) return;
      final doc = await FirebaseFirestore.instance
          .collection('users')
          .doc(user.uid)
          .get();
      final data = doc.data();
      if (data != null) {
        setState(() {
          _survey.daysPerWeek = data['daysPerWeek'] as int? ?? 3;
          _survey.includeCardio =
              data.containsKey('includeCardio') ? data['includeCardio'] : null;
          _survey.fitnessGoal = data['fitnessGoal'] as String?;
          _survey.experienceLevel = data['experienceLevel'] as String?;
          _survey.injuries =
              List<String>.from(data['injuries'] as List? ?? []);
          _survey.availability = data['availability'] as String?;
          _survey.hasEquipment = data['hasEquipment'] as bool?;
        });
      }
    } catch (e) {
      debugPrint('Failed to load existing survey answers: $e');
    }
  }

  void _nextStep() => setState(() => _currentStep++);
  void _previousStep() => setState(() => _currentStep--);

  /// Validate that all required questions are answered
  bool _allQuestionsAnswered() {
    return _survey.daysPerWeek != null &&
        _survey.includeCardio != null &&
        _survey.fitnessGoal != null &&
        _survey.experienceLevel != null &&
        _survey.hasEquipment != null;
  }

  Future<void> _submitSurvey() async {
    if (!_allQuestionsAnswered()) {
      setState(() => _error = 'Please answer all questions.');
      return;
    }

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
            body: jsonEncode(_survey.toMap()),
          )
          .timeout(const Duration(seconds: 10));

      if (response.statusCode >= 200 && response.statusCode < 300) {
        apiAccepted = true;
        debugPrint('Survey API accepted: ${response.body}');
      } else {
        debugPrint(
            'Survey API returned ${response.statusCode}: ${response.body}');
      }
    } catch (e) {
      // API/network failure — log for debugging but continue to persist locally.
      debugPrint('Survey API request failed: $e');
    }

    // Always persist the survey completion in Firestore so gating works across restarts.
    try {
      final user = FirebaseAuth.instance.currentUser;
      if (user != null) {
        await FirebaseFirestore.instance
            .collection('users')
            .doc(user.uid)
            .set(
          {
            'surveyCompleted': true,
            'daysPerWeek': _survey.daysPerWeek,
            'includeCardio': _survey.includeCardio,
            'fitnessGoal': _survey.fitnessGoal,
            'experienceLevel': _survey.experienceLevel,
            'injuries': _survey.injuries,
            'availability': _survey.availability,
            'hasEquipment': _survey.hasEquipment,
            'surveyCompletedAt': FieldValue.serverTimestamp(),
          },
          SetOptions(merge: true),
        );
      }

      // Prepare confirmation message
      final confirmMsg = apiAccepted
          ? 'Survey received successfully!'
          : 'Survey saved locally (API unreachable).';

      // If caller requested auto navigation (initial flow), navigate to dashboard.
      if (mounted && widget.autoNavigateOnComplete) {
        if (widget.onFinished != null) {
          widget.onFinished!();
        } else {
          Navigator.of(context).pushReplacement(
            MaterialPageRoute(builder: (_) => const HomeShell()),
          );
        }
        return;
      }

      // Otherwise show confirmation and allow user to press "Go to Dashboard".
      if (mounted) {
        setState(() {
          _confirmMsg = confirmMsg;
          _currentStep = 99; // confirmation step
        });
      }
    } catch (e) {
      // If local persistence fails, show an actionable error so the user can retry.
      setState(() => _error = 'Failed to save survey state. Please try again.');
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

    switch (_currentStep) {
      case 0:
        // --- STEP 0: Days per week ---
        content = _buildDaysPerWeekStep();
      case 1:
        // --- STEP 1: Include cardio ---
        content = _buildCardioStep();
      case 2:
        // --- STEP 2: Fitness goal ---
        content = _buildFitnessGoalStep();
      case 3:
        // --- STEP 3: Experience level ---
        content = _buildExperienceLevelStep();
      case 4:
        // --- STEP 4: Equipment access ---
        content = _buildEquipmentStep();
      case 99:
        // --- Confirmation ---
        content = _buildConfirmationStep();
      default:
        content = const SizedBox.shrink();
    }

    return Scaffold(
      appBar: AppBar(
        title: Text('Fitness Survey (${_currentStep + 1}/5)'),
        centerTitle: true,
      ),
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

  // --- STEP BUILDERS ---

  Widget _buildDaysPerWeekStep() {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          '${_survey.daysPerWeek} day${(_survey.daysPerWeek ?? 1) == 1 ? '' : 's'} per week',
          style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 12),
        const Text(
          'How many days per week can you work out?',
          style: TextStyle(fontSize: 18),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 24),
        Slider(
          value: (_survey.daysPerWeek ?? 1).toDouble(),
          min: 1,
          max: 7,
          divisions: 6,
          label: '${_survey.daysPerWeek} days',
          onChanged: (v) => setState(() => _survey.daysPerWeek = v.round()),
        ),
        const SizedBox(height: 24),
        _buildNavigationButtons(),
      ],
    );
  }

  Widget _buildCardioStep() {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Text(
          'Do you want cardio included in your plan?',
          style: TextStyle(fontSize: 18),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 24),
        Wrap(
          spacing: 12,
          children: [
            ChoiceChip(
              label: const Text('Yes'),
              selected: _survey.includeCardio == true,
              onSelected: (_) => setState(() => _survey.includeCardio = true),
            ),
            ChoiceChip(
              label: const Text('No'),
              selected: _survey.includeCardio == false,
              onSelected: (_) => setState(() => _survey.includeCardio = false),
            ),
          ],
        ),
        const SizedBox(height: 24),
        _buildNavigationButtons(),
      ],
    );
  }

  Widget _buildFitnessGoalStep() {
    const goals = ['Weight Loss', 'Muscle Gain', 'General Fitness', 'Strength', 'Endurance'];
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Text(
          'What is your primary fitness goal?',
          style: TextStyle(fontSize: 18),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 24),
        Wrap(
          spacing: 8,
          children: goals
              .map((goal) => ChoiceChip(
                    label: Text(goal),
                    selected: _survey.fitnessGoal == goal,
                    onSelected: (_) =>
                        setState(() => _survey.fitnessGoal = goal),
                  ))
              .toList(),
        ),
        const SizedBox(height: 24),
        _buildNavigationButtons(),
      ],
    );
  }

  Widget _buildExperienceLevelStep() {
    const levels = ['Beginner', 'Intermediate', 'Advanced'];
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Text(
          'What is your fitness experience level?',
          style: TextStyle(fontSize: 18),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 24),
        Wrap(
          spacing: 8,
          children: levels
              .map((level) => ChoiceChip(
                    label: Text(level),
                    selected: _survey.experienceLevel == level,
                    onSelected: (_) =>
                        setState(() => _survey.experienceLevel = level),
                  ))
              .toList(),
        ),
        const SizedBox(height: 24),
        _buildNavigationButtons(),
      ],
    );
  }

  Widget _buildEquipmentStep() {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Text(
          'Do you have access to gym equipment?',
          style: TextStyle(fontSize: 18),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 24),
        Wrap(
          spacing: 12,
          children: [
            ChoiceChip(
              label: const Text('Yes'),
              selected: _survey.hasEquipment == true,
              onSelected: (_) => setState(() => _survey.hasEquipment = true),
            ),
            ChoiceChip(
              label: const Text('No'),
              selected: _survey.hasEquipment == false,
              onSelected: (_) => setState(() => _survey.hasEquipment = false),
            ),
          ],
        ),
        const SizedBox(height: 24),
        _buildNavigationButtons(isLastStep: true),
      ],
    );
  }

  Widget _buildConfirmationStep() {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Icon(Icons.check_circle, color: Colors.green, size: 64),
        const SizedBox(height: 16),
        const Text(
          'Survey completed!',
          style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
        ),
        if (_confirmMsg != null) ...[
          const SizedBox(height: 12),
          Text(
            _confirmMsg!,
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 16),
          ),
        ],
        const SizedBox(height: 24),
        SizedBox(
          width: 220,
          child: ElevatedButton(
            onPressed: () {
              if (widget.onFinished != null) {
                widget.onFinished!();
              } else {
                Navigator.of(context).pushReplacement(
                  MaterialPageRoute(builder: (_) => const HomeShell()),
                );
              }
            },
            child: const Text('Go to Dashboard'),
          ),
        ),
      ],
    );
  }

  Widget _buildNavigationButtons({bool isLastStep = false}) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        if (_currentStep > 0)
          ElevatedButton(
            onPressed: _previousStep,
            child: const Text('Back'),
          ),
        if (_currentStep > 0) const SizedBox(width: 12),
        ElevatedButton(
          onPressed: isLastStep
              ? (_allQuestionsAnswered() ? _submitSurvey : null)
              : _nextStep,
          child: Text(isLastStep ? 'Submit' : 'Next'),
        ),
      ],
    );
  }
}
