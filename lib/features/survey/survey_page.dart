// lib/features/survey/survey_page.dart

import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:firebase_auth/firebase_auth.dart';
import 'package:cloud_firestore/cloud_firestore.dart';

import 'package:personal_trainer_app/features/shared/config/api_config.dart';
import '../home/home_shell.dart';

import 'package:provider/provider.dart';
import 'package:personal_trainer_app/features/shared/services/current_user_provider.dart';

/// Data model for survey answers — organized structure for storage and submission
class SurveyData {
  String? name;

  String? experienceLevel; // Beginner | Intermediate | Advanced
  String? goal; // Build muscle | Tone muscle | Lose weight
  int? workoutDurationMinutes; // 30 | 60 | 90 | 120
  bool? includeCardio; // true | false
  int? workoutDaysPerWeek; // 2..6

  Map<String, dynamic> toBackendMap({required String userId}) {
    return {
      'user_id': userId, // required for Mongo + plan assignment
      'name': name,
      'experience_level': experienceLevel,
      'goal': goal,
      'workout_duration_minutes': workoutDurationMinutes,
      'include_cardio': includeCardio,
      'workout_days_per_week': workoutDaysPerWeek,
    };
  }
}

class SurveyPage extends StatefulWidget {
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

  final TextEditingController _nameController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _survey = SurveyData();

    // Default starting values (optional, but makes UI feel nicer)
    _survey.workoutDaysPerWeek = 2;

    if (!widget.clearExisting) {
      _loadExistingAnswers();
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    super.dispose();
  }

  Future<void> _loadExistingAnswers() async {
    try {
      final user = FirebaseAuth.instance.currentUser;
      if (user == null) return;

      final doc =
          await FirebaseFirestore.instance.collection('users').doc(user.uid).get();
      final data = doc.data();
      if (data == null) return;

      setState(() {
        _survey.name = data['name'] as String?;
        _nameController.text = _survey.name ?? '';

        _survey.experienceLevel = data['experienceLevel'] as String?;
        _survey.goal = data['goal'] as String?;
        _survey.workoutDurationMinutes = data['workoutDurationMinutes'] as int?;
        _survey.includeCardio =
            data.containsKey('includeCardio') ? data['includeCardio'] as bool? : null;
        _survey.workoutDaysPerWeek = data['workoutDaysPerWeek'] as int? ?? 2;
      });
    } catch (e) {
      debugPrint('Failed to load existing survey answers: $e');
    }
  }

  void _nextStep() => setState(() => _currentStep++);
  void _previousStep() => setState(() => _currentStep--);

  bool _allQuestionsAnswered() {
    return (_survey.name != null && _survey.name!.trim().isNotEmpty) &&
        _survey.experienceLevel != null &&
        _survey.goal != null &&
        _survey.workoutDurationMinutes != null &&
        _survey.includeCardio != null &&
        _survey.workoutDaysPerWeek != null;
  }

  Future<void> _submitSurvey() async {
    if (!_allQuestionsAnswered()) {
      setState(() => _error = 'Please answer all questions.');
      return;
    }

    setState(() {
      _submitting = true;
      _error = null;
      _confirmMsg = null;
    });

    bool apiAccepted = false;

    // Get Mongo user id from provider (set in AuthWrapper)
    final mongoUserId = context.read<CurrentUserProvider>().mongoUserId;
    if (mongoUserId == null || mongoUserId.isEmpty) {
      setState(() {
        _submitting = false;
        _error = 'Missing Mongo user id. Please log out and log back in.';
      });
      return;
    }

    final String userId = mongoUserId;

    // Try backend first (but don’t fail the flow if backend is unreachable)
    try {
      debugPrint('Submitting survey to: $kBaseUrl/survey');

      final response = await http
          .post(
            Uri.parse('$kBaseUrl/survey'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode(_survey.toBackendMap(userId: userId)),
          )
          .timeout(const Duration(seconds: 10));

      if (response.statusCode >= 200 && response.statusCode < 300) {
        apiAccepted = true;
        debugPrint('Survey API accepted: ${response.body}');
      } else {
        debugPrint('Survey API returned ${response.statusCode}: ${response.body}');
      }
    } catch (e) {
      debugPrint('Survey API request failed: $e');
    }

    // Always persist in Firestore for gating + UI display
    try {
      final user = FirebaseAuth.instance.currentUser;
      if (user != null) {
        await FirebaseFirestore.instance.collection('users').doc(user.uid).set(
          {
            'surveyCompleted': true,

            // Survey fields (frontend-friendly keys)
            'name': _survey.name,
            'experienceLevel': _survey.experienceLevel,
            'goal': _survey.goal,
            'workoutDurationMinutes': _survey.workoutDurationMinutes,
            'includeCardio': _survey.includeCardio,
            'workoutDaysPerWeek': _survey.workoutDaysPerWeek,

            // store mongo id alongside firebase user doc
            'mongoUserId': userId,

            'surveyCompletedAt': FieldValue.serverTimestamp(),
          },
          SetOptions(merge: true),
        );
      }

      final confirmMsg = apiAccepted
          ? 'Survey received successfully!'
          : 'Survey saved locally (API unreachable).';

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

      if (mounted) {
        setState(() {
          _confirmMsg = confirmMsg;
          _currentStep = 99;
        });
      }
    } catch (e) {
      setState(() => _error = 'Failed to save survey state. Please try again.');
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_submitting) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    Widget content;

    switch (_currentStep) {
      case 0:
        content = _buildNameStep();
        break;
      case 1:
        content = _buildExperienceStep();
        break;
      case 2:
        content = _buildGoalStep();
        break;
      case 3:
        content = _buildDurationStep();
        break;
      case 4:
        content = _buildCardioStep();
        break;
      case 5:
        content = _buildDaysPerWeekStep();
        break;
      case 99:
        content = _buildConfirmationStep();
        break;
      default:
        content = const SizedBox.shrink();
    }

    final totalSteps = 6;
    final stepLabel = (_currentStep >= 0 && _currentStep < totalSteps)
        ? 'Fitness Survey (${_currentStep + 1}/$totalSteps)'
        : 'Fitness Survey';

    return Scaffold(
      appBar: AppBar(
        title: Text(stepLabel),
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

  // -------------------
  // STEP BUILDERS
  // -------------------

  Widget _buildNameStep() {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Text(
          'What is your name?',
          style: TextStyle(fontSize: 18),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 16),
        SizedBox(
          width: 360,
          child: TextField(
            controller: _nameController,
            textInputAction: TextInputAction.done,
            decoration: InputDecoration(
              labelText: 'Name',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
            ),
            onChanged: (v) => setState(() => _survey.name = v.trim()),
          ),
        ),
        const SizedBox(height: 24),
        _buildNavigationButtons(),
        if (_error != null) ...[
          const SizedBox(height: 12),
          Text(_error!, style: const TextStyle(color: Colors.red)),
        ],
      ],
    );
  }

  Widget _buildExperienceStep() {
    const levels = ['Beginner', 'Intermediate', 'Advanced'];
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Text(
          'What is your experience level?',
          style: TextStyle(fontSize: 18),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 24),
        Wrap(
          spacing: 10,
          children: levels
              .map((level) => ChoiceChip(
                    label: Text(level),
                    selected: _survey.experienceLevel == level,
                    onSelected: (_) => setState(() => _survey.experienceLevel = level),
                  ))
              .toList(),
        ),
        const SizedBox(height: 24),
        _buildNavigationButtons(),
      ],
    );
  }

  Widget _buildGoalStep() {
    const goals = ['Build muscle', 'Tone muscle', 'Lose weight'];
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Text(
          'What are your goals?',
          style: TextStyle(fontSize: 18),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 24),
        Wrap(
          spacing: 10,
          children: goals
              .map((g) => ChoiceChip(
                    label: Text(g),
                    selected: _survey.goal == g,
                    onSelected: (_) => setState(() => _survey.goal = g),
                  ))
              .toList(),
        ),
        const SizedBox(height: 24),
        _buildNavigationButtons(),
      ],
    );
  }

  Widget _buildDurationStep() {
    const options = <int, String>{
      30: '30 minutes',
      60: '1 hour',
      90: '1 hour 30 minutes',
      120: '2 hours',
    };

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Text(
          'How long do you want your workouts to last?',
          style: TextStyle(fontSize: 18),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 24),
        Wrap(
          spacing: 10,
          children: options.entries
              .map((e) => ChoiceChip(
                    label: Text(e.value),
                    selected: _survey.workoutDurationMinutes == e.key,
                    onSelected: (_) => setState(() => _survey.workoutDurationMinutes = e.key),
                  ))
              .toList(),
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
          'Do you want to include cardio in your routine?',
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

  Widget _buildDaysPerWeekStep() {
    const days = [2, 3, 4, 5, 6];

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Text(
          'How many days per week do you want to work out?',
          style: TextStyle(fontSize: 18),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 24),
        Wrap(
          spacing: 10,
          children: days
              .map((d) => ChoiceChip(
                    label: Text('$d days per week'),
                    selected: _survey.workoutDaysPerWeek == d,
                    onSelected: (_) => setState(() => _survey.workoutDaysPerWeek = d),
                  ))
              .toList(),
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
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        if (_error != null) ...[
          Text(_error!, style: const TextStyle(color: Colors.red)),
          const SizedBox(height: 12),
        ],
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            if (_currentStep > 0)
              ElevatedButton(
                onPressed: _previousStep,
                child: const Text('Back'),
              ),
            if (_currentStep > 0) const SizedBox(width: 12),
            ElevatedButton(
              onPressed: isLastStep ? _submitSurvey : _nextStep,
              child: Text(isLastStep ? 'Submit' : 'Next'),
            ),
          ],
        ),
      ],
    );
  }
}


// import 'dart:convert';
// import 'package:flutter/material.dart';
// import 'package:http/http.dart' as http;
// import 'package:firebase_auth/firebase_auth.dart';
// import 'package:cloud_firestore/cloud_firestore.dart';

// import 'package:personal_trainer_app/features/shared/config/api_config.dart';
// import '../home/home_shell.dart';

// /// Data model for survey answers — organized structure for storage and submission
// class SurveyData {
//   String? name;

//   String? experienceLevel; // Beginner | Intermediate | Advanced
//   String? goal; // Build muscle | Tone muscle | Lose weight
//   int? workoutDurationMinutes; // 30 | 60 | 90 | 120
//   bool? includeCardio; // true | false
//   int? workoutDaysPerWeek; // 2..6

//   Map<String, dynamic> toBackendMap() {
//     return {
//       'name': name,
//       'experience_level': experienceLevel,
//       'goal': goal,
//       'workout_duration_minutes': workoutDurationMinutes,
//       'include_cardio': includeCardio,
//       'workout_days_per_week': workoutDaysPerWeek,
//     };
//   }
// }

// class SurveyPage extends StatefulWidget {
//   const SurveyPage({
//     super.key,
//     this.clearExisting = false,
//     this.autoNavigateOnComplete = false,
//     this.onFinished,
//   });

//   final bool clearExisting;
//   final bool autoNavigateOnComplete;
//   final VoidCallback? onFinished;

//   @override
//   State<SurveyPage> createState() => _SurveyPageState();
// }

// class _SurveyPageState extends State<SurveyPage> {
//   late SurveyData _survey;
//   int _currentStep = 0;
//   bool _submitting = false;
//   String? _error;
//   String? _confirmMsg;

//   final TextEditingController _nameController = TextEditingController();

//   @override
//   void initState() {
//     super.initState();
//     _survey = SurveyData();

//     // Default starting values (optional, but makes UI feel nicer)
//     _survey.workoutDaysPerWeek = 2;

//     if (!widget.clearExisting) {
//       _loadExistingAnswers();
//     }
//   }

//   @override
//   void dispose() {
//     _nameController.dispose();
//     super.dispose();
//   }

//   Future<void> _loadExistingAnswers() async {
//     try {
//       final user = FirebaseAuth.instance.currentUser;
//       if (user == null) return;

//       final doc = await FirebaseFirestore.instance.collection('users').doc(user.uid).get();
//       final data = doc.data();
//       if (data == null) return;

//       setState(() {
//         _survey.name = data['name'] as String?;
//         _nameController.text = _survey.name ?? '';

//         _survey.experienceLevel = data['experienceLevel'] as String?;
//         _survey.goal = data['goal'] as String?;
//         _survey.workoutDurationMinutes = data['workoutDurationMinutes'] as int?;
//         _survey.includeCardio = data.containsKey('includeCardio') ? data['includeCardio'] as bool? : null;
//         _survey.workoutDaysPerWeek = data['workoutDaysPerWeek'] as int? ?? 2;
//       });
//     } catch (e) {
//       debugPrint('Failed to load existing survey answers: $e');
//     }
//   }

//   void _nextStep() => setState(() => _currentStep++);
//   void _previousStep() => setState(() => _currentStep--);

//   bool _allQuestionsAnswered() {
//     return (_survey.name != null && _survey.name!.trim().isNotEmpty) &&
//         _survey.experienceLevel != null &&
//         _survey.goal != null &&
//         _survey.workoutDurationMinutes != null &&
//         _survey.includeCardio != null &&
//         _survey.workoutDaysPerWeek != null;
//   }

//   Future<void> _submitSurvey() async {
//     if (!_allQuestionsAnswered()) {
//       setState(() => _error = 'Please answer all questions.');
//       return;
//     }

//     setState(() {
//       _submitting = true;
//       _error = null;
//     });

//     bool apiAccepted = false;

//     // Try backend first (but don’t fail the flow if backend is unreachable)
//     try {
//       debugPrint('Submitting survey to: $kBaseUrl/survey');

//       final response = await http
//           .post(
//             Uri.parse('$kBaseUrl/survey'),
//             headers: {'Content-Type': 'application/json'},
//             body: jsonEncode(_survey.toBackendMap()),
//           )
//           .timeout(const Duration(seconds: 10));

//       if (response.statusCode >= 200 && response.statusCode < 300) {
//         apiAccepted = true;
//         debugPrint('Survey API accepted: ${response.body}');
//       } else {
//         debugPrint('Survey API returned ${response.statusCode}: ${response.body}');
//       }
//     } catch (e) {
//       debugPrint('Survey API request failed: $e');
//     }

//     // Always persist in Firestore for gating + UI display
//     try {
//       final user = FirebaseAuth.instance.currentUser;
//       if (user != null) {
//         await FirebaseFirestore.instance.collection('users').doc(user.uid).set(
//           {
//             'surveyCompleted': true,

//             // New survey fields (frontend-friendly keys)
//             'name': _survey.name,
//             'experienceLevel': _survey.experienceLevel,
//             'goal': _survey.goal,
//             'workoutDurationMinutes': _survey.workoutDurationMinutes,
//             'includeCardio': _survey.includeCardio,
//             'workoutDaysPerWeek': _survey.workoutDaysPerWeek,

//             'surveyCompletedAt': FieldValue.serverTimestamp(),
//           },
//           SetOptions(merge: true),
//         );
//       }

//       final confirmMsg = apiAccepted
//           ? 'Survey received successfully!'
//           : 'Survey saved locally (API unreachable).';

//       if (mounted && widget.autoNavigateOnComplete) {
//         if (widget.onFinished != null) {
//           widget.onFinished!();
//         } else {
//           Navigator.of(context).pushReplacement(
//             MaterialPageRoute(builder: (_) => const HomeShell()),
//           );
//         }
//         return;
//       }

//       if (mounted) {
//         setState(() {
//           _confirmMsg = confirmMsg;
//           _currentStep = 99;
//         });
//       }
//     } catch (e) {
//       setState(() => _error = 'Failed to save survey state. Please try again.');
//     } finally {
//       if (mounted) setState(() => _submitting = false);
//     }
//   }

//   @override
//   Widget build(BuildContext context) {
//     if (_submitting) {
//       return const Scaffold(body: Center(child: CircularProgressIndicator()));
//     }

//     Widget content;

//     switch (_currentStep) {
//       case 0:
//         content = _buildNameStep();
//         break;
//       case 1:
//         content = _buildExperienceStep();
//         break;
//       case 2:
//         content = _buildGoalStep();
//         break;
//       case 3:
//         content = _buildDurationStep();
//         break;
//       case 4:
//         content = _buildCardioStep();
//         break;
//       case 5:
//         content = _buildDaysPerWeekStep();
//         break;
//       case 99:
//         content = _buildConfirmationStep();
//         break;
//       default:
//         content = const SizedBox.shrink();
//     }

//     // Keep the same AppBar style, just fix the counter
//     final totalSteps = 6;
//     final stepLabel = (_currentStep >= 0 && _currentStep < totalSteps)
//         ? 'Fitness Survey (${_currentStep + 1}/$totalSteps)'
//         : 'Fitness Survey';

//     return Scaffold(
//       appBar: AppBar(
//         title: Text(stepLabel),
//         centerTitle: true,
//       ),
//       body: Center(
//         child: Padding(
//           padding: const EdgeInsets.all(20),
//           child: AnimatedSwitcher(
//             duration: const Duration(milliseconds: 300),
//             child: content,
//           ),
//         ),
//       ),
//     );
//   }

//   // -------------------
//   // STEP BUILDERS
//   // -------------------

//   Widget _buildNameStep() {
//     return Column(
//       mainAxisSize: MainAxisSize.min,
//       children: [
//         const Text(
//           'What is your name?',
//           style: TextStyle(fontSize: 18),
//           textAlign: TextAlign.center,
//         ),
//         const SizedBox(height: 16),
//         SizedBox(
//           width: 360,
//           child: TextField(
//             controller: _nameController,
//             textInputAction: TextInputAction.done,
//             decoration: InputDecoration(
//               labelText: 'Name',
//               border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
//             ),
//             onChanged: (v) => setState(() => _survey.name = v.trim()),
//           ),
//         ),
//         const SizedBox(height: 24),
//         _buildNavigationButtons(),
//         if (_error != null) ...[
//           const SizedBox(height: 12),
//           Text(_error!, style: const TextStyle(color: Colors.red)),
//         ],
//       ],
//     );
//   }

//   Widget _buildExperienceStep() {
//     const levels = ['Beginner', 'Intermediate', 'Advanced'];
//     return Column(
//       mainAxisSize: MainAxisSize.min,
//       children: [
//         const Text(
//           'What is your experience level?',
//           style: TextStyle(fontSize: 18),
//           textAlign: TextAlign.center,
//         ),
//         const SizedBox(height: 24),
//         Wrap(
//           spacing: 10,
//           children: levels
//               .map((level) => ChoiceChip(
//                     label: Text(level),
//                     selected: _survey.experienceLevel == level,
//                     onSelected: (_) => setState(() => _survey.experienceLevel = level),
//                   ))
//               .toList(),
//         ),
//         const SizedBox(height: 24),
//         _buildNavigationButtons(),
//       ],
//     );
//   }

//   Widget _buildGoalStep() {
//     const goals = ['Build muscle', 'Tone muscle', 'Lose weight'];
//     return Column(
//       mainAxisSize: MainAxisSize.min,
//       children: [
//         const Text(
//           'What are your goals?',
//           style: TextStyle(fontSize: 18),
//           textAlign: TextAlign.center,
//         ),
//         const SizedBox(height: 24),
//         Wrap(
//           spacing: 10,
//           children: goals
//               .map((g) => ChoiceChip(
//                     label: Text(g),
//                     selected: _survey.goal == g,
//                     onSelected: (_) => setState(() => _survey.goal = g),
//                   ))
//               .toList(),
//         ),
//         const SizedBox(height: 24),
//         _buildNavigationButtons(),
//       ],
//     );
//   }

//   Widget _buildDurationStep() {
//     const options = <int, String>{
//       30: '30 minutes',
//       60: '1 hour',
//       90: '1 hour 30 minutes',
//       120: '2 hours',
//     };

//     return Column(
//       mainAxisSize: MainAxisSize.min,
//       children: [
//         const Text(
//           'How long do you want your workouts to last?',
//           style: TextStyle(fontSize: 18),
//           textAlign: TextAlign.center,
//         ),
//         const SizedBox(height: 24),
//         Wrap(
//           spacing: 10,
//           children: options.entries
//               .map((e) => ChoiceChip(
//                     label: Text(e.value),
//                     selected: _survey.workoutDurationMinutes == e.key,
//                     onSelected: (_) => setState(() => _survey.workoutDurationMinutes = e.key),
//                   ))
//               .toList(),
//         ),
//         const SizedBox(height: 24),
//         _buildNavigationButtons(),
//       ],
//     );
//   }

//   Widget _buildCardioStep() {
//     return Column(
//       mainAxisSize: MainAxisSize.min,
//       children: [
//         const Text(
//           'Do you want to include cardio in your routine?',
//           style: TextStyle(fontSize: 18),
//           textAlign: TextAlign.center,
//         ),
//         const SizedBox(height: 24),
//         Wrap(
//           spacing: 12,
//           children: [
//             ChoiceChip(
//               label: const Text('Yes'),
//               selected: _survey.includeCardio == true,
//               onSelected: (_) => setState(() => _survey.includeCardio = true),
//             ),
//             ChoiceChip(
//               label: const Text('No'),
//               selected: _survey.includeCardio == false,
//               onSelected: (_) => setState(() => _survey.includeCardio = false),
//             ),
//           ],
//         ),
//         const SizedBox(height: 24),
//         _buildNavigationButtons(),
//       ],
//     );
//   }

//   Widget _buildDaysPerWeekStep() {
//     // Only allow 2..6
//     const days = [2, 3, 4, 5, 6];

//     return Column(
//       mainAxisSize: MainAxisSize.min,
//       children: [
//         const Text(
//           'How many days per week do you want to work out?',
//           style: TextStyle(fontSize: 18),
//           textAlign: TextAlign.center,
//         ),
//         const SizedBox(height: 24),
//         Wrap(
//           spacing: 10,
//           children: days
//               .map((d) => ChoiceChip(
//                     label: Text('$d days per week'),
//                     selected: _survey.workoutDaysPerWeek == d,
//                     onSelected: (_) => setState(() => _survey.workoutDaysPerWeek = d),
//                   ))
//               .toList(),
//         ),
//         const SizedBox(height: 24),
//         _buildNavigationButtons(isLastStep: true),
//       ],
//     );
//   }

//   Widget _buildConfirmationStep() {
//     return Column(
//       mainAxisSize: MainAxisSize.min,
//       children: [
//         const Icon(Icons.check_circle, color: Colors.green, size: 64),
//         const SizedBox(height: 16),
//         const Text(
//           'Survey completed!',
//           style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
//         ),
//         if (_confirmMsg != null) ...[
//           const SizedBox(height: 12),
//           Text(
//             _confirmMsg!,
//             textAlign: TextAlign.center,
//             style: const TextStyle(fontSize: 16),
//           ),
//         ],
//         const SizedBox(height: 24),
//         SizedBox(
//           width: 220,
//           child: ElevatedButton(
//             onPressed: () {
//               if (widget.onFinished != null) {
//                 widget.onFinished!();
//               } else {
//                 Navigator.of(context).pushReplacement(
//                   MaterialPageRoute(builder: (_) => const HomeShell()),
//                 );
//               }
//             },
//             child: const Text('Go to Dashboard'),
//           ),
//         ),
//       ],
//     );
//   }

//   Widget _buildNavigationButtons({bool isLastStep = false}) {
//     return Column(
//       mainAxisSize: MainAxisSize.min,
//       children: [
//         if (_error != null) ...[
//           Text(_error!, style: const TextStyle(color: Colors.red)),
//           const SizedBox(height: 12),
//         ],
//         Row(
//           mainAxisAlignment: MainAxisAlignment.center,
//           children: [
//             if (_currentStep > 0)
//               ElevatedButton(
//                 onPressed: _previousStep,
//                 child: const Text('Back'),
//               ),
//             if (_currentStep > 0) const SizedBox(width: 12),
//             ElevatedButton(
//               onPressed: isLastStep ? _submitSurvey : _nextStep,
//               child: Text(isLastStep ? 'Submit' : 'Next'),
//             ),
//           ],
//         ),
//       ],
//     );
//   }
// }